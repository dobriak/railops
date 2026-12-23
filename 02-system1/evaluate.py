"""Steps 3 to 6: measure the decision model.

    uv run evaluate.py accuracy --question bare
    uv run evaluate.py accuracy --question described
    uv run evaluate.py calibration
    uv run evaluate.py triage --target 0.95
"""

import argparse
import json
import math
from collections import Counter

from common import OUT, decide_all, load, yours
from questions import QUESTIONS, prepare

SETTINGS = OUT / "triage.json"


def predict(name: str, question: str) -> tuple[list[dict], list[dict]]:
    """Return the rows of a data set, and the model's probabilities for each."""
    rows = load(name)
    reports = [prepare(r["report"]) if question == "mine" else r["report"] for r in rows]
    answers = decide_all(reports, QUESTIONS[question])
    return rows, [a["probabilities"] for a in answers]


def judge(rows: list[dict], probabilities: list[dict]) -> tuple[list[float], list[bool]]:
    """Return the confidence of each top answer, and whether it was right."""
    top = [max(p, key=p.get) for p in probabilities]
    return [p[t] for p, t in zip(probabilities, top)], [t == r["label"] for t, r in zip(top, rows)]


def fit_temperature(rows: list[dict], probabilities: list[dict]) -> float:
    """Find the temperature under which the right answers were least surprising.

    The score is log loss: the average of -log(probability given to the right answer).
    Being confidently wrong costs far more than being unsure.
    """
    def log_loss(t: float) -> float:
        soft = [yours("soften")(p, t) for p in probabilities]
        return sum(-math.log(max(p[r["label"]], 1e-9)) for p, r in zip(soft, rows)) / len(rows)
    return min((t / 20 for t in range(6, 81)), key=log_loss)


def accuracy(question: str) -> None:
    rows, probabilities = predict("dev", question)
    confidence, right = judge(rows, probabilities)
    print(f"\n'{question}' on dev: {sum(right) / len(right):.0%} right, average confidence {sum(confidence) / len(right):.0%}\n")
    print(f"{'component':<20}{'right':>10}")
    for component, n in Counter(r["label"] for r in rows).most_common():
        print(f"{component:<20}{sum(k for k, r in zip(right, rows) if r['label'] == component):>5} of {n}")
    print("\nMost confident mistakes:")
    wrong = [(c, r, max(p, key=p.get)) for c, k, r, p in zip(confidence, right, rows, probabilities) if not k]
    for c, r, answer in sorted(wrong, key=lambda w: -w[0])[:8]:
        print(f"  {c:.0%} {answer}, should be {r['label']}: {r['report'][:90]}")


def show_calibration(confidence: list[float], right: list[bool]) -> None:
    print(f"{'confidence':<14}{'reports':>8}{'says':>8}{'is right':>10}")
    for b in range(5):
        group = [(c, k) for c, k in zip(confidence, right) if min(int(c * 5), 4) == b]
        if group:
            print(f"{b * 20:>3}% to {b * 20 + 20:>3}%{len(group):>10}{sum(c for c, _ in group) / len(group):>8.0%}"
                  f"{sum(k for _, k in group) / len(group):>10.0%}")
    print(f"calibration error {yours('calibration_error')(confidence, right):.3f}")


def calibration(question: str) -> None:
    rows, probabilities = predict("dev", question)
    print("\nAs the model says it (dev):")
    show_calibration(*judge(rows, probabilities))
    t = fit_temperature(rows, probabilities)
    print(f"\nBest temperature on dev: {t:.2f}")
    rows, probabilities = predict("test", question)
    before = yours("calibration_error")(*judge(rows, probabilities))
    print(f"\nOn test, reports it was not fitted on (error before: {before:.3f}):")
    show_calibration(*judge(rows, [yours("soften")(p, t) for p in probabilities]))


def interval(right: int, total: int) -> tuple[float, float]:
    """95% range for a true rate, given what we counted (Wilson score interval)."""
    if not total:
        return 0.0, 1.0
    p, z = right / total, 1.96
    middle = (p + z * z / (2 * total)) / (1 + z * z / total)
    half = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return middle - half, middle + half


def split_work(name: str, confidence: list[float], right: list[bool], threshold: float) -> tuple[float, float]:
    """Print and return the share handled automatically, and how often that share is right."""
    auto = [k for c, k in zip(confidence, right) if c >= threshold]
    low, high = interval(sum(auto), len(auto))
    share, accurate = len(auto) / len(right), sum(auto) / len(auto) if auto else 0.0
    print(f"  {name:<6}{share:>5.0%} automatic, {accurate:.1%} of those right "
          f"(95% range {low:.0%} to {high:.0%}), {len(auto) - sum(auto)} mistakes in {len(auto)}")
    return share, accurate


def triage(question: str, target: float) -> tuple[float, float] | None:
    rows, probabilities = predict("dev", question)
    t = fit_temperature(rows, probabilities)
    confidence, right = judge(rows, [yours("soften")(p, t) for p in probabilities])
    threshold = yours("choose_threshold")(confidence, right, target)
    if threshold is None:
        print(f"\nNo threshold on dev reaches {target:.0%}. Send everything to a person, or improve the question.")
        return None
    print(f"\nTarget {target:.0%}, temperature {t:.2f}, threshold {threshold:.2f}")
    split_work("dev", confidence, right, threshold)
    rows, probabilities = predict("test", question)
    confidence, right = judge(rows, [yours("soften")(p, t) for p in probabilities])
    result = split_work("test", confidence, right, threshold)
    SETTINGS.write_text(json.dumps({"question": question, "temperature": t, "threshold": threshold, "target": target}))
    return result


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=("accuracy", "calibration", "triage"))
    p.add_argument("--question", choices=tuple(QUESTIONS), default="described")
    p.add_argument("--target", type=float, default=0.95, help="triage: how often automatic decisions must be right")
    a = p.parse_args()
    if a.what == "accuracy":
        accuracy(a.question)
    elif a.what == "calibration":
        calibration(a.question)
    else:
        triage(a.question, a.target)


if __name__ == "__main__":
    main()
