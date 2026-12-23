"""Final check: uv run verify.py     (seconds, once steps 1 to 6 are done)"""

import json
import subprocess
import sys

from common import HERE, OUT, load
from evaluate import SETTINGS, judge, predict, triage as measure
from triage import triage

results = []


def report(name: str, ok: bool, detail: str) -> None:
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}", flush=True)


tests = subprocess.run([sys.executable, HERE / "test_exercises.py"], capture_output=True, text=True)
report("your functions", tests.returncode == 0, "all correct" if tests.returncode == 0 else "run test_exercises.py")

ready = all((OUT / f"{name}.jsonl").exists() for name in ("train", "dev", "test"))
leaks = sum(r["report"].startswith("[") for r in load("train") + load("dev") + load("test")) if ready else 0
report("data", ready and not leaks, "clean" if ready and not leaks else "run data.py")
report("threshold", SETTINGS.exists(), "chosen" if SETTINGS.exists() else "run evaluate.py triage")
if not all(results):
    sys.exit("\nFix these first, then run this again.")

settings = json.loads(SETTINGS.read_text())
rows, probabilities = predict("test", settings["question"])
_, right = judge(rows, probabilities)
score = sum(right) / len(right)
report("accuracy on test", score >= 0.75, f"{score:.0%} (need 75%)")

outcome = measure(settings["question"], 0.95)
print()
share, accurate = outcome or (0, 0)
settings = json.loads(SETTINGS.read_text())  # the threshold just chosen, whatever target was used before
report("triage at a 95% target", share >= 0.3 and accurate >= 0.9,
       f"{share:.0%} automatic, {accurate:.0%} right on test (need 30% and 90%)")

clear, _ = triage("broken knuckle at B-end", settings)
report("a clear report is routed", clear == "coupler_draft", str(clear or "sent to a person"))
vague, _ = triage("car set out by crew, see inspector", settings)
report("a vague report goes to a person", vague is None, "sent to a person" if vague is None else f"routed to {vague}")

print("\nExercise complete." if all(results) else "\nNot there yet.")
sys.exit(not all(results))
