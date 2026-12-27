"""s009: choose k non-adjacent servers with the smallest possible largest value."""

from __future__ import annotations

from typing import Callable, Sequence


def _is_int(item: object) -> bool:
    """Return True for real integers. bool is a subclass of int, so reject it."""
    return isinstance(item, int) and not isinstance(item, bool)


def _validate(values: Sequence[int], k: int, most: int) -> None:
    """Raise ValueError unless k servers can be chosen, where `most` is the limit."""
    if len(values) == 0:
        raise ValueError("values must not be empty")
    if not all(_is_int(value) for value in values):
        raise ValueError("every value must be an integer")
    if not _is_int(k) or not 1 <= k <= most:
        raise ValueError(f"k must be an integer from 1 to {most}")


def _can_choose(
    values: Sequence[int], k: int, limit: int, gap: int, start: int, stop: int
) -> bool:
    """Greedy check: can k servers in [start, stop) all have a value <= limit?"""
    chosen = 0
    index = start
    while index < stop:
        if values[index] <= limit:
            chosen += 1
            if chosen == k:
                return True
            index += gap  # the next gap - 1 servers are blocked
        else:
            index += 1
    return False


def _smallest_limit(values: Sequence[int], feasible: Callable[[int], bool]) -> int:
    """Binary search the smallest feasible limit. max(values) must be feasible."""
    low, high = min(values), max(values)
    while low < high:
        middle = low + (high - low) // 2  # rounds down, so middle < high
        if feasible(middle):
            high = middle  # middle works, so keep it as a candidate
        else:
            low = middle + 1  # middle fails, so every smaller limit fails
    return low


def min_largest_value(values: Sequence[int], k: int) -> int:
    """Return the smallest possible largest value over exactly k chosen servers.

    No two chosen servers may have indices that differ by 1.
    Raise ValueError if the input is invalid or k servers cannot be chosen.
    """
    return min_largest_value_with_gap(values, k, 2)


def choose_servers(values: Sequence[int], k: int) -> list[int]:
    """Return the indices, in increasing order, of a best choice of k servers.

    The choice has the score that min_largest_value returns. Among such choices,
    return the index list that comes first in dictionary order.
    Raise ValueError if the input is invalid or k servers cannot be chosen.
    """
    limit = min_largest_value(values, k)
    chosen: list[int] = []
    index = 0
    while len(chosen) < k:  # the limit is feasible, so the scan finds k servers
        if values[index] <= limit:
            chosen.append(index)
            index += 2
        else:
            index += 1
    return chosen


def min_largest_value_with_gap(values: Sequence[int], k: int, gap: int) -> int:
    """Return the smallest possible largest value over exactly k chosen servers.

    The indices of any two chosen servers must differ by at least gap.
    Raise ValueError if the input is invalid or k servers cannot be chosen.
    """
    if not _is_int(gap) or gap < 1:
        raise ValueError("gap must be an integer of at least 1")
    n = len(values)
    # Indices 0, gap, 2 * gap, ... are the tightest packing.
    _validate(values, k, (n + gap - 1) // gap)
    return _smallest_limit(
        values, lambda limit: _can_choose(values, k, limit, gap, 0, n)
    )


def min_largest_value_on_ring(values: Sequence[int], k: int) -> int:
    """Return the smallest possible largest value over exactly k chosen servers.

    Neighbors cannot both be chosen, and the last server neighbors server 0.
    A single server is not its own neighbor.
    Raise ValueError if the input is invalid or k servers cannot be chosen.
    """
    n = len(values)
    _validate(values, k, 1 if n == 1 else n // 2)
    if n == 1:
        return values[0]
    # A valid choice leaves out server 0 or server n - 1, so try both rows.
    return _smallest_limit(
        values,
        lambda limit: _can_choose(values, k, limit, 2, 0, n - 1)
        or _can_choose(values, k, limit, 2, 1, n),
    )


def min_largest_for_every_k(values: Sequence[int]) -> list[int]:
    """Return the min_largest_value answers for k = 1, 2, ..., (n + 1) // 2.

    Raise ValueError if values is empty or holds a non-integer.
    """
    n = len(values)
    _validate(values, 1, n)  # k = 1 fits exactly when the list is nonempty

    # Switch servers on from the smallest value to the largest. A run of
    # length m of switched-on servers can hold (m + 1) // 2 chosen ones.
    # run_length is kept correct at both ends of every run.
    run_length = [0] * (n + 2)  # shifted by 1, with a zero at each side
    answers: list[int] = []
    capacity = 0
    for index in sorted(range(n), key=values.__getitem__):
        spot = index + 1
        left, right = run_length[spot - 1], run_length[spot + 1]
        merged = left + 1 + right
        run_length[spot] = merged  # also marks the server as switched on
        run_length[spot - left] = run_length[spot + right] = merged
        capacity += (merged + 1) // 2 - (left + 1) // 2 - (right + 1) // 2
        if capacity > len(answers):  # capacity grows by 0 or 1 each time
            answers.append(values[index])
    return answers
