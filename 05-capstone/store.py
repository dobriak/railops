"""Where work orders wait for a person: one SQLite file, out/orders.db.

The rule "only a person approves" lives in the database, so no caller can get around it by accident.
"""

import json
import sqlite3
from datetime import datetime, timezone

from parts import OUT

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id         INTEGER PRIMARY KEY,
    created    TEXT NOT NULL,
    status     TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'approved', 'rejected')),
    decided_by TEXT,
    decided    TEXT,
    note       TEXT,
    machine    TEXT NOT NULL,   -- everything the pipeline saw and proposed, never changed
    final      TEXT,            -- what the person approved
    CHECK (status = 'waiting' OR length(trim(coalesce(decided_by, ''))) > 0)
);
CREATE TRIGGER IF NOT EXISTS starts_waiting BEFORE INSERT ON orders WHEN NEW.status <> 'waiting'
BEGIN SELECT RAISE(ABORT, 'a new order must wait for a person'); END;
CREATE TRIGGER IF NOT EXISTS decided_once BEFORE UPDATE ON orders WHEN OLD.status <> 'waiting'
BEGIN SELECT RAISE(ABORT, 'this order was already decided'); END;
CREATE TRIGGER IF NOT EXISTS keep_machine BEFORE UPDATE OF machine ON orders
BEGIN SELECT RAISE(ABORT, 'the record of what the pipeline proposed cannot change'); END;
"""
FINAL = ("component", "rule", "work")  # what a person signs


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path=None) -> sqlite3.Connection:
    OUT.mkdir(exist_ok=True)
    db = sqlite3.connect(path or OUT / "orders.db")
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def proposed(machine: dict) -> dict:
    """What the pipeline suggests a person should sign. Nothing, if the gate stopped the report."""
    if machine["reasons"]:
        return dict.fromkeys(FINAL)
    return {"component": machine["triage"]["component"], "rule": machine["rule"], "work": machine["work"]}


def add(db, machine: dict) -> int:
    with db:
        return db.execute("INSERT INTO orders (created, machine) VALUES (?, ?)", (now(), json.dumps(machine))).lastrowid


def decide(db, order_id: int, status: str, by: str, final: dict | None = None, note: str | None = None) -> None:
    with db:
        db.execute("UPDATE orders SET status = ?, decided_by = ?, decided = ?, final = ?, note = ? WHERE id = ?",
                   (status, by, now(), json.dumps(final) if final else None, note, order_id))
