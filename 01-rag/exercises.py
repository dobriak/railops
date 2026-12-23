"""Your part: three short functions. Check each one with: uv run test_exercises.py

Stuck? solutions.py has ours. Try for ten minutes before you look.
"""


def reciprocal_rank(found: list[str], expected: list[str]) -> float:
    """Score one search (step 4).

    `found` holds the section of each result, best first. `expected` holds the
    sections that would answer the question. Return 1 divided by the position of
    the first correct result, or 0.0 if there is none.

        reciprocal_rank(["215.9", "215.103"], ["215.103"])  ->  0.5
    """
    raise NotImplementedError


def fuse(rankings: list[list[int]], k: int = 60) -> list[int]:
    """Merge several rankings of chunk ids into one, best first (step 5).

    Vector and keyword scores are on different scales, so don't compare them.
    Use positions instead (reciprocal rank fusion): each ranking gives an id
    1 / (k + position) points, with position starting at 1. Add up the points per
    id and sort by total. On a tie, keep the id that was seen first.

        fuse([[1, 2, 3], [3, 4]])  ->  [3, 1, 2, 4]
    """
    raise NotImplementedError


def check_citations(answer: str, source_count: int) -> tuple[set[int], set[int]]:
    """Return (valid, invalid) source numbers cited in the answer (step 6).

    Sources are numbered from 1 to source_count. Handle [2], [1][3] and [1, 3].

        check_citations("Yes [1]. See also [7].", 4)  ->  ({1}, {7})
    """
    raise NotImplementedError
