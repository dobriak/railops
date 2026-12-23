"""Your part: three short functions. Check each one with: uv run test_exercises.py

Stuck? solutions.py has ours. Try for ten minutes before you look.
"""


def unsupported(report: str, found: dict) -> list[str]:
    """Which extracted fields are not in the report? (step 2)

    `found` is what exercise 03 returns. Check "location" and "value", in that order, and return
    the names of those whose text is not in the report. Ignore upper and lower case. A field
    that is None makes no claim, so it is fine.

    Match whole items only: the report "gaged 1-7/8 in" does not support the value "7/8", and "10.5" does
    not support "10" or "0.5". A full stop or comma after an item is fine: "at L2, gaged 7/8."

        unsupported("flange worn at L2, 7/8 in", {"location": "R2", "value": "7/8", ...})  ->  ["location"]
    """
    raise NotImplementedError


def reasons_for_person(triage: dict, found: dict, missing: list[str]) -> list[str]:
    """Should a person take over before anything is drafted? (step 3)

    `triage` is like {"component": "wheels", "confidence": 0.93, "sure": True}. `missing` is what unsupported()
    returned. Return every reason that applies, in this order, or an empty list:

        "triage unsure"           triage is not sure
        "models disagree"         triage and extraction name different components
        "not in report: value"    anything is missing; join several with ", "
    """
    raise NotImplementedError


def invented_numbers(text: str, report: str) -> list[str]:
    """Which numbers in a draft are not in the report? (step 5)

    Return them as written in `text`, in order. Compare by value: 7/8 and 0.875 are the same number, and so are
    10-1/2, "10 1/2" and 10.5. Skip digits that belong to a word, such as the 2 in L2.

        invented_numbers("Flange 0.875 in, limit 1 in", "flange gaged 7/8 in")  ->  ["1"]
    """
    raise NotImplementedError
