"""Our versions of the functions in exercises.py."""


def calibration_error(confidences, correct, bins=5):
    groups = [[] for _ in range(bins)]
    for confidence, right in zip(confidences, correct):
        groups[min(int(confidence * bins), bins - 1)].append((confidence, right))
    total = 0.0
    for group in filter(None, groups):
        # The sums differ by (average gap x group size), which is the weighting we want.
        total += abs(sum(c for c, _ in group) - sum(r for _, r in group))
    return total / len(confidences) if confidences else 0.0


def soften(probabilities, temperature):
    powered = {option: p ** (1 / temperature) for option, p in probabilities.items()}
    total = sum(powered.values())
    return {option: p / total for option, p in powered.items()}


def choose_threshold(confidences, correct, target):
    for threshold in sorted(set(confidences)):
        chosen = [right for confidence, right in zip(confidences, correct) if confidence >= threshold]
        if sum(chosen) / len(chosen) >= target:
            return threshold
    return None
