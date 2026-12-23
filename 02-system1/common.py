"""Shared plumbing: paths, the model server and loading data. Nothing to learn here."""

import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORDS = HERE.parent / "data" / "repair-records" / "out"
OUT = HERE / "out"
DECIDE_URL = os.environ.get("DECIDE_URL", "http://127.0.0.1:8082")


def die(message: str):
    sys.exit(f"\n{message}")


def decide(report: str, question: dict) -> dict:
    """Ask the decision model one question about one report. Returns its answer object."""
    body = {"state": report, "questions": {"q": question}}
    request = urllib.request.Request(f"{DECIDE_URL}/v1/systemone", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)["answers"]["q"]
    except urllib.error.HTTPError as e:
        die(f"{DECIDE_URL} answered {e.code}: {e.read().decode(errors='replace')[:300]}")
    except (urllib.error.URLError, ConnectionError):
        die(f"No answer from {DECIDE_URL}. Start the model with: ../00-setup/servers.sh start decide")


def decide_all(reports: list[str], question: dict) -> list[dict]:
    """The same for many reports. Answers are saved, so only new reports or questions cost time."""
    OUT.mkdir(exist_ok=True)
    key = hashlib.sha256(json.dumps(question).encode()).hexdigest()[:12]
    path = OUT / f"answers-{key}.jsonl"
    saved = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue  # a line cut short when a run was interrupted
            saved[row["report"]] = row["answer"]
    todo = [r for r in dict.fromkeys(reports) if r not in saved]
    started = time.time()
    with path.open("a", encoding="utf-8") as f:
        for i, report in enumerate(todo, 1):
            saved[report] = decide(report, question)
            f.write(json.dumps({"report": report, "answer": saved[report]}) + "\n")
            f.flush()
            if i % 10 == 0 or i == len(todo):
                left = (time.time() - started) / i * (len(todo) - i)
                print(f"\r  asking the model: {i}/{len(todo)}, {left:.0f}s left   ", end="", file=sys.stderr, flush=True)
    if todo:
        print(file=sys.stderr)
    return [saved[r] for r in reports]


def load(name: str) -> list[dict]:
    path = OUT / f"{name}.jsonl"
    if not path.exists():
        die("No data yet. Run: uv run data.py")
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def yours(name: str):
    """Fetch a function from exercises.py, or from solutions.py if S1_SOLUTIONS=1."""
    if os.environ.get("S1_SOLUTIONS") == "1":
        import solutions as module
    else:
        import exercises as module
    function = getattr(module, name)

    def call(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except NotImplementedError:
            die(f"This needs {name}() in exercises.py. Write it, or use ours: put S1_SOLUTIONS=1 before the command.")
    return call
