"""s009: choose k non-adjacent servers with the smallest possible largest value.

The single-answer functions binary search the score and check each limit with a
greedy scan. The every-k function switches servers on in increasing order of value.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Callable, Sequence


def _is_int(item: object) -> bool:
    """Return True for integers, excluding bool."""
    return isinstance(item, int) and not isinstance(item, bool)


def _validate(values: Sequence[int], k: int, most: int) -> None:
    """Raise ValueError unless the values are integers and 1 <= k <= most."""
    if len(values) == 0:
        raise ValueError("values must not be empty")
    if not all(_is_int(value) for value in values):
        raise ValueError("every value must be an integer")
    if not _is_int(k) or not 1 <= k <= most:
        raise ValueError(f"k must be an integer from 1 to {most}")


def _count_within(
    values: Sequence[int], limit: int, gap: int, start: int, stop: int
) -> int:
    """Return the most servers in [start, stop) that fit under the limit."""
    count = 0
    index = start
    while index < stop:
        if values[index] <= limit:
            count += 1
            index += gap
        else:
            index += 1
    return count


def _search(values: Sequence[int], works: Callable[[int], bool]) -> int:
    """Return the smallest limit between min(values) and max(values) that works."""
    low, high = min(values), max(values)
    while low < high:
        middle = (low + high) // 2
        if works(middle):
            high = middle
        else:
            low = middle + 1
    return low


def min_largest_value(values: Sequence[int], k: int) -> int:
    """Return the smallest possible largest value over k non-adjacent servers.

    Raise ValueError if the input is invalid or k servers cannot be chosen.
    """
    return min_largest_value_with_gap(values, k, 2)


def choose_servers(values: Sequence[int], k: int) -> list[int]:
    """Return the first best choice of k servers in dictionary order.

    Raise ValueError if the input is invalid or k servers cannot be chosen.
    """
    limit = min_largest_value(values, k)
    chosen: list[int] = []
    for index, value in enumerate(values):
        if value <= limit and index - 1 not in chosen:
            chosen.append(index)
            if len(chosen) == k:
                break
    return chosen


def min_largest_value_with_gap(values: Sequence[int], k: int, gap: int) -> int:
    """Return the best score when chosen indices differ by at least gap.

    Raise ValueError if the input is invalid or k servers cannot be chosen.
    """
    if not _is_int(gap) or gap < 1:
        raise ValueError("gap must be an integer of at least 1")
    n = len(values)
    _validate(values, k, (n + gap - 1) // gap)
    return _search(values, lambda limit: _count_within(values, limit, gap, 0, n) >= k)


def min_largest_value_on_ring(values: Sequence[int], k: int) -> int:
    """Return the best score when the last server also neighbors server 0.

    Raise ValueError if the input is invalid or k servers cannot be chosen.
    """
    n = len(values)
    _validate(values, k, (n + 1) // 2)
    if n == 1:
        return values[0]

    def works(limit: int) -> bool:
        """Check the row without the last server, then the row without the first."""
        return (
            _count_within(values, limit, 2, 0, n - 1) >= k
            or _count_within(values, limit, 2, 1, n) >= k
        )

    return _search(values, works)


def min_largest_for_every_k(values: Sequence[int]) -> list[int]:
    """Return the base answer for k = 1, 2, ..., (n + 1) // 2 in O(n log n) time.

    Raise ValueError if values is empty or holds a non-integer.
    """
    n = len(values)
    _validate(values, 1, n)

    positions: dict[int, list[int]] = defaultdict(list)
    for index, value in enumerate(values):
        positions[value].append(index)

    # run_length is shifted by one so that both ends of the row have a zero beside them.
    run_length = [0] * (n + 2)
    capacity = 0
    answers: list[int] = []
    for value in sorted(positions):
        for index in positions[value]:
            spot = index + 1
            left, right = run_length[spot - 1], run_length[spot + 1]
            merged = left + 1 + right
            run_length[spot] = merged
            run_length[spot - left] = merged
            run_length[spot + right] = merged
            capacity += (merged + 1) // 2 - (left + 1) // 2 - (right + 1) // 2
        if capacity > len(answers):
            answers.append(value)
    return answers
