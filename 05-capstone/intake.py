"""Steps 2 and 6: put reports through the pipeline and store the drafts for review.

    uv run intake.py "flange worn thin at L2, gaged 7/8 in"
    uv run intake.py --sample 5
"""

import argparse
import json
import random
import urllib.request

import store
from evaluate import load
from parts import lora, rag, system1
from pipeline import CHAT_URL, process, settings


def made_with() -> dict:
    """Which models and settings made this draft. Without it, nobody can explain a draft later."""
    urls = {"triage": system1.value("common", "DECIDE_URL"), "extraction": lora.value("extract", "EXTRACT_URL"),
            "wording": CHAT_URL}
    models = {}
    for name, url in urls.items():
        try:
            with urllib.request.urlopen(f"{url}/v1/models", timeout=10) as reply:
                models[name] = json.load(reply)["data"][0]["id"]
        except OSError:
            raise SystemExit(f"\nNo answer from {url}. Start the models: ../00-setup/servers.sh start chat embed decide extract")
    return {"models": models, "triage settings": settings()}


def show(machine: dict) -> None:
    triage, found = machine["triage"], machine["found"]
    print(f"\n  report      {machine['report']}")
    print(f"  triage      {triage['component']} ({triage['confidence']:.0%}{'' if triage['sure'] else ', unsure'})")
    print(f"  extracted   {', '.join(f'{k}: {v}' for k, v in found.items() if v)}")
    if machine["reasons"]:
        print(f"  NEEDS A PERSON: {'; '.join(machine['reasons'])}")
    else:
        print(f"  finding     {machine['finding']}")
        print(f"  rule        {machine['rule'] or 'none cited'}")
        print(f"  work        {machine['work']}")
        for warning in machine["warnings"]:
            print(f"  CHECK       {warning}")
        if machine.get("dropped_text"):
            print(f"  dropped     {machine['dropped_text']}")
    print(f"  seconds     {', '.join(f'{k} {v}' for k, v in machine['seconds'].items())}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("report", nargs="?")
    p.add_argument("--sample", type=int, help="take N random reports from the test set instead")
    a = p.parse_args()
    if not a.report and not a.sample:
        p.error("give a report, or --sample N")
    reports = [a.report] if a.report else [r["report"] for r in random.sample(load("test"), a.sample)]
    versions, orders = made_with(), store.connect()
    with rag.call("common", "connect") as db:
        for report in reports:
            machine = process(db, report) | {"made_with": versions}
            show(machine)
            print(f"  waiting for review as order {store.add(orders, machine)}", flush=True)


if __name__ == "__main__":
    main()
