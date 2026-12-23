"""Final check: uv run verify.py     (about 3 minutes without a GPU)"""

import subprocess
import sys

from check_lora import check
from evaluate import OUT, evaluate
from extract import extract, has_adapter, verdict

results = []


def report(name: str, ok: bool, detail: str) -> None:
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}", flush=True)


tests = subprocess.run([sys.executable, OUT.parent / "test_exercises.py"], capture_output=True, text=True)
report("your functions", tests.returncode == 0, "all correct" if tests.returncode == 0 else "run test_exercises.py")
trained = (OUT / "adapter" / "adapter_config.json").exists()
report("adapter", trained, "trained" if trained else "run train.py")
loaded = (OUT / "adapter.gguf").exists() and has_adapter()
report("served", loaded, "loaded by llama.cpp" if loaded else "run convert.py, then restart the extract server")
if not all(results):
    sys.exit("\nFix these first, then run this again.")

matches = check(OUT / "adapter") < 1e-3
report("your LoRA formula", matches, "same as the library" if matches else "different from the library")

base = evaluate("base", limit=20, show=0)["all four"]
tuned = evaluate("tuned", show=0)["all four"]
print()
report("fine-tuning helped", tuned >= 0.85 and tuned > base + 0.3,
       f"all four fields right on {tuned:.0%} of test, {base:.0%} before (need 85%)")

for text, start in (("flange worn thin at L2, gaged 7/8 in", "DEFECTIVE"), ("flange worn thin at L2, gaged 15/16 in", "within")):
    found = verdict(extract(text, "tuned"))
    report("the limit is applied by code", found.startswith(start), found)

print("\nExercise complete." if all(results) else "\nNot there yet.")
sys.exit(not all(results))
