# 03: Teach a small model to read repair reports (LoRA)

"SIDE BRG CLR AT B-END TOT 1-3/16 IN" holds a component, a location and a measurement, but no database can use it like that.
You will fine-tune a small language model to turn such reports into structured data, and let code apply the federal limit.

**Time:** one to two days. **You need:** [00-setup](../00-setup/) finished. Exercise 02 helps, because step 8 there shows
why we do this.

## What you will learn

- When fine-tuning is worth it, and why you try a good prompt first.
- What **LoRA** is: training about 1% of a model's weights as a small add-on file.
- How to prepare training examples, and which part of them the model should learn from.
- How to read a training run: loss, epochs and overfitting.
- How to run your own adapter in llama.cpp, and switch it on and off.

```
examples ──train.py──▶ adapter ──convert.py──▶ adapter.gguf ─┐
                                                             ▼
report ──────────────extract.py──────────▶ small model + adapter ──▶ {component, location, measurement, value}
                                                                                         │
                                                            49 CFR limits, in code ◀─────┘
```

| File | Role |
|---|---|
| `exercises.py` | **Yours to write:** three short functions |
| `task.py` | The task: fields, allowed values and prompts |
| `data.py`, `train.py`, `convert.py`, `extract.py`, `evaluate.py` | The pipeline, one file per stage |
| `colab_train.ipynb` | Optional: run the training step on a free Google Colab GPU |
| `check_lora.py`, `solutions.py`, `verify.py` | A look inside the adapter, our versions of your functions, and the final check |

## Set up

```bash
./00-setup/fetch_models.sh                         # from the top folder; skips what you already have
./00-setup/servers.sh stop                         # frees memory
./00-setup/servers.sh start extract
python3 data/repair-records/generate.py            # if you skipped exercise 02
cd 03-lora && uv sync                              # about 1 GB; run everything below from this folder
```

The model is SmolLM2-360M-Instruct, about a tenth the size of the chat model in 01. That is what makes training possible on
a laptop. The first training run downloads its full-precision version (0.7 GB).

## Steps

### 1. Build the examples

```bash
uv run data.py
```

This writes 600 examples to train on, 100 to watch progress (`dev`) and 150 to judge the result (`test`), split by time as in
exercise 02. Real projects pay experts to write these answers. Ours come from the generator.

- Vague reports get the component `unclear`. If you never show a model how to say "I don't know", it will not.
- Reports that appear word for word in training are kept out of `dev` and `test`. A model gets those right by memory.

### 2. Decide what the model should not do

The target for the value is the text as written, such as `"1-3/16"`, not `1.1875`. Copying is easy for a language model.
Arithmetic isn't, and code does it perfectly. Write `parse_inches()` in `exercises.py`, then:

```bash
uv run test_exercises.py
```

### 3. Try a prompt first

Fine-tuning costs time and has to be redone when the task changes. Read `LONG_PROMPT` and `EXAMPLES` in `task.py`, then
score that prompt on the small model, and on the 4B chat model from exercise 01:

```bash
uv run evaluate.py --model base --limit 50
../00-setup/servers.sh start chat
uv run evaluate.py --model chat --limit 50          # about 3 minutes without a GPU
../00-setup/servers.sh stop chat
```

The server forces every reply into valid JSON with allowed values (`SCHEMA` in `extract.py`). So format is not the problem, and
every mistake you see is one of content.

Look closely at the small model's mistakes. Asked about "winder chain busted at A-end", it answered that the side bearing
clearance was 1.125 inches. That is one of our own examples from the prompt, repeated back.

### 4. Write the two ideas behind LoRA training

**Learn from the answer only.** A language model learns by predicting the next token. We want it to learn to write answers, not
reports, so the prompt gets the label -100, which means "don't score this". Write `mask_prompt()`.

**Train a small correction.** One layer of this model multiplies by a grid of 960 × 960 numbers. LoRA freezes the grid and adds
two thin ones, 960 × 8 and 8 × 960. Multiplied together they have the shape of the full grid, with 60 times fewer numbers to
train. The 8 is the **rank**. Write `lora_layer()`, and run the tests again.

### 5. Train

```bash
../00-setup/servers.sh stop         # training wants the whole CPU
uv run train.py                     # 14 minutes on our laptop without a GPU
```

No time, or curious about GPUs? Open [`colab_train.ipynb`](colab_train.ipynb) in
[Google Colab](https://colab.research.google.com/) (File → Upload notebook). It runs the same script and needs a Google
account. It also uploads the training data to Google, which is only acceptable because our data is synthetic.

While it runs, read `train.py`. The loop has five lines that matter: measure the loss, work out how each weight should change,
limit the change, apply it, reset. Our run:

| | Train loss | Dev loss |
|---|---|---|
| before training | | 1.923 |
| epoch 1 | 0.427 | 0.061 |
| epoch 2 | 0.024 | 0.013 |
| epoch 3 | 0.004 | 0.007 |

- **Loss** is how surprised the model is by the right answer. Lower is better.
- **Dev loss** is the one to watch. If it rises while train loss falls, the model has started to memorise. The script
  keeps the adapter from the best epoch.

Then look inside the result, and check your formula against the real library:

```bash
uv run check_lora.py
```

### 6. Use it

```bash
uv run convert.py                         # into llama.cpp's format, 9 MB
../00-setup/servers.sh start extract      # finds out/adapter.gguf by itself
uv run extract.py "SIDE BRG CLR AT B-END TOT 1-3/16 IN"
uv run extract.py "SIDE BRG CLR AT B-END TOT 1-3/16 IN" --model base
uv run evaluate.py --model tuned
```

`base` and `tuned` are the same server and the same model file. Each request says whether the adapter is on, so one
server could hold a different adapter for every customer or task.

Our results on `test`:

| Field | Small model, long prompt | 4B chat model, long prompt | Small model + adapter |
|---|---|---|---|
| component | 30% | 82% | 95% |
| location | 72% | 100% | 99% |
| measurement | 68% | 84% | 95% |
| value | 78% | 98% | 99% |
| **all four right** | **10%** | **70%** | **92%** |
| seconds per report | 0.8 | 3.8 | 0.9 |

The first two columns use the first 50 reports, to save time. On those same 50 the adapter gets 90%.

The small model with 14 minutes of training beats one ten times its size, at a quarter of the time per report. But the 4B
model needed no examples and no training. For a hundred reports a month, or while the task is still changing, 70% and a
better prompt might be the right answer. Our reports are also synthetic and follow a limited set of patterns, so expect lower scores on real ones.

### 7. Read the mistakes

92% sounds good. Look at what the other 8% can do. These are real outputs from our run, passed through the limits:

| Report | What went wrong | Tool says | Truth |
|---|---|---|---|
| high flange at R1, height 1.5 inches | read as flange *thickness* | within the limit | **defective** |
| TREAD WEAR AT R3, FLANGE HEIHGT 1-9/16" | read as flange *thickness* | within the limit | **defective** |
| falnge wear at L1, gaged 0.625 inches | read as the length of a flat spot | within the limit | **defective** |

Three of the 74 reports with a measurement came out as safe when they were not. The number was copied correctly, the
arithmetic was perfect, and the answer was still wrong, with nothing to warn you. Two of the three contain a typo.

Before anyone relied on this, you would want a second check. Which would you choose?

- Reject a component and measurement that don't belong together, such as `brakes` with `flange_height_in`. Would it have caught
  any of these three?
- Reject a value outside the plausible range for that measurement.
- Ask the decision model from exercise 02 a question about the same report, and send disagreements to a person.

### 8. How many examples do you need?

Labelled examples cost money, so this is usually the first question a manager asks. Train on fewer and compare:

```bash
uv run train.py --limit 100 --out out/adapter-100       # 3 minutes; then try it with --epochs 9
uv run convert.py --adapter out/adapter-100 --out out/adapter-100.gguf
../00-setup/servers.sh stop extract
ADAPTER=03-lora/out/adapter-100.gguf ../00-setup/servers.sh start extract
uv run evaluate.py --model tuned
```

| Examples | Epochs | Training time | Dev loss | All four right on test |
|---|---|---|---|---|
| 100 | 3 | 3 min | 0.199 | 28% |
| 100 | 9 | 10 min | 0.057 | 71% |
| 600 | 3 | 14 min | 0.007 | 92% |

Our first conclusion was "100 examples are not enough: 28%". That was wrong. With fewer examples, 3 epochs also means six times
fewer training steps, so we had changed two things at once. Given more epochs, the same 100 examples reach 71%. More examples
still win, but by far less than it first seemed.

Afterwards, restart the server without `ADAPTER` to get your full adapter back.

## Verification

```bash
uv run verify.py          # about 3 minutes without a GPU
```

It checks your functions, your formula against the library, the score on `test` before and after training, and two readings on
either side of a limit. It should end with `Exercise complete.`

Can you explain these to a colleague?

1. Why did we try prompting first, and what would have made us stop there?
2. What would happen if you didn't mask the prompt?
3. Dev loss rises from epoch 2 to epoch 3. What do you do?

## Try next

- Train with `--rank 2` and `--rank 32`. How do file size, dev loss and test score change?
- Train on one shop's reports only and test on the others. Which words does it miss?
- Feed `extract.py` text that is not a repair report. What does it do, and what should it do?
- Write a few regular expressions for the value and location. Where do they beat the model, and where do they break?

## What else can you do with fine-tuning?

- Match a house style: work orders or customer emails that always read the same way.
- Replace a large hosted model with a small local one for a single, frequent task.
- Teach shop abbreviations and part names that general models don't know.
- Tune an embedding model (exercise 01) or a decision model (exercise 02) on your own labels.

It is the wrong tool for facts that change, such as rules and prices. Use RAG for those: updating a document is easier than
retraining a model, and you can cite it.

## Troubleshooting

| Problem | Fix |
|---|---|
| `No answer from http://127.0.0.1:8083` | `../00-setup/servers.sh start extract` |
| `The server has no adapter` | Run `convert.py`, then stop and start the `extract` server |
| Training is killed, or the laptop freezes | Memory: stop the model servers, close the browser, or use `--batch 4` |
| Colab says `No GPU` | Runtime → Change runtime type → T4 GPU. Free GPUs run out at busy times, so try later |
| `This needs mask_prompt() in exercises.py` | Write it, or put `LORA_SOLUTIONS=1` before the command to use ours |

## Teardown

```bash
../00-setup/servers.sh stop
rm -rf out/adapter .venv ../tools/llama.cpp-b13368
hf cache rm model/HuggingFaceTB/SmolLM2-360M-Instruct      # the full-precision download
```

This keeps `out/adapter.gguf` and the data sets, because the capstone uses your model. If you skip the capstone, delete `out` too.
Your code stays in `exercises.py`.
