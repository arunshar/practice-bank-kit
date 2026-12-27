"""a112: reorder error codes by how often they occur."""

from collections import Counter
from typing import Iterable, List, Sequence


def _expand(ordered_codes: Iterable[int], counts: Counter) -> List[int]:
    """Repeat each code as many times as it was counted."""
    result: List[int] = []
    for code in ordered_codes:
        result.extend([code] * counts[code])
    return result


def sort_by_frequency(codes: Sequence[int]) -> List[int]:
    """Return a new list with all codes, lowest frequency first.

    Codes with equal frequency are ordered by smaller value first.
    The input is not changed.
    """
    counts = Counter(codes)
    # Only distinct codes are sorted, so repeated codes add no sorting work.
    ordered = sorted(counts, key=lambda code: (counts[code], code))
    return _expand(ordered, counts)


def sort_most_frequent_first(codes: Sequence[int]) -> List[int]:
    """Return a new list with all codes, highest frequency first.

    Codes with equal frequency are ordered by smaller value first.
    The input is not changed.
    """
    counts = Counter(codes)
    # Negate the count only. reverse=True would also reverse the tie rule.
    ordered = sorted(counts, key=lambda code: (-counts[code], code))
    return _expand(ordered, counts)


def sort_by_frequency_then_arrival(codes: Sequence[int]) -> List[int]:
    """Return a new list with all codes, lowest frequency first.

    Among codes with equal frequency, the code that occurs first in the input
    comes first. All copies of one code are next to each other.
    The input is not changed.
    """
    counts = Counter(codes)
    # A Counter keeps first-insertion order and sorted() is stable,
    # so tied codes keep their order of first appearance.
    ordered = sorted(counts, key=lambda code: counts[code])
    return _expand(ordered, counts)


def sort_bounded_codes(codes: Sequence[int], max_code: int) -> List[int]:
    """Return a new list with all codes, lowest frequency first.

    Codes with equal frequency are ordered by smaller value first.
    Every code must be between 0 and max_code, both included.
    Raise ValueError if max_code is negative or a code is out of range.
    The input is not changed.
    """
    if max_code < 0:
        raise ValueError("max_code must be at least 0")

    counts = [0] * (max_code + 1)
    for code in codes:
        # Without this check, code -1 would silently count as max_code.
        if not 0 <= code <= max_code:
            raise ValueError(f"code {code} is outside 0..{max_code}")
        counts[code] += 1

    # groups[f] holds the codes that occur f times. The scan goes up in
    # value, so each group is already in increasing order.
    groups: List[List[int]] = [[] for _ in range(max(counts) + 1)]
    for code, count in enumerate(counts):
        if count > 0:
            groups[count].append(code)

    result: List[int] = []
    for count, group in enumerate(groups):
        for code in group:
            result.extend([code] * count)
    return result
