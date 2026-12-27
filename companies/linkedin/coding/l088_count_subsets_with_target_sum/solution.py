"""Count the subsets of a list that add up to a target."""

from __future__ import annotations

from collections import Counter
from typing import Sequence


def _check(arr: Sequence[int], target: int, allow_negative: bool = False) -> None:
    """Raise ValueError unless arr and target follow the input rules."""
    if isinstance(target, bool) or not isinstance(target, int):
        raise ValueError("target must be an integer")
    for value in arr:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("every element must be an integer")
        if value < 0 and not allow_negative:
            raise ValueError("every element must be non-negative")


def count_subsets_with_sum(arr: Sequence[int], target: int) -> int:
    """Return how many subsets of arr add up to exactly target.

    Subsets are chosen by position, so equal values at different positions
    make different subsets. The empty subset has sum 0. A negative target
    returns 0. Raise ValueError for a non-integer or for a negative element.
    """
    _check(arr, target)
    total = sum(arr)
    if target < 0 or target > total:
        return 0  # This also avoids a large table for a hopeless target.

    # ways[s] counts the subsets of the items seen so far that have sum s.
    ways = [0] * (target + 1)
    ways[0] = 1
    for value in arr:
        # Go downward, so ways[s - value] still describes the state before
        # this item. A value of 0 doubles every entry, which is correct.
        for s in range(target, value - 1, -1):
            ways[s] += ways[s - value]
    return ways[target]


def count_subsets_with_sum_modulo(arr: Sequence[int], target: int, modulus: int) -> int:
    """Return the number of subsets with sum target, reduced modulo modulus.

    The counting rules are those of count_subsets_with_sum. The result is in
    the range 0 to modulus - 1. Raise ValueError for a non-integer, for a
    negative element or for a modulus that is not a positive integer.
    """
    _check(arr, target)
    if isinstance(modulus, bool) or not isinstance(modulus, int) or modulus < 1:
        raise ValueError("modulus must be a positive integer")
    if target < 0 or target > sum(arr):
        return 0
    ways = [0] * (target + 1)
    ways[0] = 1 % modulus
    for value in arr:
        for s in range(target, value - 1, -1):
            ways[s] = (ways[s] + ways[s - value]) % modulus
    return ways[target]


def count_distinct_subsets_with_sum(arr: Sequence[int], target: int) -> int:
    """Return how many different collections of values add up to target.

    Two subsets are the same when they hold each value the same number of
    times. A negative target returns 0. Raise ValueError for a non-integer
    or for a negative element.
    """
    _check(arr, target)
    if target < 0 or target > sum(arr):
        return 0
    ways = [0] * (target + 1)
    ways[0] = 1
    for value, copies in Counter(arr).items():
        if value == 0:
            # A collection may hold 0, 1, ..., copies zeros.
            ways = [w * (copies + 1) for w in ways]
            continue
        # new[s] = ways[s] + ways[s - value] + ... + ways[s - copies * value].
        # Each entry follows from the one `value` below it: add the term that
        # enters the window and remove the term that leaves it.
        new = ways.copy()
        span = (copies + 1) * value
        for s in range(value, target + 1):
            new[s] += new[s - value]
            if s >= span:
                new[s] -= ways[s - span]
        ways = new
    return ways[target]


def count_sign_assignments(arr: Sequence[int], target: int) -> int:
    """Return how many ways signs on the elements give the total target.

    Every element gets a plus or a minus sign, by position. So +0 and -0 are
    two different ways. The target may be negative. Raise ValueError for a
    non-integer or for a negative element.
    """
    _check(arr, target)
    total = sum(arr)
    # If P is the sum of the plus group, then P - (total - P) = target.
    doubled = total + target
    if doubled < 0 or doubled % 2:
        return 0
    return count_subsets_with_sum(arr, doubled // 2)


def count_subsets_any_integers(arr: Sequence[int], target: int) -> int:
    """Return how many subsets of arr add up to exactly target.

    Elements and target may be negative or very large. Subsets are chosen by
    position, and the empty subset has sum 0. Raise ValueError for a
    non-integer.
    """
    _check(arr, target, allow_negative=True)

    def sum_counts(part: Sequence[int]) -> Counter[int]:
        counts: Counter[int] = Counter({0: 1})
        for value in part:
            shifted = [(s + value, c) for s, c in counts.items()]
            for s, c in shifted:
                counts[s] += c
        return counts

    middle = len(arr) // 2
    left, right = sum_counts(arr[:middle]), sum_counts(arr[middle:])
    return sum(count * right.get(target - s, 0) for s, count in left.items())
