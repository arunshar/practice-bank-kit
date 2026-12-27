"""s041: Delete and earn, with two practice variants."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence


def _count_values(nums: Sequence[int]) -> Counter[int]:
    """Count each value. Raise ValueError unless all are integers >= 1."""
    for index, value in enumerate(nums):
        # bool is a subclass of int, so it needs its own test.
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"value at index {index} is not an integer")
        if value < 1:
            raise ValueError(f"value at index {index} is below 1")
    return Counter(nums)


def max_points(nums: Sequence[int]) -> int:
    """Return the largest total score of the game.

    Picking an element of value v scores v, removes that element, and deletes
    every remaining element of value v - 1 or v + 1. An empty list gives 0.
    Raise ValueError if a value is not an integer or is below 1.
    """
    counts = _count_values(nums)
    total = 0
    for start in counts:
        if start - 1 in counts:
            continue  # start is not the smallest value of its run
        # Walk the run start, start + 1, ... until a value is missing.
        take = 0  # best score of the run so far if the last value is picked
        skip = 0  # best score of the run so far if the last value is not picked
        value = start
        while value in counts:
            take, skip = skip + value * counts[value], max(take, skip)
            value += 1
        # Different runs never delete from each other, so their scores add.
        total += max(take, skip)
    return total


def _best_prefixes(
    counts: Counter[int], reach: int
) -> tuple[list[int], list[int], list[int]]:
    """Solve every prefix of the sorted distinct values.

    Return (values, best, allowed). best[k] is the best score with the k
    smallest values. allowed[k] is how many of the smallest values can still be
    used together with the value at position k.
    """
    values = sorted(counts)
    best = [0] * (len(values) + 1)
    allowed: list[int] = []
    free = 0  # values[:free] are all more than reach below the current value
    for k, value in enumerate(values):
        while value - values[free] > reach:
            free += 1
        allowed.append(free)
        best[k + 1] = max(best[k], best[free] + value * counts[value])
    return values, best, allowed


def choose_values(nums: Sequence[int]) -> list[int]:
    """Return the distinct values picked in one best game, in increasing order.

    If several games reach the largest total score, any of them is accepted. An
    empty list gives an empty list.
    Raise ValueError if a value is not an integer or is below 1.
    """
    values, best, allowed = _best_prefixes(_count_values(nums), 1)
    chosen: list[int] = []
    k = len(values)
    while k > 0:
        if best[k] == best[k - 1]:
            k -= 1  # the best score does not need this value
        else:
            chosen.append(values[k - 1])
            k = allowed[k - 1]
    chosen.reverse()
    return chosen


def max_points_with_reach(nums: Sequence[int], reach: int) -> int:
    """Return the largest total score when a pick deletes more values.

    Picking an element of value v scores v, removes that element, and deletes
    every remaining element whose value differs from v by 1 up to reach,
    inclusive. A reach of 0 deletes nothing extra. An empty list gives 0.
    Raise ValueError if a value is not an integer or is below 1, or if reach is
    not an integer or is negative.
    """
    if isinstance(reach, bool) or not isinstance(reach, int) or reach < 0:
        raise ValueError("reach must be an integer of at least 0")
    _, best, _ = _best_prefixes(_count_values(nums), reach)
    return best[-1]
