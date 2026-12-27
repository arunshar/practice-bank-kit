"""Longest stretch of logs limited by the rarest value's count (r030)."""

from collections import Counter
from collections.abc import Hashable, Iterator, Sequence


def longest_with_cap(logs: Sequence[Hashable], cap: int) -> int:
    """Return the length of the longest contiguous stretch of ``logs`` in which
    no value occurs more than ``cap`` times.

    Raise ValueError when ``cap`` is negative.
    """
    start, end = _first_longest(logs, cap)
    return end - start


def consistent_span(logs: Sequence[Hashable]) -> tuple[int, int]:
    """Return ``(start, end)``, with ``end`` exclusive, for the longest stretch
    whose most frequent value occurs exactly as often as the rarest value
    occurs in all of ``logs``.

    Return the smallest ``start`` on a tie, and ``(0, 0)`` for empty input.
    """
    if not logs:
        return (0, 0)
    # For non-empty input, a longest stretch with "at most g" also reaches g
    # exactly (the proof is in solution.md).
    return _first_longest(logs, _rarest_count(logs))


def longest_consistent_logs(logs: Sequence[Hashable]) -> int:
    """Return the length of the longest contiguous stretch whose most frequent
    value occurs exactly as often as the rarest value occurs in all of ``logs``.

    Return 0 for empty input.
    """
    start, end = consistent_span(logs)
    return end - start


def count_consistent_stretches(logs: Sequence[Hashable]) -> int:
    """Return how many non-empty contiguous stretches have a most frequent value
    that occurs exactly as often as the rarest value occurs in all of ``logs``.

    Stretches at different positions count separately.
    """
    if not logs:
        return 0
    g = _rarest_count(logs)
    # "Exactly g" is "at most g" minus "at most g - 1".
    return _count_at_most(logs, g) - _count_at_most(logs, g - 1)


def _rarest_count(logs: Sequence[Hashable]) -> int:
    """Smallest total count over the values of a non-empty input."""
    return min(Counter(logs).values())


def _smallest_starts(logs: Sequence[Hashable], cap: int) -> Iterator[tuple[int, int]]:
    """For each right end, yield (left, right): the smallest left such that
    logs[left..right] has no value more than cap times. When even the single
    element is too many (cap == 0), left is right + 1.
    """
    window: dict[Hashable, int] = {}
    left = 0
    for right, value in enumerate(logs):
        window[value] = window.get(value, 0) + 1
        # Only the new value can be over the limit, so checking it is enough.
        while window.get(value, 0) > cap:
            old = logs[left]
            window[old] -= 1
            if window[old] == 0:
                del window[old]  # keeps space at O(distinct values)
            left += 1
        yield left, right


def _first_longest(logs: Sequence[Hashable], cap: int) -> tuple[int, int]:
    if cap < 0:
        raise ValueError("cap must be at least 0")
    best = (0, 0)
    for left, right in _smallest_starts(logs, cap):
        # Strictly longer only, so the earliest start wins a tie.
        if right + 1 - left > best[1] - best[0]:
            best = (left, right + 1)
    return best


def _count_at_most(logs: Sequence[Hashable], cap: int) -> int:
    return sum(right + 1 - left for left, right in _smallest_starts(logs, cap))
