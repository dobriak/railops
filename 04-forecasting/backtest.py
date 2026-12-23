"""Steps 2 to 5: replay the past, and see which forecast would have been right.

    uv run backtest.py                          # our six shops
    uv run backtest.py --data dwell             # real railroads: cars, dwell or chemicals
    uv run backtest.py --history 26             # pretend we only have half a year of data
    uv run backtest.py --leak                   # make a classic mistake on purpose
"""

import argparse

import numpy as np
import pandas as pd

from data import DATASETS, has_holiday, load
from models import MIDDLE, QUANTILES, SIMPLE, chronos, spread, yours

HORIZON, CUTS, STEP, MINIMUM = 12, 24, 4, 104


def run(name: str, history: int | None = None, leak: bool = False) -> dict[str, dict[str, tuple]]:
    """Return {model: {series: (actual, forecast)}}. Shapes: (cuts, horizon) and (cuts, horizon, quantiles)."""
    minimum = MINIMUM if history is None else history
    pasts, answers, flags, owner = [], [], [], []
    for key, series in load(name).items():
        values = series.to_numpy()
        seen = values
        if leak:  # "clean up the noise first": each point is averaged with two weeks before and two weeks AFTER it
            seen = pd.Series(values).rolling(5, center=True, min_periods=1).mean().to_numpy()
        holiday = np.array([has_holiday(w, ends=name != "shops") for w in series.index])
        for c in yours("cut_points")(len(values), HORIZON, CUTS, STEP, minimum):
            start = 0 if history is None else c - history
            pasts.append(seen[start:c])
            answers.append(values[c:c + HORIZON])
            flags.append(holiday[start:c + HORIZON])
            owner.append(key)

    forecasts = {}
    for label, method in SIMPLE.items():
        if label == "last year" and history is not None and history < 52:
            continue  # there is no last year
        forecasts[label] = [spread(p, HORIZON, method) for p in pasts]
    forecasts["chronos"] = chronos(pasts, HORIZON)
    forecasts["chronos+holidays"] = chronos(pasts, HORIZON, flags)

    keys = list(dict.fromkeys(owner))
    return {label: {k: (np.array([a for a, o in zip(answers, owner) if o == k]),
                        np.array([f for f, o in zip(parts, owner) if o == k])) for k in keys}
            for label, parts in forecasts.items()}


def error(actual: np.ndarray, forecast: np.ndarray) -> np.ndarray:
    """Mean absolute error of the middle forecast, for each number of weeks ahead."""
    return np.abs(forecast[:, :, MIDDLE] - actual).mean(axis=0)


def coverage(actual: np.ndarray, forecast: np.ndarray) -> float:
    """How often the real value fell between the 0.1 and 0.9 quantiles. It should be 80%."""
    return float(((actual >= forecast[:, :, 0]) & (actual <= forecast[:, :, -1])).mean())


def sharpness_and_truth(actual: np.ndarray, forecast: np.ndarray) -> float:
    """Average quantile loss: one score for the whole spread. Lower is better."""
    loss = yours("quantile_loss")
    return float(np.mean([loss(float(a), float(f), q) for i, q in enumerate(QUANTILES)
                          for a, f in zip(actual.ravel(), forecast[:, :, i].ravel())]))


def compare(results: dict, reference: str = "average 13") -> dict[str, float]:
    """Error of each model relative to the reference, averaged over series. Below 1 is better."""
    base = {k: error(*pair).mean() for k, pair in results[reference].items()}
    return {label: float(np.mean([error(*pair).mean() / base[k] for k, pair in series.items()]))
            for label, series in results.items()}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data", choices=tuple(DATASETS), default="shops")
    p.add_argument("--history", type=int, help="weeks of history each model may see (at least 13)")
    p.add_argument("--leak", action="store_true", help="smooth the series before splitting it (wrong!)")
    p.add_argument("--spread", action="store_true", help="also score the quantiles, not only the middle (step 5)")
    a = p.parse_args()
    if a.history is not None and a.history < 13:
        p.error("--history must be at least 13")
    results = run(a.data, a.history, a.leak)

    relative = compare(results)
    first = next(iter(results.values()))
    cuts = sum(len(actual) for actual, _ in first.values())
    print(f"\n{DATASETS[a.data]}: {len(first)} series, {cuts} forecasts of {HORIZON} weeks each\n")
    print(f"{'':<18}{'average miss':>13}{'1 week':>9}{'4 weeks':>9}{'12 weeks':>9}{'vs average 13':>15}{'best on':>9}")
    winners = [min(results, key=lambda m: error(*results[m][k]).mean()) for k in first]
    for label, series in results.items():
        by_week = np.mean([error(*pair) for pair in series.values()], axis=0)
        print(f"{label:<18}{by_week.mean():>13,.2f}{by_week[0]:>9,.2f}{by_week[3]:>9,.2f}{by_week[11]:>9,.2f}"
              f"{relative[label] - 1:>+15.0%}{winners.count(label):>5} of {len(first)}")
    if a.spread:
        print(f"\n{'':<18}{'in 80% range':>13}{'quantile loss':>15}")
        for label, series in results.items():
            inside = np.mean([coverage(*pair) for pair in series.values()])
            loss = np.mean([sharpness_and_truth(*pair) for pair in series.values()])
            print(f"{label:<18}{inside:>13.0%}{loss:>15,.2f}")


if __name__ == "__main__":
    main()
