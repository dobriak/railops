# 00: Setup

Get your laptop ready: a local model server, four models and the source documents. Allow 30 minutes, mostly downloads
(about 4 GB). Run every command from the top folder of this repository.

## What you will learn

- What a local model is: one file of numbers, plus a server program that runs it.
- Three kinds of model:
  - A **chat model** writes text. Ours is Qwen3.5-4B. "4B" means 4 billion parameters, stored in 2.6 GB because each
    number is rounded to about 4 bits (**quantization**).
  - An **embedding model** turns text into a list of numbers (a **vector**), so that texts with similar meaning get
    similar numbers. Ours is EmbeddingGemma 2.
  - A **decision model** picks between options you give it, with a probability for each. Ours is vllm-d3-edge, and you
    will meet it in exercise 02.

## Steps

### 1. Check your tools

```bash
uv --version && hf version && docker info --format '{{.ServerVersion}}'
```

Missing something? The links are in the [main README](../README.md).

### 2. Install llama.cpp

```bash
./00-setup/install_llama.sh
```

This puts one pinned version in `tools/llama`. It runs outside Docker because containers on a Mac cannot use the GPU.
On an Intel Mac, run `brew install llama.cpp` instead.

### 3. Download the models

```bash
./00-setup/fetch_models.sh
```

### 4. Collect the documents

The FRA website refuses scripted downloads, so save these two PDFs with your browser, keeping their names:

- [Motive Power and Equipment Compliance Manual, 2026](https://railroads.dot.gov/sites/fra.dot.gov/files/2026-05/Motive_Power_and_Equipment_Compliance_Manual_2026.pdf)
- [The 2013 edition of the same manual](https://railroads.dot.gov/sites/fra.dot.gov/files/2020-05/MPEComplianceManual2013.pdf), which you will use to see what outdated guidance does

Then run this with the folder you saved them in. It copies them and downloads 49 CFR Parts 215, 231 and 232.

```bash
python3 00-setup/fetch_documents.py --pdf-dir ~/Downloads
```

### 5. Start the models

```bash
./00-setup/servers.sh start      # also: status, stop
```

This starts the chat and embedding models, which use about 5 GB of memory between them. Exercise 02 starts the decision
model by name: `servers.sh start decide`. The fourth model is the small one you will fine-tune in exercise 03.

## Verification

```bash
python3 00-setup/smoke_test.py
```

You should see seven lines starting with `ok`, then `Ready for 01-rag.` The embedding line shows the idea behind the next
exercise: a question about wheel flanges scores closer to a wheel rule than to a brake rule.

Note the tokens per second on the last line. A token is about three quarters of a word. A laptop without a GPU manages
about 8, so answers take most of a minute. A recent Mac is much faster.

## What else can you do with this?

- **Chat in the browser:** open <http://127.0.0.1:8080>.
- **Reuse existing code:** the server speaks the OpenAI API, so most client libraries work if you change the base URL.
- **Keep data on site:** nothing you type leaves the laptop, which matters when a shop won't share its records.
- **Try other models:** Hugging Face has thousands in the same GGUF format.

## Troubleshooting

| Problem | Fix |
|---|---|
| Docker: `permission denied` on Linux | `sudo usermod -aG docker $USER`, then log out and back in |
| Docker: not running on a Mac | Start Docker Desktop |
| `port 8080 is used by another program` | Stop that program, or change the port in `servers.sh` and set `CHAT_URL` |
| A server does not start | Read `.run/chat.log` or `.run/embed.log`. Often it is memory: close some applications |
| macOS blocks `llama-server` | `xattr -dr com.apple.quarantine tools/llama` |

## Teardown

Stop the models at the end of the day:

```bash
./00-setup/servers.sh stop
```

When you have finished every exercise, this deletes the downloads and frees about 4 GB:

```bash
rm -rf models tools corpus .run
```

Next: [01-rag](../01-rag/)
