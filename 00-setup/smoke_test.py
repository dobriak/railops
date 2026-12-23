#!/usr/bin/env python3
"""Check that this laptop is ready. Standard library only."""

import json
import os
import shutil
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
failures = 0


def check(name, fn):
    global failures
    try:
        print(f"ok    {name}: {fn()}")
    except Exception as e:
        failures += 1
        print(f"FAIL  {name}: {e}")


def need(condition, message):
    if not condition:
        raise RuntimeError(message)


def post(port, path, body):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)


def memory():
    gb = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9
    need(gb > 15, f"{gb:.0f} GB found, 16 GB needed")
    return f"{gb:.0f} GB"


def disk():
    gb = shutil.disk_usage(ROOT).free / 1e9
    need(gb > 10, f"only {gb:.0f} GB free, 10 GB needed")
    return f"{gb:.0f} GB free"


def tools():
    missing = [t for t in ("uv", "docker", "hf") if not shutil.which(t)]
    need(not missing, "not installed: " + ", ".join(missing))
    return "uv, docker, hf"


def docker():
    r = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True, text=True, timeout=30)
    need(r.returncode == 0, (r.stderr.strip().splitlines() or ["not running"])[-1])
    return f"daemon {r.stdout.strip()}"


def documents():
    found = list((ROOT / "corpus").glob("*"))
    need(len(found) >= 5, "run 00-setup/fetch_documents.py")
    return f"{len(found)} files"


def embedding():
    texts = ["task: search result | query: how thin can a wheel flange get",
             "title: none | text: A wheel flange worn to 7/8 of an inch or less is defective.",
             "title: none | text: The hand brake must be tested before departure."]
    query, near, far = (d["embedding"] for d in post(8081, "/v1/embeddings", {"input": texts})["data"])
    a, b = (sum(x * y for x, y in zip(query, v)) for v in (near, far))
    need(len(query) == 768 and a > b, f"unexpected result: {len(query)} dimensions, {a:.2f} vs {b:.2f}")
    return f"768 dimensions; wheel text {a:.2f} is closer than brake text {b:.2f}"


def chat():
    r = post(8080, "/v1/chat/completions", {
        "messages": [{"role": "user", "content": "In one short sentence, what does a freight car coupler do?"}],
        "max_tokens": 60, "temperature": 0, "chat_template_kwargs": {"enable_thinking": False}})
    text = r["choices"][0]["message"]["content"].strip()
    need("car" in text.lower(), f"unexpected answer: {text!r}")
    return f"{text}  ({r['timings']['predicted_per_second']:.0f} tokens/s)"


for fn in (memory, disk, tools, docker, documents, embedding, chat):
    check(fn.__name__, fn)
print("\nReady for 01-rag." if not failures else f"\n{failures} check(s) failed. See Troubleshooting in 00-setup/README.md.")
raise SystemExit(bool(failures))
