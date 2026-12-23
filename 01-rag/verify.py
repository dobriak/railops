"""Final check: uv run verify.py     (takes a minute or two)"""

import subprocess
import sys

from ask import NO_ANSWER, answer
from common import HERE, connect, yours
from evaluate import QUESTIONS, is_correct, retrieval

results = []


def report(name: str, ok: bool, detail: str) -> None:
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}", flush=True)


tests = subprocess.run([sys.executable, HERE / "test_exercises.py"], capture_output=True, text=True)
report("your functions", tests.returncode == 0, "all correct" if tests.returncode == 0 else "run test_exercises.py")

with connect() as db:
    table = db.execute("SELECT to_regclass('chunks') AS t").fetchone()["t"]
    n = db.execute("SELECT count(*) AS n FROM chunks WHERE collection = 'sections'").fetchone()["n"] if table else 0
    report("index", n > 500, f"{n} chunks")
    if not all(results):
        sys.exit("\nFix these first, then run this again.")

    scores = retrieval("sections", ("hybrid",), show_misses=False)["hybrid"]
    print()
    report("retrieval", scores["hit@5"] >= 0.85, f"right section in the top 5 for {scores['hit@5']:.0%} (need 85%)")

    known = QUESTIONS[0]
    text, sources = answer(db, known["question"])
    cited, invalid = yours("check_citations")(text, len(sources))
    report("answers with a citation", is_correct(text, known) and bool(cited) and not invalid, text)

    text, _ = answer(db, "How much does a replacement wheel set cost?")
    report("declines when the sources are silent", NO_ANSWER in text, text)

print("\nExercise complete." if all(results) else "\nNot there yet.")
sys.exit(not all(results))
