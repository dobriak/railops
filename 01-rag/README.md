# 01: Answer rail car questions from the regulations (RAG)

A mechanic asks "how thin can a wheel flange get?" A language model may guess. You will build a tool that looks the rule
up, answers from it, and shows where the answer came from.

**Time:** about a day, including the experiments. **You need:** [00-setup](../00-setup/) finished and its smoke test passing.

## What you will learn

- Why retrieval-augmented generation (RAG) is mostly a **search** problem.
- How to cut documents into **chunks**, and why the cut matters.
- How **vector** search (by meaning) and **keyword** search (by word) fail in different ways, and how to combine them.
- How to **measure** the result instead of trusting a few good examples.
- How to make a model cite its sources, and admit when they don't hold the answer.

```
documents ──chunk.py──▶ chunks ──index.py──▶ Postgres (text + vectors)
                                                 │
question ───────────────search.py────────────────┘──▶ best chunks ──ask.py──▶ answer [1] + sources
```

| File | Role |
|---|---|
| `exercises.py` | **Yours to write:** three short functions |
| `chunk.py`, `index.py`, `search.py`, `ask.py` | The pipeline, one file per stage |
| `questions.jsonl`, `evaluate.py` | 34 test questions, and the scoring |
| `solutions.py`, `verify.py` | Our versions of your functions, and the final check |

## Set up

Run everything from this folder. The models must be running (`../00-setup/servers.sh status`).

```bash
cd 01-rag
uv sync                        # Python packages
docker compose up -d --wait    # Postgres with the pgvector extension, on port 5433
```

## Steps

### 1. Cut the documents into chunks

```bash
uv run chunk.py --show 215.103
```

Read what it prints. Each chunk is one rule, or part of one, with its heading and a citation. Then open `chunk.py`:

- The regulation is XML, so splitting by section is easy. The manual is a PDF, and most of the code deals with that.
- `pack()` repeats a list's opening line when it splits the list. Find chunk 2 of 215.103. What would "(i) A wheel on the
  car has been welded" mean on its own?

### 2. Store them with their vectors

```bash
uv run index.py
```

This computes 646 vectors, which takes about 5 minutes without a GPU. Read ahead while it runs. Results are cached, so running it
again takes seconds.

### 3. Search in two ways

```bash
uv run search.py "grease dripping from the axle end" --mode vector
uv run search.py "grease dripping from the axle end" --mode keyword
uv run search.py "yoke" --mode vector
uv run search.py "yoke" --mode keyword
```

Vector search copes with everyday words that the rules never use. Keyword search needs a shared word, but it is quick and
easy to explain. Read `KEYWORD` in `search.py`: it is **BM25**, the standard keyword score, in which rare words count for more.

### 4. Measure it

Your impression from two queries is not evidence. `questions.jsonl` lists 34 questions with the section that answers each
one. Four have no answer in our documents, on purpose.

Write `reciprocal_rank()` in `exercises.py`, then:

```bash
uv run test_exercises.py
uv run evaluate.py retrieval --mode vector
uv run evaluate.py retrieval --mode keyword
```

- **hit@5**: how often the right section is among the first five results.
- **MRR** (mean reciprocal rank): the average of your function. Higher means the right section sits nearer the top.

Look at which questions each mode misses. Are they the same ones?

### 5. Combine them

Write `fuse()`, run its tests, then compare all three modes:

```bash
uv run evaluate.py retrieval
```

Our results:

| Mode | hit@1 | hit@5 | MRR |
|---|---|---|---|
| vector | 77% | 97% | 0.86 |
| keyword | 67% | 83% | 0.73 |
| hybrid | 80% | 97% | 0.87 |

Hybrid is barely ahead of vector here. With 30 questions, one question is worth 3 points, so this is not proof that it is
better. That is a real finding: "best practice" still has to be measured on your own data.

We nearly got this wrong. Our first version used Postgres's built-in `ts_rank`, which ignores how rare a word is. Keyword
search scored 23% on hit@1, and hybrid did *worse* than vector alone. Only the measurement showed it.

**Optional experiment, about 4 minutes without a GPU.** Most tutorials cut text every N words. Try it:

```bash
uv run chunk.py --strategy fixed && uv run index.py --collection fixed
uv run evaluate.py retrieval --collection fixed
```

We got 80% on hit@5 for all three modes, against 97% for hybrid search on sections. A 200-word cut can mix the end of one
rule with the start of the next. Its citation then has to pick one, and short rules lose out.

### 6. Answer with citations

Write `check_citations()`, then ask something:

```bash
uv run ask.py "How thin can a wheel flange get before the car is defective?"
uv run ask.py "How much does a replacement wheel set cost?"
uv run evaluate.py answers          # 8 questions, about 4 minutes without a GPU
```

Read `SYSTEM` in `ask.py`. The instructions ask for citations, but only your function checks that they point to a real
source. It cannot tell whether that source supports the claim, so open one and see for yourself.

On all 34 questions (`--all`, about 15 minutes) we scored 32 correct, with every citation valid and all four unanswerable
questions declined. The two misses are different kinds of failure:

- **Rail clearance:** search never found the right section, so the model had nothing to work from.
- **Passing a repair track with bad brakes:** the model said yes. The rule requires the *nearest available* repair location.

Now distrust the 32. The scorer only looks for a phrase such as "1/4", so read the answers yourself. Three we scored as
correct are wrong at the edge:

- **Side frame crack:** the model said "more than 1/4 inch". The regulation says "1/4 of an inch **or more**". The FRA manual
  uses the looser wording, and the model followed it despite being told to prefer the regulation.
- **Wheel rim:** the model said the minimum is 11/16 inch. At exactly 11/16 the wheel is already defective.
- **Leaking cushioning unit:** the model said it is defective whether or not a condition indicator is fitted. § 215.129(c)
  applies to leaks only when there is **no** indicator.

A valid citation and a matching number do not make an answer right. That is why this tool shows its sources, and why a
qualified person decides.

### 7. Watch outdated guidance cause a wrong answer

The index also holds brake test pages from the 2013 manual. They are marked as superseded, and search skips them.
Ask with and without them:

```bash
uv run ask.py "How long can a train stay disconnected from a source of compressed air without needing a Class I brake test?"
uv run ask.py "How long can a train stay disconnected from a source of compressed air without needing a Class I brake test?" --include-superseded
```

The limit used to be 4 hours and is now 24. With the old manual included, our model answered 4 hours and cited a real
source, so `check_citations()` was satisfied. Now try "We lost the yard air last night. After how many hours do we have to
redo the Class I brake test?" The old page ranks first again, but our model picked the right limit. A failure that comes
and goes with the wording is easy to miss in a demo.

The fix is not a better model. It is one condition in the SQL (`current OR ...`) and someone who keeps that flag true.

## Verification

```bash
uv run verify.py
```

It checks your functions, the index, search quality, one cited answer and one refusal. It should end with
`Exercise complete.`

Can you explain these to a colleague?

1. An answer is wrong. How do you tell whether search or the model is to blame?
2. Why does the question set include questions with no answer?
3. Which matters more here: a bigger chat model, or better retrieval? What would you measure to find out?

## Try next

- Add five questions in your own words, including shop slang. Which ones fail, and why?
- Add the track manuals, or 49 CFR Part 238 for passenger cars. Do the old scores hold as the collection grows?
- Remove the two prefixes in `common.py`, clear `out/sections-vectors.jsonl`, index again and measure.
- Pass 2 or 8 chunks to the model instead of 4 (`limit` in `ask.py`). What happens to accuracy and speed?
- Add a **reranker**: a small model that rereads the top 20 results and reorders them.

## What else can you do with RAG?

- Search past work orders for "have we seen this failure before?"
- Help new inspectors find the rule behind a defect code.
- Compare editions of a manual and list what changed.
- Let customer service look up repair status notes in plain language.

It fits poorly when the answer needs counting or arithmetic ("how many wheel sets did we replace in May?"). Use SQL there.

## Troubleshooting

| Problem | Fix |
|---|---|
| `No answer from http://127.0.0.1:8080` or `8081` | `../00-setup/servers.sh start` |
| `Cannot reach the database` | `docker compose up -d --wait` |
| Port 5433 is in use | Change it in `compose.yaml`, and set `DATABASE_URL` to match |
| `This needs fuse() in exercises.py` | Write it, or put `RAG_SOLUTIONS=1` before the command to use ours |

## Teardown

```bash
docker compose down --volumes          # removes the database and its data
rm -rf out .venv                       # removes chunks, cached vectors and packages
../00-setup/servers.sh stop
```

This leaves your code in `exercises.py`, and the models for the next exercise. To free the disk space too, run
`docker image rm pgvector/pgvector:1.0.0-pg18`.
