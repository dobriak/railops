"""Step 6: a person decides. Nothing else can.

    uv run review.py list
    uv run review.py show 3
    uv run review.py approve 3 --by Ana
    uv run review.py approve 4 --by Ana --component brakes --rule "232.103(f)" --work "Test the brake cylinder."
    uv run review.py reject 5 --by Ana --note "same car as order 3"
    uv run review.py stats
"""

import argparse
import json
import sqlite3
import sys

import store
from intake import show


def get(db, order_id: int) -> tuple[sqlite3.Row, dict]:
    row = db.execute("SELECT * FROM orders WHERE id = ?", [order_id]).fetchone()
    if not row:
        sys.exit(f"There is no order {order_id}.")
    return row, json.loads(row["machine"])


def listing(db) -> None:
    rows = db.execute("SELECT * FROM orders WHERE status = 'waiting' ORDER BY id").fetchall()
    for row in rows:
        m = json.loads(row["machine"])
        kind = "PERSON" if m["reasons"] else "check " if m["warnings"] else "draft "
        print(f"{row['id']:>4}  {kind}  {m['report'][:90]}")
    print(f"{len(rows)} waiting")


def approve(db, a) -> None:
    _, machine = get(db, a.id)
    typed = {f: getattr(a, f) for f in store.FINAL}
    final = {f: typed[f] or value for f, value in store.proposed(machine).items()}
    missing = [f"--{f}" for f in store.FINAL if not final[f]]
    if missing:
        sys.exit(f"The pipeline left this open. Fill in: {' '.join(missing)}")
    store.decide(db, a.id, "approved", a.by, final, a.note)
    print(f"Order {a.id} approved by {a.by}.")


def stats(db) -> None:
    """What people changed is the best measurement you will ever get, and it is free."""
    rows = db.execute("SELECT * FROM orders WHERE status <> 'waiting'").fetchall()
    approved = [(store.proposed(json.loads(r["machine"])), json.loads(r["final"])) for r in rows if r["status"] == "approved"]
    drafted = [(p, f) for p, f in approved if p["component"]]
    print(f"{len(rows)} decided: {len(approved)} approved, {len(rows) - len(approved)} rejected")
    print(f"{len(approved) - len(drafted)} of the approved were filled in by a person from the start")
    if drafted:
        print(f"{sum(p == f for p, f in drafted)} of {len(drafted)} drafts approved unchanged")
        for field in store.FINAL:
            print(f"  {field} corrected: {sum(p[field] != f[field] for p, f in drafted)}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=("list", "show", "approve", "reject", "stats"))
    p.add_argument("id", type=int, nargs="?")
    p.add_argument("--by", help="your name")
    p.add_argument("--component")
    p.add_argument("--rule")
    p.add_argument("--work")
    p.add_argument("--note")
    a = p.parse_args()
    if a.action not in ("list", "stats") and a.id is None:
        p.error(f"{a.action} needs an order number")
    if a.action == "reject" and not a.note:
        p.error("reject needs --note, so that others can learn from it")
    db = store.connect()
    try:
        if a.action == "list":
            listing(db)
        elif a.action == "stats":
            stats(db)
        elif a.action == "show":
            row, machine = get(db, a.id)
            show(machine)
            print(f"  status      {row['status']}" + (f" by {row['decided_by']}: {row['final'] or row['note']}" if row["decided_by"] else ""))
            print(f"  made with   {json.dumps(machine['made_with'])}")
            if machine["rule_text"]:
                print(f"\n  {machine['rule']}: {machine['rule_text']}")
        elif a.action == "approve":
            approve(db, a)
        else:
            get(db, a.id)
            store.decide(db, a.id, "rejected", a.by, note=a.note)
            print(f"Order {a.id} rejected by {a.by}.")
    except sqlite3.IntegrityError as e:
        sys.exit("Say who decides: --by NAME" if "CHECK" in str(e) else f"Not possible: {e}.")


if __name__ == "__main__":
    main()
