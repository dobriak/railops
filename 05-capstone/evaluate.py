"""Steps 3 to 5: measure the pipeline as a whole, not only its parts.

    uv run evaluate.py gate
    uv run evaluate.py search
    uv run evaluate.py drafts --limit 30
"""

import argparse
import json
import re
import sys

from parts import OUT, lora, rag
from pipeline import candidate_rules, finding, find_sections, gate, process, read

SETS = ("dev", "test")


def load(name: str) -> list[dict]:
    path = OUT / f"{name}.jsonl"
    if not path.exists():
        sys.exit("\nNo data yet. Run: uv run data.py")
    return [json.loads(line) for line in path.open(encoding="utf-8")]


def readings(name: str) -> list[tuple[dict, dict]]:
    """Pair each report with what the two models read. Saved, because that is the slow part. The gate is not saved."""
    rows, path = load(name), OUT / f"readings-{name}.jsonl"
    saved = {}
    if path.exists():
        for line in path.open(encoding="utf-8"):
            try:
                seen = json.loads(line)
                saved[seen["report"]] = seen
            except json.JSONDecodeError:
                continue  # a line cut short when a run was interrupted
    with path.open("a", encoding="utf-8") as f:
        for i, row in enumerate(rows, 1):
            if row["report"] not in saved:
                saved[row["report"]] = read(row["report"])
                f.write(json.dumps(saved[row["report"]]) + "\n")
                f.flush()
                print(f"\r  reading {i}/{len(rows)}", end="", file=sys.stderr, flush=True)
    print("\r" + " " * 30 + "\r", end="", file=sys.stderr)
    return [(row, saved[row["report"]]) for row in rows]


def mistakes(row: dict, seen: dict) -> list[str]:
    """What is wrong in a reading, compared with the answer key."""
    want, got = row["answer"], seen["found"]
    wrong = [] if seen["triage"]["component"] == want["component"] else ["triage"]
    same = lambda f: lora.call("evaluate", "same", f, got[f], want[f])  # noqa: E731
    return wrong + [f for f in ("component", "location", "measurement", "value") if not same(f)]


def wrongly_cleared(row: dict, seen: dict) -> bool:
    """The most dangerous mistake: the finding says "within the limit" about a car that is defective."""
    return row["defective"] and finding(seen["found"]).startswith("within")


def measure_gate(name: str, show: int = 8) -> dict:
    pairs = readings(name)
    wrong = [mistakes(row, seen) for row, seen in pairs]
    reasons = [gate(seen) for _, seen in pairs]
    n = len(pairs)
    print(f"\nEach part alone, on {n} reports from {name}")
    print(f"  triage right           {sum('triage' not in w for w in wrong) / n:>5.0%}")
    print(f"  extraction right       {sum(not set(w) - {'triage'} for w in wrong) / n:>5.0%}   (all four fields)")
    print(f"  both right             {sum(not w for w in wrong) / n:>5.0%}")

    print(f"\n{'What the gate does':<34}{'reports':>8}{'with a mistake':>16}{'wrongly cleared':>17}")

    def line(label: str, chosen: list[int]) -> tuple[int, int, int]:
        counts = len(chosen), sum(bool(wrong[i]) for i in chosen), sum(wrongly_cleared(*pairs[i]) for i in chosen)
        print(f"{label:<34}{counts[0]:>8}{counts[1]:>16}{counts[2]:>17}")
        return counts

    line("no gate, everything is drafted", list(range(n)))
    for reason in ("triage unsure", "models disagree", "not in report"):
        line(f"  stopped by: {reason}", [i for i in range(n) if any(r.startswith(reason) for r in reasons[i])])
    drafted = [i for i in range(n) if not reasons[i]]
    count, bad, cleared = line("with the gate, drafted", drafted)
    if show and bad:
        print("\nMistakes that got through:")
        for i in [i for i in drafted if wrong[i]][:show]:
            row, seen = pairs[i]
            print(f"  {row['report'][:100]}")
            for f in wrong[i]:
                got = seen["triage"]["component"] if f == "triage" else seen["found"][f]
                print(f"    {f}: got {got}, should be {row['answer']['component' if f == 'triage' else f]}")
    return {"drafted": count / n, "right": 1 - bad / count if count else 0, "cleared": cleared}


def measure_search(name: str) -> dict:
    """Only drafted reports whose rule has to be searched for. For the rest, code knows the rule."""
    with rag.call("common", "connect") as db:
        todo = [(row, seen) for row, seen in readings(name) if not gate(seen) and len(candidate_rules(db, seen)) > 1]
        print(f"\n{len(todo)} reports from {name} need a search\n\n{'search with':<34}{'1st':>6}{'in 2':>6}{'in 5':>6}")
        scores = {}
        for label, helped in (("the report", False), ("the report + what triage said", True)):
            found = [(find_sections(db, seen["report"], seen["triage"]["component"], 5, helped), row["rule"].split("(")[0])
                     for row, seen in todo]
            scores[helped] = [sum(want in sections[:k] for sections, want in found) / max(len(todo), 1) for k in (1, 2, 5)]
            print(f"{label:<34}" + "".join(f"{s:>6.0%}" for s in scores[helped]))
    return scores


def same_rule(got: str | None, want: str) -> bool:
    """Same section and letter. 215.115(a) and 215.115(a)(1) count as the same rule."""
    if got is None or want == "231":
        return got == "Part 231" and want == "231"
    short = lambda rule: re.match(r"[\d.]+(\([a-z]\))?", rule)  # noqa: E731
    if short(want)[1] is None:  # the answer key names a whole section
        return got.split("(")[0] == want
    return short(got)[0] == short(want)[0]


def measure_drafts(name: str, limit: int, always_write: bool = False) -> None:
    rows = [row for row, seen in readings(name) if not gate(seen)][:limit]
    tally = {"code": [], "model": []}  # who chose the rule, and was it right?
    asked = failed = 0
    seconds = 0.0
    with rag.call("common", "connect") as db:
        for i, row in enumerate(rows, 1):
            order = process(db, row["report"], always_write)
            chooser = "model" if len(candidate_rules(db, order)) > 1 else "code"
            good = same_rule(order["rule"], row["rule"])
            tally[chooser].append("right" if good else "wrong" if order["rule"] else "none")
            asked += "write" in order["seconds"]
            failed += "dropped_text" in order
            seconds += sum(order["seconds"].values())
            if "write" not in order["seconds"] and good:
                continue  # nothing to learn from plain words and a right rule
            print(f"\n{i}. {row['report']}\n   {order['rule']}{'' if good else ', should be ' + row['rule']}: {order['work']}")
            for warning in order["warnings"]:
                print(f"   CHECK  {warning}")
            if "dropped_text" in order:
                print(f"   the model wrote: {order['dropped_text']}")
    print(f"\n{len(rows)} drafts from {name}, {seconds / max(len(rows), 1):.1f}s each")
    for chooser, label in (("code", "rule looked up by code"), ("model", "rule chosen by the model")):
        got = tally[chooser]
        print(f"  {label:<26}{got.count('right')} right, {got.count('wrong')} wrong, {got.count('none')} left open")
    print(f"  wording by the model       {asked} drafts, of which {failed} failed a check")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=("gate", "search", "drafts"))
    p.add_argument("--set", choices=SETS, default="dev")
    p.add_argument("--limit", type=int, default=30, help="drafts: how many to write")
    p.add_argument("--always-write", action="store_true", help="drafts: let the chat model word every draft")
    a = p.parse_args()
    if a.what == "gate":
        measure_gate(a.set)
    elif a.what == "search":
        measure_search(a.set)
    else:
        measure_drafts(a.set, a.limit, a.always_write)


if __name__ == "__main__":
    main()
