"""Step 6: answer a question from the retrieved chunks, with citations.

    uv run ask.py "How thin can a wheel flange get before the car is defective?"
"""

import argparse

from common import chat, connect, yours
from search import search

NO_ANSWER = "NOT IN SOURCES"

SYSTEM = f"""You help freight car repair shops find rules. Answer only from the numbered sources.
- Give the answer first, in one to three sentences, with exact limits and units.
- After each fact, cite the source number in square brackets, like [2].
- Prefer a regulation over a manual when both answer the question.
- If the sources do not answer the question, reply with exactly: {NO_ANSWER}"""


def answer(db, question: str, mode: str = "hybrid", limit: int = 4, superseded: bool = False):
    sources = search(db, question, mode, limit, superseded=superseded)
    listing = "\n\n".join(f"[{i}] {s['citation']} {s['heading']}\n{s['text']}" for i, s in enumerate(sources, 1))
    return chat(SYSTEM, f"Sources:\n\n{listing}\n\nQuestion: {question}"), sources


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("question")
    p.add_argument("--mode", choices=("vector", "keyword", "hybrid"), default="hybrid")
    p.add_argument("--include-superseded", action="store_true", help="also search the 2013 manual")
    a = p.parse_args()
    with connect() as db:
        text, sources = answer(db, a.question, a.mode, superseded=a.include_superseded)
    print(f"\n{text}\n")
    if text == NO_ANSWER:
        return
    cited, invalid = yours("check_citations")(text, len(sources))
    for i, s in enumerate(sources, 1):
        print(f" {'*' if i in cited else ' '} [{i}] {s['citation']}")
    if invalid:
        print(f"WARNING: cites sources that were never provided: {sorted(invalid)}")
    if not cited:
        print("WARNING: no source cited. Do not rely on this answer.")


if __name__ == "__main__":
    main()
