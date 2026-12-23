"""uv run test_exercises.py      (put S1_SOLUTIONS=1 in front to test our versions)"""

import os

if os.environ.get("S1_SOLUTIONS") == "1":
    import solutions as code
else:
    import exercises as code

T, F = True, False
CASES = {
    "calibration_error": [
        (([0.9, 0.9], [T, F]), 0.4),
        (([1.0, 1.0], [T, T]), 0.0),
        (([0.9, 0.9, 0.9, 0.1], [T, T, F, F]), 0.2),
        (([0.5, 0.7], [T, F], 1), 0.1),
        (([0.55, 0.95], [F, T], 10), 0.3),
    ],
    "soften": [
        (({"a": 0.8, "b": 0.2}, 2), {"a": 2 / 3, "b": 1 / 3}),
        (({"a": 0.8, "b": 0.2}, 1), {"a": 0.8, "b": 0.2}),
        (({"a": 0.8, "b": 0.2}, 0.5), {"a": 16 / 17, "b": 1 / 17}),
        (({"a": 1.0, "b": 0.0}, 3), {"a": 1.0, "b": 0.0}),
    ],
    "choose_threshold": [
        (([0.9, 0.8, 0.6, 0.5], [T, T, F, T], 0.95), 0.8),
        (([0.5, 0.9, 0.6, 0.8], [T, T, F, T], 0.75), 0.5),
        (([0.9, 0.8, 0.7], [F, T, T], 0.95), None),
        (([0.9, 0.7, 0.7], [T, T, F], 0.95), 0.9),
        (([0.9, 0.8, 0.7, 0.6], [F, T, T, T], 0.75), 0.6),
    ],
}


def same(a, b) -> bool:
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if a is None or b is None:
        return a is b
    return isinstance(a, (int, float)) and abs(a - b) < 1e-6


failed = 0
for name, cases in CASES.items():
    try:
        wrong = [(args, want, got) for args, want in cases if not same(got := getattr(code, name)(*args), want)]
    except NotImplementedError:
        print(f"todo  {name}")
        failed += 1
        continue
    print(f"{'FAIL' if wrong else 'ok  '}  {name}")
    for args, want, got in wrong:
        print(f"      {name}{args} should be {want}, got {got}")
    failed += bool(wrong)
raise SystemExit(bool(failed))
