"""Step 1: set aside reports that none of the earlier exercises used.

    uv run data.py
"""

import csv
import json
import random
import sys

from parts import HERE, OUT, lora, system1

SIZE = 100
PERIODS = {"dev": ("2024-07-01", "2025-01-01"), "test": ("2025-01-01", "9999")}


def used_before() -> set[str]:
    """Reports in the data sets of 02 and 03. Those models were trained or tuned on some of them."""
    paths = [system1.folder / "out" / f"{n}.jsonl" for n in ("dev", "test")]  # its train set never reached the model
    paths += [lora.folder / "out" / f"{n}.jsonl" for n in ("train", "dev", "test")]
    missing = [p for p in paths if not p.exists()]
    if missing:
        sys.exit(f"\n{missing[0]} is missing. Finish that exercise first, or run its data.py.")
    return {json.loads(line)["report"].lower() for p in paths for line in p.open(encoding="utf-8")}


def main() -> None:
    seen = used_before()
    records = HERE.parent / "data" / "repair-records" / "out"
    with (records / "work_orders.csv").open(encoding="utf-8", newline="") as f:
        orders = list(csv.DictReader(f))
    with (records / "instructor" / "answer_key.csv").open(encoding="utf-8", newline="") as f:
        keys = {k["work_order_id"]: k for k in csv.DictReader(f)}

    OUT.mkdir(exist_ok=True)
    rng = random.Random(5)
    for name, (start, end) in PERIODS.items():
        period = [o for o in orders if start <= o["opened_date"] < end]
        rows = []
        for order in rng.sample(period, len(period)):
            key = keys[order["work_order_id"]]
            row = lora.call("data", "example", order, key)  # the right answers, in the format of exercise 03
            if row["report"].lower() in seen:
                continue
            seen.add(row["report"].lower())
            rows.append(row | {"rule": key["cfr_reference"], "defective": key["true_out_of_service"] == "1"})
            if len(rows) == SIZE:
                break
        with (OUT / f"{name}.jsonl").open("w", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
        vague = sum(r["answer"]["component"] == "unclear" for r in rows)
        print(f"{name:<5}{len(rows)} reports, {vague} of them too vague for anyone, "
              f"{sum(r['answer']['measurement'] is not None for r in rows)} with a measurement")


if __name__ == "__main__":
    main()
