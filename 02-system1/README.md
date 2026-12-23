# 02: Triage repair reports, and know when to ask a person (System 1 models)

A shop gets dozens of reports a day: "grease slung on R4 wheel plate, seal loose". Someone has to send each one to the right
crew. You will automate the easy ones, and build a rule that hands the unclear ones to a person.

**Time:** about a day. **You need:** [00-setup](../00-setup/) finished. You don't need 01.

## What you will learn

- What a **System 1 decision model** is, and when to use one instead of a chat model.
- How to split data so that your score means something.
- What **calibration** is: when a model says 90%, is it right 90% of the time?
- How to choose a **threshold** below which a person decides, and what it costs.
- When a simple trained model beats all of this.

A chat model writes text one word at a time, and you then have to parse it. A decision model reads a text and a question with fixed
options, and returns a probability for each option in one pass. The name comes from psychology: System 1 is quick
judgement, System 2 is slow reasoning.

```
report ──triage.py──▶ probability per component ──▶ above the threshold? ──yes──▶ send to that crew
                                                                         └──no───▶ ask a person
```

| File | Role |
|---|---|
| `exercises.py` | **Yours to write:** three short functions |
| `questions.py` | **Yours to improve:** what we ask the model |
| `data.py`, `evaluate.py`, `triage.py`, `baseline.py`, `limits.py` | The pipeline, one file per stage |
| `solutions.py`, `verify.py` | Our versions of your functions, and the final check |

## Set up

```bash
./00-setup/fetch_models.sh                         # from the top folder; skips what you already have
./00-setup/servers.sh stop                         # frees memory if exercise 01 is still running
./00-setup/servers.sh start decide
python3 data/repair-records/generate.py            # makes the synthetic work orders
cd 02-system1 && uv sync                           # run everything below from this folder
```

## Steps

### 1. Prepare the data

```bash
uv run data.py
```

Open `data.py`. Each of these choices prevents a score that looks good and means nothing:

- **Split by time.** `train` is the past, `dev` is the next six months, `test` is the year after. A random split would let the
  model learn from the future.
- **Remove repeats.** Some reports were entered twice. One copy in `train` and one in `test` is a free point.
- **Remove leaks.** Some clerks typed the answer into the report, like `[BRK]`. Columns such as `repair_text` are only known
  after the repair, so we never use them.

You make decisions on `dev`. You only look at `test` to check them. Shops sometimes enter the wrong component, so the 400
reports in `dev` and `test` carry an expert's label (`data.py` takes it from the generator's answer key). The shop's own code matches it on 94% of them. Remember that number:
it is how good people are at this.

### 2. Ask one question

```bash
uv run triage.py "broken knuckle at B-end"
uv run triage.py "crew says car rides rough"
```

The second report could have several causes. Look at how the probability spreads out.

### 3. Improve the question

`questions.py` holds two versions of the same question. `BARE` lists seven component names. `DESCRIBED` adds the words that
shops use for each. Nothing else changes, and there is no training.

```bash
uv run evaluate.py accuracy --question bare          # about 1 minute without a GPU
uv run evaluate.py accuracy --question described     # about 2 minutes
```

| Question | Right on dev | Average confidence |
|---|---|---|
| bare | 34% | 67% |
| described | 80% | 79% |

To the model, a "side bearing" is a bearing. A shop knows it belongs to the truck. Your knowledge of the domain, written
into the options, is worth more than anything else in this exercise.

Now do better. Read the mistakes, then edit `MINE` and `prepare()` in `questions.py`, and score it with `--question mine`. Look
for a pattern in *how* the reports are written, as well as in what they say.

<details><summary>What we found</summary>

One shop types everything in capitals, and the model reads that badly: "KNUCKLE CRACKED ON PULLING FACE" got only 27%
for its top answer. Returning `report.lower()` from `prepare()` fixes much of it. We then reworded four descriptions
to repair mistakes we saw on `dev`, such as adding "leaking or slung grease" to the bearings.

| Version | dev | test |
|---|---|---|
| described | 80.5% | 82.0% |
| + lowercase | 83.5% | 84.5% |
| + reworded | 87.0% | 84.0% |

Lowercasing helped on both sets. Rewording looked just as good on `dev` and did nothing on `test`: we had tuned the
question to the mistakes in front of us. That is **overfitting**, and it happens to people as well as to models. Without
`test` we would have reported 87%.

</details>

### 4. Check whether it is honest

Write `calibration_error()`, and `soften()` for step 5. Test them, then look at both questions:

```bash
uv run test_exercises.py
uv run evaluate.py calibration --question bare       # about 1 minute
uv run evaluate.py calibration --question described  # about 2 minutes
```

Compare the columns "says" and "is right". With the `bare` question, reports where our model claimed 92% on average were right
only 59% of the time. If you act on that number, you will be wrong far more often than you planned.

With the `described` question, "80% to 100%" is right 97% of the time. The same model is honest about one question and not
about another, so check calibration again whenever you change the question.

### 5. Correct the confidence

The same command fits a **temperature**: one number that spreads out or sharpens all probabilities. It is chosen on `dev` and
checked on `test`.

| Question | Temperature | Error on test before | After |
|---|---|---|---|
| bare | 2.85 | 0.310 | 0.124 |
| described | 0.95 | 0.059 | 0.049 |

A temperature near 1 means there was little to fix. Note what does not change: accuracy. The `bare` question is still wrong
two times in three. It just stops claiming otherwise.

### 6. Choose when to ask a person

Write `choose_threshold()`, then try several targets:

```bash
uv run evaluate.py triage --target 0.90
uv run evaluate.py triage --target 0.98
uv run evaluate.py triage --target 0.95       # the last one you run is saved for triage.py
```

| Target | Automatic on test | Right on test | Mistakes |
|---|---|---|---|
| 90% | 92% | 88.0% | 22 |
| 95% | 80% | 94.3% | 9 |
| 98% | 60% | 98.3% | 2 |

Two of the three land just under their target on `test`. That is normal. The threshold was picked because it looked good on
`dev`, and some of that was luck. The 95% range next to each result shows how little 200 reports can tell you: for the
middle row it runs from 90% to 97%.

Which target is right? That is a business question. What does a report sent to the wrong crew cost, and what does a
minute of an inspector's time cost?

Run step 2 again. `triage.py` now uses your threshold, and "crew says car rides rough" should go to a person.

### 7. Try the boring alternative

```bash
uv run baseline.py       # a few seconds
```

This trains a classic model on past shop codes. It counts words and learns a weight for each: no GPU, no language model.

| Training reports | Right on test |
|---|---|
| **0, decision model** | **82%** |
| 25 | 54% |
| 50 | 64% |
| 100 | 75% |
| 200 | 87% |
| 500 | 91% |
| all 14,457 | 92% |

With no labels, the decision model wins. Somewhere between 100 and 200 labelled reports, the classic model overtakes it, and with
all of them it handles 96% of reports automatically at the same target. It also takes less than a millisecond per report, against about half a second.

So use a decision model to start on day one, when a category is new, or when the options change often. Use the labels you
collect along the way to train something simpler. Our reports are synthetic and use a limited vocabulary, which flatters the
classic model. Real text would move the crossing point, so measure it.

### 8. Find what it cannot do

A flange worn to 7/8 inch or less is defective. We put that rule in the question and change only the reading:

```bash
uv run limits.py
```

Our model says "defective" with 79% to 90% confidence for *every* reading, from a healthy 1-1/4 inch to a worn-out 5/8. It
reacts to the words and ignores the number. Its confidence gives no warning, because calibration was only checked on a different
question.

The rule is one line of code: `inches <= 7 / 8`. Let the model find *which* part a report is about, and let code apply the limit.
Exercise 03 trains a model to pull the number out of the text.

## Verification

```bash
uv run verify.py
```

It checks your functions, the data, accuracy, triage on `test`, one clear report and one vague one. It should end with
`Exercise complete.`

Can you explain these to a colleague?

1. A model is 80% accurate. Why isn't that enough to decide whether to use it?
2. Why choose the threshold on `dev` and report the result on `test`?
3. After six months the shop starts using new words. Which numbers would you watch to notice?

## Try next

- Add an option `unclear: "only a symptom, no part named"`, and send it to a person. Does it catch the vague reports that slip through?
- Compare the results per shop. `SHOP-F` opened late and uses its own jargon. Which approach copes better?
- Ask a yes/no question (`"type": "noul"`): "Is something broken or missing?" How would you check it?
- Give the same task to the chat model from 01. Compare accuracy and speed. How would you get a confidence out of it?
- Try a bigger sibling, `ggml-org/vllm-d3-lite-GGUF` (1.1 GB): change the file name in `servers.sh`, and delete `out/answers-*`.

## What else can you do with decision models?

- Decide whether a question needs RAG, a database query or a person before calling a slower model.
- Check a chat model's answer: "Does this source support this claim?"
- Flag urgent or safety-related messages, using a low threshold so that few are missed.
- Clean up old records: list work orders whose component code looks wrong.

They fit poorly when the options can't be listed in advance, or when the answer needs arithmetic or several steps of
reasoning.

## Troubleshooting

| Problem | Fix |
|---|---|
| `No answer from http://127.0.0.1:8082` | `../00-setup/servers.sh start decide` |
| `No repair records yet` | `python3 ../data/repair-records/generate.py` |
| A run was interrupted | Run it again. Finished answers are kept in `out/` |
| `This needs soften() in exercises.py` | Write it, or put `S1_SOLUTIONS=1` before the command to use ours |

## Teardown

```bash
../00-setup/servers.sh stop
rm -rf out .venv                       # removes the data sets, saved answers and packages
```

This leaves your code, the generated work orders and the models for the next exercise.
