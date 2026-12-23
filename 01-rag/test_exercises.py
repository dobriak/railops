"""uv run test_exercises.py      (put RAG_SOLUTIONS=1 in front to test our versions)"""

import os

if os.environ.get("RAG_SOLUTIONS") == "1":
    import solutions as code
else:
    import exercises as code

CASES = {
    "reciprocal_rank": [
        ((["215.9", "215.103"], ["215.103"]), 0.5),
        ((["215.103", "215.103"], ["215.103"]), 1.0),
        ((["215.9", "232.103", "231.1"], ["231.27", "231.1", "232.103"]), 0.5),
        ((["215.9"], ["215.103"]), 0.0),
        (([], ["215.103"]), 0.0),
    ],
    "fuse": [
        (([[1, 2, 3], [3, 4]],), [3, 1, 2, 4]),
        (([[7, 8], [8, 7]],), [7, 8]),
        (([[], [5, 6]],), [5, 6]),
        (([[1, 2], [3, 2]], 1), [2, 1, 3]),
        (([],), []),
    ],
    "check_citations": [
        (("Yes [1]. See also [7].", 4), ({1}, {7})),
        (("Limit is 7/8 inch [2][3].", 4), ({2, 3}, set())),
        (("Both apply [1, 3].", 4), ({1, 3}, set())),
        (("Section 215.103 (a) says so.", 4), (set(), set())),
        (("See [0] and [4].", 4), ({4}, {0})),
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
