"""Your part: three short functions. Check each one with: uv run test_exercises.py

Stuck? solutions.py has ours. Try for ten minutes before you look.
"""


def cut_points(length: int, horizon: int, count: int, step: int, minimum: int) -> list[int]:
    """Choose where to stand when we replay the past (step 2).

    A series has `length` weeks. At a cut point c, a model sees weeks 0 to c-1 and must
    forecast the `horizon` weeks from c on. Put the last cut as late as possible with
    all of its answers still inside the series. Go back `step` weeks at a time until there are
    `count` cuts, and drop any with fewer than `minimum` weeks to learn from. Earliest first.

        cut_points(length=100, horizon=12, count=3, step=4, minimum=52)  ->  [80, 84, 88]
        cut_points(length=70, horizon=12, count=3, step=4, minimum=52)   ->  [54, 58]
    """
    raise NotImplementedError


def same_week_last_year(history: list[float], horizon: int) -> list[float]:
    """Forecast each coming week as the value 52 weeks before it (step 3).

    `history` ends with the most recent week. You may assume that it holds at least
    52 weeks, and that horizon is at most 52.

        same_week_last_year([10, 11, 12, ..., 61], 2)  ->  [10, 11]      (52 values in the history)
    """
    raise NotImplementedError


def quantile_loss(actual: float, forecast: float, quantile: float) -> float:
    """Score a forecast that is meant to be too low only sometimes (step 5).

    A 90% forecast should be high enough 9 times out of 10. So being too low must
    hurt more than being too high:

        too low  (actual above forecast):  quantile * the gap
        too high (forecast above actual):  (1 - quantile) * the gap

        quantile_loss(actual=30, forecast=20, quantile=0.9)  ->  9.0
        quantile_loss(actual=20, forecast=30, quantile=0.9)  ->  1.0
    """
    raise NotImplementedError
