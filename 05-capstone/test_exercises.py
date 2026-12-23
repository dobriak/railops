"""uv run test_exercises.py      (put CAP_SOLUTIONS=1 in front to test our versions)"""

import os

if os.environ.get("CAP_SOLUTIONS") == "1":
    import solutions as code
else:
    import exercises as code


def found(location=None, value=None, component="wheels"):
    return {"component": component, "location": location, "measurement": "flange_thickness_in" if value else None, "value": value}


SURE = {"component": "wheels", "confidence": 0.93, "sure": True}
UNSURE = {"component": "wheels", "confidence": 0.41, "sure": False}
CASES = {
    "unsupported": [
        (("flange worn at L2, 7/8 in", found("L2", "7/8")), []),
        (("flange worn at L2, 7/8 in", found("R2", "7/8")), ["location"]),
        (("flange worn at L2, 7/8 in", found("R2", "3/4")), ["location", "value"]),
        (("FLANGE WORN AT L2, GAGED 7/8.", found("l2", "7/8")), []),
        (("flange at L2 gaged 1-7/8 in", found("L2", "7/8")), ["value"]),
        (("piston travel 10.5 in", found(None, "10")), ["value"]),
        (("piston travel 10.5 in", found(None, "0.5")), ["value"]),
        (("broken knuckle B-end.", found("B-end")), []),
        (("car rides rough", found()), []),
    ],
    "reasons_for_person": [
        ((SURE, found(), []), []),
        ((UNSURE, found(), []), ["triage unsure"]),
        ((SURE, found(component="truck"), []), ["models disagree"]),
        ((SURE, found(), ["location", "value"]), ["not in report: location, value"]),
        ((UNSURE, found(component="unclear"), ["value"]), ["triage unsure", "models disagree", "not in report: value"]),
    ],
    "invented_numbers": [
        (("Flange 0.875 in, limit 1 in", "flange gaged 7/8 in"), ["1"]),
        (("Travel is 10.5 inches.", "travel 10-1/2 in"), []),
        (("Travel is 10-1/2 inches.", "more than 10 1/2 inches"), []),
        (("Check L2 and R4.", "flange worn"), []),
        (("Crack of 6-1/4 in, then 3/8 in", "crack 6.25 in"), ["3/8"]),
        (("Gaged 7/8 in.", "gaged 1-7/8 in"), ["7/8"]),
        (("Inspect the seal.", "seal loose"), []),
    ],
}

failed = 0
for name, cases in CASES.items():
    try:
        wrong = [(args, want, got) for args, want in cases if (got := getattr(code, name)(*args)) != want]
    except NotImplementedError:
        print(f"todo  {name}")
        failed += 1
        continue
    print(f"{'FAIL' if wrong else 'ok  '}  {name}")
    for args, want, got in wrong:
        print(f"      {name}{args} should be {want}, got {got}")
    failed += bool(wrong)
raise SystemExit(bool(failed))
