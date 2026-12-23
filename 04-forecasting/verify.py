"""Final check: uv run verify.py     (about 15 seconds)"""

import subprocess
import sys

import numpy as np

from backtest import compare, coverage, run
from data import HERE, RAIL, SHOPS
from plan import costs

results = []


def report(name: str, ok: bool, detail: str) -> None:
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}", flush=True)


tests = subprocess.run([sys.executable, HERE / "test_exercises.py"], capture_output=True, text=True)
report("your functions", tests.returncode == 0, "all correct" if tests.returncode == 0 else "run test_exercises.py")
report("shop data", SHOPS.exists(), "found" if SHOPS.exists() else "run ../data/repair-records/generate.py")
report("railroad data", RAIL.exists(), "found" if RAIL.exists() else "run data.py")
if not all(results):
    sys.exit("\nFix these first, then run this again.")

shops = run("shops")
for name, outcome in (("our shops", shops), ("real chemical carloads", run("chemicals"))):
    better = 1 - compare(outcome)["chronos"]
    report(f"beats a 13-week average on {name}", better > 0, f"{better:.0%} smaller miss")

inside = float(np.mean([coverage(*pair) for pair in shops["chronos"].values()]))
report("honest range", 0.7 <= inside <= 0.9, f"the 80% range held the real value {inside:.0%} of the time")

table = costs(shops, short=4, idle=1)["chronos"]
report("the right quantile saves money", table[0.8] < table[0.5], f"{table[0.8]:.1f} a week, against {table[0.5]:.1f} for the middle")

leak = compare(run("shops", leak=True))["last value"]
clean = compare(shops)["last value"]
report("the leak flatters the worst method", leak < clean - 0.1, f"{clean - 1:+.0%} without it, {leak - 1:+.0%} with it")

print("\nExercise complete." if all(results) else "\nNot there yet.")
sys.exit(not all(results))
