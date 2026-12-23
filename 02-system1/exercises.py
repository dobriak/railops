"""Your part: three short functions. Check each one with: uv run test_exercises.py

Stuck? solutions.py has ours. Try for ten minutes before you look.
"""


def calibration_error(confidences: list[float], correct: list[bool], bins: int = 5) -> float:
    """How far is stated confidence from real accuracy? (step 4)

    Sort predictions into `bins` equal-width groups by confidence (with 5 bins:
    0-0.2, 0.2-0.4, ...; a confidence of exactly 1.0 goes in the last one). For each
    group that is not empty, take the gap between its average confidence and its
    accuracy. Return the average gap, weighted by group size. This is known as
    expected calibration error (ECE). 0.0 is perfect.

        calibration_error([0.9, 0.9], [True, False])  ->  0.4
    """
    raise NotImplementedError


def soften(probabilities: dict[str, float], temperature: float) -> dict[str, float]:
    """Make a set of probabilities less (or more) extreme (step 5).

    Raise each probability to the power 1 / temperature, then divide by the total so
    they add up to 1 again. Above 1 this spreads the probability out, below 1
    it sharpens it. The order never changes, so neither does the top answer.

        soften({"a": 0.8, "b": 0.2}, 2)  ->  {"a": 0.667, "b": 0.333}
    """
    raise NotImplementedError


def choose_threshold(confidences: list[float], correct: list[bool], target: float) -> float | None:
    """Find the lowest confidence that is safe to act on (step 6).

    Everything at or above the threshold is handled automatically, the rest goes to a
    person. Return the lowest value in `confidences` for which the automatic group is
    right at least `target` of the time, or None if no value manages it.

        choose_threshold([0.9, 0.8, 0.6, 0.5], [True, True, False, True], 0.95)  ->  0.8
    """
    raise NotImplementedError
