"""Steps 3 and 5: find the chunks most likely to answer a question.

    uv run search.py "how thin can a wheel flange get" --mode vector
"""

import argparse

from common import connect, embed_query, yours

POOL = 20  # candidates each method hands to fuse()

VECTOR = """
SELECT id FROM chunks
WHERE collection = %(collection)s AND (current OR %(superseded)s)
ORDER BY embedding <=> %(vector)s::vector, id
LIMIT %(limit)s"""

# BM25, the standard keyword score. A match counts for more when the word is rare
# ("yoke" beats "car") and when the chunk is short; repeating a word helps less
# each time. Postgres's own ts_rank ignores rarity, and does badly here.
KEYWORD = """
WITH docs AS (
    SELECT id, keywords, length(keywords) AS size FROM chunks
    WHERE collection = %(collection)s AND (current OR %(superseded)s)
), totals AS (
    SELECT count(*) AS n, avg(size) AS avg_size FROM docs
), hits AS (
    SELECT id, size, w.lexeme, cardinality(w.positions) AS times
    FROM docs, unnest(keywords) AS w
    WHERE w.lexeme = ANY(tsvector_to_array(to_tsvector('english', %(question)s)))
), rarity AS (
    SELECT lexeme, ln(1 + (max(n) - count(*) + 0.5) / (count(*) + 0.5)) AS idf
    FROM hits, totals GROUP BY lexeme
)
SELECT id FROM hits JOIN rarity USING (lexeme), totals
GROUP BY id
ORDER BY sum(idf * times * 2.2 / (times + 1.2 * (0.25 + 0.75 * size / avg_size))) DESC, id
LIMIT %(limit)s"""


def search(db, question: str, mode: str = "hybrid", limit: int = 5, collection: str = "sections",
           superseded: bool = False, vector: list[float] | None = None) -> list[dict]:
    def ids(sql, n):
        return [row["id"] for row in db.execute(sql, params | {"limit": n})]

    params = {"question": question, "collection": collection, "superseded": superseded}
    if mode != "keyword":
        params["vector"] = str(vector or embed_query(question))
    if mode == "vector":
        best = ids(VECTOR, limit)
    elif mode == "keyword":
        best = ids(KEYWORD, limit)
    else:
        best = yours("fuse")([ids(VECTOR, POOL), ids(KEYWORD, POOL)])[:limit]
    rows = db.execute("SELECT id, source, edition, current, section, heading, citation, text "
                      "FROM chunks WHERE id = ANY(%s)", [best])
    by_id = {row["id"]: row for row in rows}
    return [by_id[i] for i in best]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("question")
    p.add_argument("--mode", choices=("vector", "keyword", "hybrid"), default="hybrid")
    p.add_argument("--collection", choices=("sections", "fixed"), default="sections")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--include-superseded", action="store_true", help="also search the 2013 manual")
    a = p.parse_args()
    with connect() as db:
        results = search(db, a.question, a.mode, a.limit, a.collection, a.include_superseded)
    for i, r in enumerate(results, 1):
        print(f"{i}. {r['citation']}  {r['heading']}\n     {r['text'][:180].replace(chr(10), ' ')}...")
    if not results:
        print("Nothing found.")


if __name__ == "__main__":
    main()
