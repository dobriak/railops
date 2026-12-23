# RailOps AI exercises

Hands-on exercises for software engineers who build products for freight car repair shops and operators.
No machine learning background is needed. Everything runs on your laptop, and no account or API key is required.

| # | Exercise | You will build | Status |
|---|---|---|---|
| [00](00-setup/) | Setup | A working laptop: local models and the source documents | ready |
| [01](01-rag/) | Retrieval (RAG) | A rule finder that answers from federal regulations and cites them | ready |
| [02](02-system1/) | System 1 decision models | Fast triage of repair reports that knows when to ask a person | ready |
| [03](03-lora/) | Fine-tuning (LoRA) | A small model that turns messy reports into structured data. Optional Google Colab route | ready |
| [04](04-forecasting/) | Time-series forecasting | A weekly workload forecast for repair shops | ready |
| [05](05-capstone/) | Capstone | Your work from 01 to 03 as one system: report → triage → cited rule → draft work order that a person approves | ready |

**Pace:** one week covers 00–02, two weeks adds 03 and 04, and three weeks adds the capstone.

**You need:** a Mac or Linux laptop with 16 GB of memory and 15 GB of free disk, plus
[Docker](https://docs.docker.com/get-started/get-docker/), [uv](https://docs.astral.sh/uv/getting-started/installation/)
and the Hugging Face CLI (`uv tool install hf`).

`data/repair-records/` generates the synthetic work orders used from exercise 02 on.

> These are training exercises. Do not use their output to decide whether a car is safe to run.
