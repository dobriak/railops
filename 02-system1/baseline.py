"""Step 7: how many labelled reports does a simple trained model need to win?

    uv run baseline.py
"""

import random

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from common import load, yours
from evaluate import judge, predict, split_work

SIZES = (25, 50, 100, 200, 500, 2000, None)  # None = everything
REPEATS = 5  # small samples depend on luck, so average a few


def train(rows: list[dict]):
    """Count words and word pairs, weigh rare ones up (TF-IDF), and fit one weight per word and component."""
    model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True), LogisticRegression(alpha=0.1, max_iter=1000))
    # Shop codes are all we have for training, mistakes included.
    return model.fit([r["report"] for r in rows], [r["shop_code"] for r in rows])


def probabilities(model, rows: list[dict]) -> list[dict]:
    return [dict(zip(model.classes_, p)) for p in model.predict_proba([r["report"] for r in rows])]


def main() -> None:
    rows, dev, test = load("train"), load("dev"), load("test")
    rng = random.Random(0)
    print(f"\n{'training reports':<20}{'right on test':>14}")
    for size in SIZES:
        scores = []
        for _ in range(REPEATS if size else 1):
            model = train(rng.sample(rows, size) if size else rows)
            scores.append(sum(judge(test, probabilities(model, test))[1]) / len(test))
        print(f"{size or len(rows):<20,}{sum(scores) / len(scores):>14.0%}")

    _, zero_shot = predict("test", "described")
    print(f"{'decision model, 0':<20}{sum(judge(test, zero_shot)[1]) / len(test):>14.0%}")

    print("\nTriage with the model trained on everything, target 95%:")
    confidence, right = judge(dev, probabilities(model, dev))
    threshold = yours("choose_threshold")(confidence, right, 0.95)
    if threshold is None:
        print("  no threshold reaches the target")
        return
    split_work("dev", confidence, right, threshold)
    split_work("test", *judge(test, probabilities(model, test)), threshold)


if __name__ == "__main__":
    main()
