"""Steps 4 to 6: measure, instead of judging by a few good-looking examples.

    uv run evaluate.py retrieval                       # every search mode
    uv run evaluate.py retrieval --collection fixed
    uv run evaluate.py answers                         # 8 questions
    uv run evaluate.py answers --all                   # every question
"""

import argparse
import json
import re
import time

from ask import NO_ANSWER, answer
from common import HERE, connect, embed_query, yours
from search import search

QUESTIONS = [json.loads(line) for line in (HERE / "questions.jsonl").open(encoding="utf-8")]
MODES = ("vector", "keyword", "hybrid")


def retrieval(collection: str, modes=MODES, show_misses: bool = True) -> dict[str, dict[str, float]]:
    """Did the right section come back, and how near the top?"""
    questions = [q for q in QUESTIONS if q["sections"]]
    vectors = [embed_query(q["question"]) for q in questions]
    scores, misses = {}, {}
    with connect() as db:
        for mode in modes:
            ranks = []
            for q, vector in zip(questions, vectors):
                found = [r["section"] for r in search(db, q["question"], mode, 5, collection, vector=vector)]
                ranks.append(yours("reciprocal_rank")(found, q["sections"]))
                if not ranks[-1]:
                    misses.setdefault(mode, []).append(q["question"])
            scores[mode] = {"hit@1": sum(r == 1 for r in ranks) / len(ranks),
                            "hit@5": sum(r > 0 for r in ranks) / len(ranks),
                            "MRR": sum(ranks) / len(ranks)}
    print(f"\n{len(questions)} questions, collection '{collection}'\n\n{'mode':<10}{'hit@1':>8}{'hit@5':>8}{'MRR':>8}")
    for mode, s in scores.items():
        print(f"{mode:<10}{s['hit@1']:>8.0%}{s['hit@5']:>8.0%}{s['MRR']:>8.2f}")
    if show_misses:
        for mode, missed in misses.items():
            print(f"\nmissed by {mode}:")
            for question in missed:
                print(f"  - {question}")
    return scores


def normal(text: str) -> str:
    """Make 1½, 1-1/2 and 1 1/2 look the same."""
    for symbol, plain in {"½": " 1/2", "¼": " 1/4", "¾": " 3/4", "⅛": " 1/8", "⅜": " 3/8", "⅞": " 7/8"}.items():
        text = text.replace(symbol, plain)
    return re.sub(r"\s+", " ", text.replace(",", "").replace("-", " ")).strip().lower()


def is_correct(text: str, q: dict) -> bool:
    if not q["sections"]:
        return NO_ANSWER in text
    return NO_ANSWER not in text and any(
        re.search(rf"(?<![\w/.]){re.escape(normal(a))}(?![\w/]|\.\d)", normal(text)) for a in q["answer"])


def answers(questions: list[dict]) -> tuple[float, float]:
    correct, cited_ok, started = 0, 0, time.time()
    with connect() as db:
        for q in questions:
            text, sources = answer(db, q["question"])
            right = is_correct(text, q)
            correct += right
            if NO_ANSWER in text:
                citation = True  # nothing claimed, nothing to cite
            else:
                cited, invalid = yours("check_citations")(text, len(sources))
                citation = bool(cited) and not invalid
            cited_ok += citation
            print(f"{'ok   ' if right else 'WRONG'} {'' if citation else '(bad citation) '}{q['question']}\n"
                  f"      {text.replace(chr(10), ' ')[:300]}", flush=True)
    n = len(questions)
    print(f"\ncorrect {correct}/{n}   citations valid {cited_ok}/{n}   {(time.time() - started) / n:.0f}s per question")
    return correct / n, cited_ok / n


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=("retrieval", "answers"))
    p.add_argument("--collection", choices=("sections", "fixed"), default="sections")
    p.add_argument("--mode", choices=MODES, help="score one search mode only")
    p.add_argument("--all", action="store_true", help="answers: use every question")
    a = p.parse_args()
    if a.what == "retrieval":
        retrieval(a.collection, (a.mode,) if a.mode else MODES)
    else:
        answers(QUESTIONS if a.all else [q for q in QUESTIONS if q.get("quick")])


if __name__ == "__main__":
    main()
