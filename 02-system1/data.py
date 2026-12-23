"""Step 1: turn raw work orders into a training set and two sets for measuring.

    uv run data.py
"""

import csv
import json
import random
import re
from collections import Counter
from datetime import date

from common import OUT, RECORDS, die

# Split by time, like real use: learn from the past, measure on what came later.
TRAIN_END, DEV_END = "2024-07-01", "2025-01-01"
SAMPLE = 200  # reports in each measuring set


def clean(text: str) -> str:
    """Drop a leading "[BRK]". Some clerks type the answer into the report: that is leakage."""
    return re.sub(r"^\[[A-Z]+\]\s*", "", text)


def without_repeats(orders: list[dict]) -> list[dict]:
    """Keep the first of several reports for one car, at one shop, within a week."""
    kept, last = [], {}
    for order in orders:
        key, day = (order["shop_id"], order["car_id"]), date.fromisoformat(order["opened_date"])
        if key not in last or (day - last[key]).days > 7:
            kept.append(order)
            last[key] = day
    return kept


def main() -> None:
    source, answers = RECORDS / "work_orders.csv", RECORDS / "instructor" / "answer_key.csv"
    if not source.exists() or not answers.exists():
        die("No repair records yet. Run: python3 ../data/repair-records/generate.py")
    with source.open(encoding="utf-8", newline="") as f:
        raw = sorted(csv.DictReader(f), key=lambda o: (o["opened_date"], o["work_order_id"]))
    with answers.open(encoding="utf-8", newline="") as f:
        reviewed = {r["work_order_id"]: r["true_component"] for r in csv.DictReader(f)}
    orders = without_repeats(raw)

    def row(order: dict, expert: bool) -> dict:
        # Only what is known when the report arrives. repair_text and labor_hours come later.
        r = {"id": order["work_order_id"], "date": order["opened_date"], "shop": order["shop_id"],
             "report": clean(order["report_text"]), "shop_code": order["component"]}
        if expert:
            r["label"] = reviewed[r["id"]]
        return r

    rng = random.Random(0)
    before = [o for o in orders if o["opened_date"] < TRAIN_END]
    middle = [o for o in orders if TRAIN_END <= o["opened_date"] < DEV_END]
    after = [o for o in orders if o["opened_date"] >= DEV_END]
    sets = {
        "train": [row(o, expert=False) for o in before],
        "dev": [row(o, expert=True) for o in rng.sample(middle, SAMPLE)],
        "test": [row(o, expert=True) for o in rng.sample(after, SAMPLE)],
    }

    OUT.mkdir(exist_ok=True)
    print(f"{len(raw):,} work orders, {len(raw) - len(orders):,} repeats removed\n")
    for name, rows in sets.items():
        with (OUT / f"{name}.jsonl").open("w", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
        print(f"{name:<6}{len(rows):>7,}  {min(r['date'] for r in rows)} to {max(r['date'] for r in rows)}")
    print("\nreports per component in dev:")
    for component, n in Counter(r["label"] for r in sets["dev"]).most_common():
        print(f"  {component:<18}{n:>4}")
    agree = sum(r["label"] == r["shop_code"] for r in sets["dev"] + sets["test"]) / (2 * SAMPLE)
    print(f"\nThe shop's own code matches the expert label on {agree:.0%} of dev and test.")


if __name__ == "__main__":
    main()
