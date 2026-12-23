"""Our versions of exercises.py."""

import re


def reciprocal_rank(found: list[str], expected: list[str]) -> float:
    for position, section in enumerate(found, 1):
        if section in expected:
            return 1 / position
    return 0.0


def fuse(rankings: list[list[int]], k: int = 60) -> list[int]:
    points: dict[int, float] = {}
    for ranking in rankings:
        for position, chunk_id in enumerate(ranking, 1):
            points[chunk_id] = points.get(chunk_id, 0) + 1 / (k + position)
    return sorted(points, key=points.get, reverse=True)  # sorted() keeps first-seen order on ties


def check_citations(answer: str, source_count: int) -> tuple[set[int], set[int]]:
    cited = {int(n) for group in re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", answer) for n in group.split(",")}
    valid = {n for n in cited if 1 <= n <= source_count}
    return valid, cited - valid
