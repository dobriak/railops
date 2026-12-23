"""uv run test_exercises.py      (put TS_SOLUTIONS=1 in front to test our versions)"""

import os

if os.environ.get("TS_SOLUTIONS") == "1":
    import solutions as code
else:
    import exercises as code

YEAR = [float(v) for v in range(10, 62)]  # 52 weeks: 10, 11, ... 61
CASES = {
    "cut_points": [
        ((100, 12, 3, 4, 52), [80, 84, 88]),
        ((70, 12, 3, 4, 52), [54, 58]),
        ((60, 12, 3, 4, 52), []),
        ((64, 12, 1, 4, 52), [52]),
        ((20, 1, 4, 1, 0), [16, 17, 18, 19]),
    ],
    "same_week_last_year": [
        ((YEAR, 2), [10.0, 11.0]),
        (([1.0, 2.0, 3.0] + YEAR, 3), [10.0, 11.0, 12.0]),
        ((YEAR, 52), YEAR),
    ],
    "quantile_loss": [
        ((30, 20, 0.9), 9.0), ((20, 30, 0.9), 1.0), ((25, 25, 0.9), 0.0), ((30, 20, 0.5), 5.0), ((20, 30, 0.1), 9.0),
    ],
}


def same(a, b) -> bool:
    if isinstance(b, list):
        return a is not None and len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a is not None and abs(a - b) < 1e-9


failed = 0
for name, cases in CASES.items():
    wrong = []
    try:
        for args, want in cases:
            try:
                got = getattr(code, name)(*args)
                fine = same(got, want)
            except NotImplementedError:
                raise
            except Exception as e:  # show learners their error next to the case that caused it
                got, fine = f"{type(e).__name__}: {e}", False
            if not fine:
                wrong.append((args, want, got))
    except NotImplementedError:
        print(f"todo  {name}")
        failed += 1
        continue
    print(f"{'FAIL' if wrong else 'ok  '}  {name}")
    for args, want, got in wrong:
        print(f"      {name}{args} should be {want}, got {got}")
    failed += bool(wrong)
raise SystemExit(bool(failed))
