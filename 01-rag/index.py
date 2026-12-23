"""Step 2: turn each chunk into a vector and store it in Postgres.

    uv run index.py                       # loads out/sections.jsonl
    uv run index.py --collection fixed    # loads out/fixed.jsonl next to it

Vectors are cached in out/, so only new or changed chunks are computed again.
"""

import argparse
import hashlib
import json
import time

from common import OUT, connect, die, document_text, embed

SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS chunks (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    collection text NOT NULL,
    source     text NOT NULL,      -- regulation or manual
    edition    text NOT NULL,
    current    boolean NOT NULL,   -- false for superseded documents
    section    text NOT NULL,      -- 215.103
    heading    text NOT NULL,
    citation   text NOT NULL,      -- what we show the reader
    text       text NOT NULL,
    embedding  vector(768) NOT NULL,
    keywords   tsvector GENERATED ALWAYS AS (to_tsvector('english', heading || ' ' || text)) STORED
);
"""
# No search indexes: scanning a few hundred chunks takes milliseconds and is exact.
# With 100,000 or more, add HNSW for the vectors and a BM25 extension for the words.


def vectors(chunks: list[dict], name: str) -> list[list[float]]:
    cache_path = OUT / f"{name}-vectors.jsonl"
    cache = {}
    if cache_path.exists():
        for line in cache_path.open():
            try:
                key, vector = json.loads(line)
                cache[key] = vector
            except ValueError:
                pass  # a line cut short when an earlier run was stopped
    texts = {hashlib.sha256(t.encode()).hexdigest(): t for t in map(document_text, chunks)}
    todo = [k for k in texts if k not in cache]
    started = time.time()
    with cache_path.open("a") as f:
        for i in range(0, len(todo), 8):
            batch = todo[i:i + 8]
            for key, vector in zip(batch, embed([texts[k] for k in batch])):
                cache[key] = [round(x, 6) for x in vector]
                f.write(json.dumps([key, cache[key]]) + "\n")
            f.flush()
            done = min(i + 8, len(todo))
            left = (time.time() - started) / done * (len(todo) - done)
            print(f"\r  embedding {done}/{len(todo)}, about {left:.0f}s left   ", end="", flush=True)
    if todo:
        print()
    return [cache[hashlib.sha256(document_text(c).encode()).hexdigest()] for c in chunks]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--collection", choices=("sections", "fixed"), default="sections")
    a = p.parse_args()
    path = OUT / f"{a.collection}.jsonl"
    if not path.exists():
        die(f"{path} is missing. Run: uv run chunk.py --strategy {a.collection}")
    chunks = [json.loads(line) for line in path.open(encoding="utf-8")]
    connect().close()  # find out now, not after minutes of embedding

    embedded = vectors(chunks, a.collection)
    with connect() as db:
        db.execute(SCHEMA)
        db.execute("DELETE FROM chunks WHERE collection = %s", [a.collection])
        with db.cursor() as cur:
            cur.executemany(
                """INSERT INTO chunks (collection, source, edition, current, section, heading, citation, text, embedding)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                [(a.collection, c["source"], c["edition"], c["current"], c["section"], c["heading"], c["citation"],
                  c["text"], json.dumps(v)) for c, v in zip(chunks, embedded)])
    print(f"{len(chunks)} chunks stored in collection '{a.collection}'")


if __name__ == "__main__":
    main()
