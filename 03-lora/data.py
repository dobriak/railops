"""Step 1: build examples of messy reports and the structured data we want from them.

    uv run data.py
"""

import csv
import json
import random
import re
import sys
from datetime import date
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORDS = HERE.parent / "data" / "repair-records" / "out"
OUT = HERE / "out"
TRAIN_END, DEV_END = "2024-07-01", "2025-01-01"  # split by time, as in exercise 02
SIZES = {"train": 600, "dev": 100, "test": 150}
NUMBER = re.compile(r"\d+-\d+/\d+|\d+/\d+|\d+\.\d+|\d+")


def as_written(report: str, value: float) -> str:
    """Find the measured number in the report, spelled the way the inspector spelled it."""
    return next(n for n in NUMBER.findall(report) if sum(map(Fraction, n.split("-"))) == value)


def example(order: dict, key: dict) -> dict:
    report = re.sub(r"^\[[A-Z]+\]\s*", "", order["report_text"])  # drop codes that give the answer away
    measured = key["text_measurement_name"] or None
    return {"id": order["work_order_id"], "date": order["opened_date"], "shop": order["shop_id"], "report": report,
            "answer": {"component": "unclear" if key["is_vague"] == "1" else key["true_component"],
                       "location": key["text_location"] or None,
                       "measurement": measured,
                       "value": as_written(report, float(key["text_measurement_value"])) if measured else None}}


def main() -> None:
    source, answers = RECORDS / "work_orders.csv", RECORDS / "instructor" / "answer_key.csv"
    if not source.exists() or not answers.exists():
        sys.exit("No repair records yet. Run: python3 ../data/repair-records/generate.py")
    with source.open(encoding="utf-8", newline="") as f:
        raw = sorted(csv.DictReader(f), key=lambda o: (o["opened_date"], o["work_order_id"]))
    with answers.open(encoding="utf-8", newline="") as f:
        keys = {k["work_order_id"]: k for k in csv.DictReader(f)}

    orders, last = [], {}
    for order in raw:  # skip repeats: the same car at the same shop within a week
        who, day = (order["shop_id"], order["car_id"]), date.fromisoformat(order["opened_date"])
        if who not in last or (day - last[who]).days > 7:
            orders.append(order)
            last[who] = day

    rng = random.Random(0)
    parts = {"train": [o for o in orders if o["opened_date"] < TRAIN_END],
             "dev": [o for o in orders if TRAIN_END <= o["opened_date"] < DEV_END],
             "test": [o for o in orders if o["opened_date"] >= DEV_END]}
    OUT.mkdir(exist_ok=True)
    seen = set()
    for name, candidates in parts.items():
        rows, skipped = [], 0
        for order in rng.sample(candidates, len(candidates)):
            row = example(order, keys[order["work_order_id"]])
            if name != "train" and row["report"].lower() in seen:
                skipped += 1  # the model could have memorised this one, so it proves nothing
                continue
            rows.append(row)
            if len(rows) == SIZES[name]:
                break
        with (OUT / f"{name}.jsonl").open("w", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
        seen |= {r["report"].lower() for r in rows}
        note = f"({skipped} skipped: already seen word for word)" if skipped else ""
        print(f"{name:<6}{len(rows):>5}  {min(r['date'] for r in rows)} to {max(r['date'] for r in rows)}  {note}")
    for r in rows[:3]:
        print(f"\n{r['report']}\n  {json.dumps(r['answer'])}")


if __name__ == "__main__":
    main()
