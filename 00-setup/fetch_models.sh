#!/usr/bin/env bash
# Download the models for 01-rag (3 GB) and 02-system1 (0.8 GB)
# and 03-lora (0.4 GB) into models/.
# Files you already have are not downloaded again.
# Revisions are pinned: a changed upload cannot change your results.
set -euo pipefail
cd "$(dirname "$0")/.."

get() { hf download "$1" "$2" --revision "$3" --local-dir models; }
get unsloth/Qwen3.5-4B-GGUF       Qwen3.5-4B-Q4_K_M.gguf     e87f176479d0855a907a41277aca2f8ee7a09523
get ggml-org/embeddinggemma-2-GGUF embeddinggemma-2-Q8_0.gguf 6ea3e3a309d12a4779cfda98b8c19800d2d5da71
get ggml-org/vllm-d3-edge-GGUF   vllm-d3-edge-Q8_0.gguf     e59a4bd76e00c243e08f01182f55fd1893142d95
get HuggingFaceTB/SmolLM2-360M-Instruct-GGUF smollm2-360m-instruct-q8_0.gguf 593b5a2e04c8f3e4ee880263f93e0bd2901ad47f
ls -lh models/*.gguf
