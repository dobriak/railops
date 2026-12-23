"""The forecasters. Each takes the past and returns quantiles for the weeks ahead.

A quantile answers "how high must I plan to be safe this often?". The 0.5 quantile is the middle
forecast. The real value should fall below the 0.9 quantile nine times out of ten.
"""

import os
import sys

import numpy as np

QUANTILES = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)
MIDDLE = QUANTILES.index(0.5)
CHRONOS, REVISION = "autogluon/chronos-2-small", "ddec01313e50b6bc58ebaa92ede81bc24a3d9f9a"


def yours(name: str):
    """Fetch a function from exercises.py, or from solutions.py if TS_SOLUTIONS=1."""
    if os.environ.get("TS_SOLUTIONS") == "1":
        import solutions as module
    else:
        import exercises as module
    function = getattr(module, name)

    def call(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except NotImplementedError:
            sys.exit(f"\nThis needs {name}() in exercises.py. Write it, or use ours: put TS_SOLUTIONS=1 before the command.")
    return call


# --- Simple forecasts: one number per week ahead -----------------------------


def last_value(past: np.ndarray, horizon: int) -> np.ndarray:
    return np.full(horizon, past[-1])


def average_4(past: np.ndarray, horizon: int) -> np.ndarray:
    return np.full(horizon, past[-4:].mean())


def average_13(past: np.ndarray, horizon: int) -> np.ndarray:
    return np.full(horizon, past[-13:].mean())


def last_year(past: np.ndarray, horizon: int) -> np.ndarray:
    return np.array(yours("same_week_last_year")(past.tolist(), horizon), dtype=float)


SIMPLE = {"last value": last_value, "average 4": average_4, "average 13": average_13, "last year": last_year}


def spread(past: np.ndarray, horizon: int, method) -> np.ndarray:
    """Give a simple forecast its quantiles: replay it on its own past and see how far off it was.

    Returns an array of shape (horizon, quantiles). Uses nothing after the cut point.
    """
    start = max(13, len(past) - horizon - 104)
    if method is last_year:
        start = max(52, start)
    misses = [past[c:c + horizon] - method(past[:c], horizon) for c in range(start, len(past) - horizon + 1)]
    middle = method(past, horizon)[:, None]
    if len(misses) < 10:
        return np.repeat(middle, len(QUANTILES), axis=1)  # too little history to say anything about the spread
    return middle + np.quantile(np.array(misses), QUANTILES, axis=0).T


# --- Chronos-2: a model pretrained on many other time series ------------------

_pipeline = None


def chronos(pasts: list[np.ndarray], horizon: int, holidays: list[np.ndarray] | None = None) -> list[np.ndarray]:
    """Forecast many series at once. `holidays` holds one flag per week, past and future, for each series."""
    global _pipeline
    if _pipeline is None:
        import logging
        import warnings
        warnings.filterwarnings("ignore")
        logging.disable(logging.WARNING)
        os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
        from chronos import BaseChronosPipeline
        from transformers.utils.logging import disable_progress_bar
        disable_progress_bar()
        _pipeline = BaseChronosPipeline.from_pretrained(CHRONOS, revision=REVISION, device_map="cpu")
    if holidays is None:
        inputs = [{"target": p} for p in pasts]
    else:
        # We know next year's holidays today, so the model may see them. We don't know next year's weather.
        inputs = [{"target": p, "past_covariates": {"holiday": h[:len(p)]},
                   "future_covariates": {"holiday": h[len(p):len(p) + horizon]}} for p, h in zip(pasts, holidays)]
    result, _ = _pipeline.predict_quantiles(inputs, prediction_length=horizon, quantile_levels=list(QUANTILES))
    return [r[0].numpy() for r in result]
