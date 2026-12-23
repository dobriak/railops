"""Shared plumbing: paths, the model servers and the database. Nothing to learn here."""

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORPUS = HERE.parent / "corpus"
OUT = HERE / "out"

CHAT_URL = os.environ.get("CHAT_URL", "http://127.0.0.1:8080")
EMBED_URL = os.environ.get("EMBED_URL", "http://127.0.0.1:8081")
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://rag:rag@127.0.0.1:5433/rag")


def die(message: str):
    sys.exit(f"\n{message}")


def post(url: str, body: dict) -> dict:
    request = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        die(f"{url} answered {e.code}: {e.read().decode(errors='replace')[:300]}")
    except (urllib.error.URLError, ConnectionError):
        die(f"No answer from {url}. Start the models with: ../00-setup/servers.sh start")


def embed(texts: list[str]) -> list[list[float]]:
    data = post(f"{EMBED_URL}/v1/embeddings", {"input": texts})["data"]
    return [d["embedding"] for d in sorted(data, key=lambda d: d["index"])]


# This embedding model was trained with these prefixes. Leaving them out still
# "works", but makes results quietly worse.
def embed_query(question: str) -> list[float]:
    return embed([f"task: search result | query: {question}"])[0]


def document_text(chunk: dict) -> str:
    return f"title: {chunk['heading'] or 'none'} | text: {chunk['text']}"


def chat(system: str, user: str, max_tokens: int = 300) -> str:
    reply = post(f"{CHAT_URL}/v1/chat/completions", {
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": 0, "max_tokens": max_tokens, "chat_template_kwargs": {"enable_thinking": False}})
    return reply["choices"][0]["message"]["content"].strip()


def connect():
    import psycopg
    from psycopg.rows import dict_row
    try:
        return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=5)
    except psycopg.OperationalError as e:
        die(f"Cannot reach the database. Start it with: docker compose up -d --wait\n({str(e).splitlines()[0]})")


def yours(name: str):
    """Fetch a function from exercises.py, or from solutions.py if RAG_SOLUTIONS=1."""
    if os.environ.get("RAG_SOLUTIONS") == "1":
        import solutions as module
    else:
        import exercises as module
    function = getattr(module, name)

    def call(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except NotImplementedError:
            die(f"This needs {name}() in exercises.py. Write it, or use ours: put RAG_SOLUTIONS=1 before the command.")
    return call
