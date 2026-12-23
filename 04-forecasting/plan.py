"""Step 6: turn a forecast into a decision. How many repair slots should each shop staff?

    uv run plan.py                        # an unmet repair costs 4 times an idle slot
    uv run plan.py --short 1 --idle 1
"""

import argparse

import numpy as np

from backtest import run
from models import QUANTILES


def cost(actual: np.ndarray, slots: np.ndarray, short: float, idle: float) -> float:
    """Average weekly cost of staffing `slots` when `actual` repairs arrive."""
    return float((np.maximum(actual - slots, 0) * short + np.maximum(slots - actual, 0) * idle).mean())


def costs(results: dict, short: float, idle: float) -> dict[str, dict[float, float]]:
    """{model: {quantile: average weekly cost of always planning at that quantile}}"""
    return {label: {q: float(np.mean([cost(a, np.ceil(f[:, :, i]), short, idle) for a, f in series.values()]))
                    for i, q in enumerate(QUANTILES)} for label, series in results.items()}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--short", type=float, default=4, help="cost of one repair with nobody to do it")
    p.add_argument("--idle", type=float, default=1, help="cost of one staffed slot with no work")
    a = p.parse_args()
    if a.short <= 0 or a.idle <= 0:
        p.error("both costs must be above zero")
    table = costs(run("shops"), a.short, a.idle)
    print(f"\nAverage weekly cost per shop, by the quantile you staff for (short {a.short:g}, idle {a.idle:g})\n")
    print(f"{'':<18}" + "".join(f"{q:>7}" for q in QUANTILES))
    for label, row in table.items():
        best = min(row, key=row.get)
        print(f"{label:<18}" + "".join(f"{c:>6.1f}{'*' if q == best else ' '}" for q, c in row.items()))
    print(f"\n* cheapest for that model. Theory says to staff for the {a.short / (a.short + a.idle):.2f} quantile: "
          "short / (short + idle).")


if __name__ == "__main__":
    main()
