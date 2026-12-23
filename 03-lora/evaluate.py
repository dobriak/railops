"""Steps 3 and 6: score a model field by field.

    uv run evaluate.py --model base
    uv run evaluate.py --model chat --limit 50
    uv run evaluate.py --model tuned
"""

import argparse
import json
import time
from pathlib import Path

from extract import extract
from task import FIELDS, yours

OUT = Path(__file__).resolve().parent / "out"


def load(name: str) -> list[dict]:
    path = OUT / f"{name}.jsonl"
    if not path.exists():
        raise SystemExit("No data yet. Run: uv run data.py")
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def same(field: str, got: str | None, want: str | None) -> bool:
    if got is None or want is None:
        return got is want
    if field == "value":  # 1-1/2 and 1.5 are the same answer
        return yours("parse_inches")(got) == yours("parse_inches")(want)
    return got.lower() == want.lower()


def evaluate(model: str, name: str = "test", limit: int | None = None, show: int = 6) -> dict[str, float]:
    rows = load(name)[:limit]
    right, wrong, whole, started = dict.fromkeys(FIELDS, 0), [], 0, time.time()
    for i, row in enumerate(rows, 1):
        got = extract(row["report"], model)
        good = {f: same(f, got.get(f), row["answer"][f]) for f in FIELDS}
        for f in FIELDS:
            right[f] += good[f]
        whole += all(good.values())
        if not all(good.values()):
            wrong.append((row, got, [f for f in FIELDS if not good[f]]))
        print(f"\r  {i}/{len(rows)}", end="", flush=True)
    scores = {f: n / len(rows) for f, n in right.items()} | {"all four": whole / len(rows)}
    print(f"\r\n'{model}' on {len(rows)} reports from {name}, {(time.time() - started) / len(rows):.1f}s each\n")
    for f, score in scores.items():
        print(f"  {f:<12}{score:>5.0%}")
    if show and wrong:
        print("\nMistakes:")
        for row, got, fields in wrong[:show]:
            print(f"  {row['report'][:100]}")
            for f in fields:
                print(f"    {f}: got {got.get(f)}, should be {row['answer'][f]}")
    return scores


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", choices=("tuned", "base", "chat"), default="tuned")
    p.add_argument("--set", choices=("dev", "test"), default="test")
    p.add_argument("--limit", type=int, help="score only the first N reports")
    a = p.parse_args()
    evaluate(a.model, a.set, a.limit)


if __name__ == "__main__":
    main()
