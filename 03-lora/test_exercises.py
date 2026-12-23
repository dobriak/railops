"""uv run test_exercises.py      (put LORA_SOLUTIONS=1 in front to test our versions)"""

import os

import torch

if os.environ.get("LORA_SOLUTIONS") == "1":
    import solutions as code
else:
    import exercises as code

T = torch.tensor
IDENTITY, X = T([[1.0, 0.0], [0.0, 1.0]]), T([[1.0, 2.0]])
CASES = {
    "parse_inches": [
        (("7/8",), 0.875), (("2-1/2",), 2.5), (("2 1/2",), 2.5), (("10.5",), 10.5), (("4",), 4.0),
        ((" 0.4375 ",), 0.4375), (("n/a",), None), (("",), None),
    ],
    "mask_prompt": [
        (([5, 6, 7], [8, 9]), ([5, 6, 7, 8, 9], [-100, -100, -100, 8, 9])),
        (([], [1]), ([1], [1])),
    ],
    "lora_layer": [
        # b starts at zero, so an untrained adapter changes nothing.
        ((X, IDENTITY, T([[1.0, 1.0]]), T([[0.0], [0.0]]), 2), [[1.0, 2.0]]),
        ((X, IDENTITY, T([[1.0, 1.0]]), T([[1.0], [0.0]]), 2), [[7.0, 2.0]]),
        ((X, IDENTITY, IDENTITY, IDENTITY, 1), [[1.5, 3.0]]),  # rank 2: scaled by 1/2
        ((X, T([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]), T([[1.0, 0.0]]), T([[0.0], [0.0], [1.0]]), 1), [[1.0, 2.0, 4.0]]),
    ],
}


def plain(value):
    return value.tolist() if isinstance(value, torch.Tensor) else value


failed = 0
for name, cases in CASES.items():
    wrong = []
    try:
        for args, want in cases:
            try:
                got = plain(getattr(code, name)(*args))
            except NotImplementedError:
                raise
            except Exception as e:  # show learners their error next to the case that caused it
                got = f"{type(e).__name__}: {e}"
            if got != want:
                wrong.append((args, want, got))
    except NotImplementedError:
        print(f"todo  {name}")
        failed += 1
        continue
    print(f"{'FAIL' if wrong else 'ok  '}  {name}")
    for args, want, got in wrong:
        print(f"      {name}{tuple(plain(a) for a in args)} should be {want}, got {got}")
    failed += bool(wrong)
raise SystemExit(bool(failed))
