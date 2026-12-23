"""Steps 2 and 6: triage one report.

    uv run triage.py "flange worn thin at L2, gaged 7/8 in"
"""

import argparse
import json
import time

from common import decide, yours
from data import clean
from evaluate import SETTINGS
from questions import QUESTIONS, prepare


def triage(report: str, settings: dict) -> tuple[str | None, dict[str, float]]:
    """Return the component, or None if a person should decide, and the probabilities."""
    report = prepare(clean(report)) if settings["question"] == "mine" else clean(report)
    probabilities = decide(report, QUESTIONS[settings["question"]])["probabilities"]
    if settings["temperature"] != 1:
        probabilities = yours("soften")(probabilities, settings["temperature"])
    top = max(probabilities, key=probabilities.get)
    return (top if probabilities[top] >= settings["threshold"] else None), probabilities


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("report")
    a = p.parse_args()
    tuned = SETTINGS.exists()
    settings = json.loads(SETTINGS.read_text()) if tuned else {"question": "described", "temperature": 1, "threshold": 0}
    started = time.time()
    component, probabilities = triage(a.report, settings)
    print()
    for option, p_ in sorted(probabilities.items(), key=lambda kv: -kv[1]):
        print(f"  {option:<20}{p_:>6.1%}  {'#' * round(p_ * 40)}")
    print(f"\n{(time.time() - started) * 1000:.0f} ms")
    if not tuned:
        print("No threshold yet, so this is only the top answer. You will choose one in step 6.")
    elif component:
        print(f"Send to: {component} (threshold {settings['threshold']:.0%})")
    else:
        print(f"Ask a person: nothing reaches {settings['threshold']:.0%}")


if __name__ == "__main__":
    main()
