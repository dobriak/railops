"""Step 8: can the model apply a limit? Compare it with one line of code.

    uv run limits.py
"""

from common import decide

LIMIT = 7 / 8
QUESTION = {"type": "noul", "instructions": "A wheel flange worn to a thickness of 7/8 inch or less is defective. "
                                            "Is this wheel flange defective?"}
READINGS = {"1-1/4": 1.25, "1-1/8": 1.125, "1": 1.0, "15/16": 0.9375, "7/8": 0.875, "13/16": 0.8125, "3/4": 0.75, "5/8": 0.625}


def main() -> None:
    print(f"\n{'reading':<10}{'model says defective':>22}{'code says':>14}")
    for text, inches in READINGS.items():
        probability = decide(f"flange wear at L2, gaged {text} in", QUESTION)["noul"]
        print(f"{text + ' in':<10}{probability:>22.0%}{'defective' if inches <= LIMIT else 'ok':>14}")


if __name__ == "__main__":
    main()
