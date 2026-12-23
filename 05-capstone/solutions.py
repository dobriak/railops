"""Our versions of the functions in exercises.py."""

import re

NUMBER = re.compile(r"(?<![\w./])(?:(\d+)[- ])?(\d+)/(\d+)(?![\w/])|(?<![\w./])(\d+\.\d+|\d+)(?![\w/]|\.\d)")


def unsupported(report, found):
    def present(text):
        return re.search(rf"(?<![\w./-]){re.escape(text)}(?![\w/-]|\.\d)", report, re.IGNORECASE)
    return [f for f in ("location", "value") if found[f] is not None and not present(found[f])]


def reasons_for_person(triage, found, missing):
    reasons = []
    if not triage["sure"]:
        reasons.append("triage unsure")
    if triage["component"] != found["component"]:
        reasons.append("models disagree")
    if missing:
        reasons.append(f"not in report: {', '.join(missing)}")
    return reasons


def numbers(text):
    """Every number in a text, as (how it is written, its value)."""
    for m in NUMBER.finditer(text):
        whole, top, bottom, plain = m.groups()
        if plain:
            yield m[0], float(plain)
        elif int(bottom):
            yield m[0], int(whole or 0) + int(top) / int(bottom)


def invented_numbers(text, report):
    known = {round(value, 4) for _, value in numbers(report)}
    return [written for written, value in numbers(text) if round(value, 4) not in known]
