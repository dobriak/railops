"""Our versions of the functions in exercises.py."""


def cut_points(length, horizon, count, step, minimum):
    last = length - horizon
    return [c for c in range(last - step * (count - 1), last + 1, step) if c >= minimum]


def same_week_last_year(history, horizon):
    start = len(history) - 52
    return list(history[start:start + horizon])


def quantile_loss(actual, forecast, quantile):
    gap = actual - forecast
    return quantile * gap if gap > 0 else (1 - quantile) * -gap
