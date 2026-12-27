"""Subset sum: decide whether a target is reachable, then list the subsets."""

from __future__ import annotations

from typing import Iterator, Optional, Sequence


def _check(arr: Sequence[int], target: int, allow_negative: bool = False) -> None:
    """Raise ValueError unless arr and target follow the input rules."""
    if isinstance(target, bool) or not isinstance(target, int):
        raise ValueError("target must be an integer")
    for value in arr:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("every element must be an integer")
        if value < 0 and not allow_negative:
            raise ValueError("every element must be non-negative")


def has_subset_sum(arr: Sequence[int], target: int) -> bool:
    """Return True if some subset of arr adds up to exactly target.

    The empty subset has sum 0. A negative target returns False.
    Raise ValueError for a non-integer or for a negative element.
    """
    _check(arr, target)
    if target < 0 or target > sum(arr):
        return False  # This also avoids a large table for a hopeless target.

    # reachable[s] is 1 when the items seen so far have a subset with sum s.
    reachable = bytearray(target + 1)
    reachable[0] = 1
    for value in arr:
        # Go downward, so reachable[s - value] still describes the state
        # before this item. Going upward could use the same item twice.
        for s in range(target, value - 1, -1):
            if reachable[s - value]:
                reachable[s] = 1
        if reachable[target]:
            return True
    return bool(reachable[target])


def all_subsets_with_sum(arr: Sequence[int], target: int) -> list[list[int]]:
    """Return every subset of arr that adds up to target, in any order.

    Equal values at different positions make different subsets. Each subset
    is a list of values in array order. A negative target returns [].
    Raise ValueError for a non-integer or for a negative element.
    """
    _check(arr, target)
    results: list[list[int]] = []
    chosen: list[int] = []

    def extend(start: int, remaining: int) -> None:
        # Each call stands for exactly one subset: the current `chosen`.
        if remaining == 0:
            results.append(chosen.copy())
            # Do not return here, because later zeros give more answers.
        for i in range(start, len(arr)):
            if arr[i] <= remaining:  # Safe because no value is negative.
                chosen.append(arr[i])
                extend(i + 1, remaining - arr[i])
                chosen.pop()

    if target >= 0:
        extend(0, target)
    return results


def distinct_subsets_with_sum(arr: Sequence[int], target: int) -> list[list[int]]:
    """Return each combination of values that adds up to target exactly once.

    The combinations may come in any order. The values inside each one are in
    non-decreasing order. A negative target returns [].
    Raise ValueError for a non-integer or for a negative element.
    """
    _check(arr, target)
    values = sorted(arr)
    results: list[list[int]] = []
    chosen: list[int] = []

    def extend(start: int, remaining: int) -> None:
        if remaining == 0:
            results.append(chosen.copy())
        for i in range(start, len(values)):
            if values[i] > remaining:
                break  # The values are sorted, so all later ones are too big.
            if i > start and values[i] == values[i - 1]:
                continue  # This value was already tried at this position.
            chosen.append(values[i])
            extend(i + 1, remaining - values[i])
            chosen.pop()

    if target >= 0:
        extend(0, target)
    return results


def find_one_subset(arr: Sequence[int], target: int) -> Optional[list[int]]:
    """Return one subset that adds up to target, or None if there is none.

    The values are in array order. Target 0 returns [].
    Raise ValueError for a non-integer or for a negative element.
    """
    _check(arr, target)
    if target < 0 or target > sum(arr):
        return None

    # first_item[s] is the index of the item that first made s reachable.
    unreached = -1
    first_item = [unreached] * (target + 1)
    for i, value in enumerate(arr):
        for s in range(target, value, -1):
            if first_item[s] == unreached and first_item[s - value] != unreached:
                first_item[s] = i
        # Sum 0 needs no item, so s == value is handled on its own.
        if 0 < value <= target and first_item[value] == unreached:
            first_item[value] = i

    if target > 0 and first_item[target] == unreached:
        return None
    subset: list[int] = []
    s = target
    while s > 0:
        # s - value was reachable before this item, so its own index is
        # smaller. The indices strictly decrease, and no item repeats.
        value = arr[first_item[s]]
        subset.append(value)
        s -= value
    subset.reverse()
    return subset


def count_subsets_with_sum(arr: Sequence[int], target: int) -> int:
    """Return how many subsets add up to target.

    Equal values at different positions make different subsets. A negative
    target returns 0. Raise ValueError for a non-integer or for a negative
    element.
    """
    _check(arr, target)
    if target < 0 or target > sum(arr):
        return 0
    ways = [0] * (target + 1)
    ways[0] = 1
    for value in arr:
        for s in range(target, value - 1, -1):
            ways[s] += ways[s - value]  # A zero doubles every entry.
    return ways[target]


def iter_subsets_with_sum(arr: Sequence[int], target: int) -> Iterator[list[int]]:
    """Yield every subset that adds up to target, one at a time, in any order.

    The subsets are the same ones that all_subsets_with_sum returns.
    Raise ValueError at the call for a non-integer or for a negative element.
    """
    _check(arr, target)
    return _generate(list(arr), target)


def _generate(arr: list[int], target: int) -> Iterator[list[int]]:
    n = len(arr)
    if target < 0 or target > sum(arr):
        return

    # can_finish[i][s] is 1 when arr[i:] has a subset with sum s.
    can_finish = [bytearray(target + 1) for _ in range(n + 1)]
    can_finish[n][0] = 1
    for i in range(n - 1, -1, -1):
        row = can_finish[i]
        row[:] = can_finish[i + 1]
        for s in range(arr[i], target + 1):
            if can_finish[i + 1][s - arr[i]]:
                row[s] = 1
    if not can_finish[0][target]:
        return

    # A state is (next index, sum still needed, chosen length before it, the
    # index picked to get here or -1). Only states that can finish are pushed.
    chosen: list[int] = []
    stack = [(0, target, 0, -1)]
    while stack:
        i, remaining, length, picked = stack.pop()
        del chosen[length:]
        if picked >= 0:
            chosen.append(arr[picked])
        if i == n:
            yield chosen.copy()
            continue
        below = can_finish[i + 1]
        if below[remaining]:
            stack.append((i + 1, remaining, len(chosen), -1))
        if arr[i] <= remaining and below[remaining - arr[i]]:
            stack.append((i + 1, remaining - arr[i], len(chosen), i))


def has_subset_sum_any_integers(arr: Sequence[int], target: int) -> bool:
    """Return True if some subset of arr adds up to exactly target.

    Elements and target may be negative or very large. The empty subset has
    sum 0. Raise ValueError for a non-integer.
    """
    _check(arr, target, allow_negative=True)

    def sums(part: Sequence[int]) -> set[int]:
        found = {0}
        for value in part:
            found |= {s + value for s in found}
        return found

    middle = len(arr) // 2
    left, right = sums(arr[:middle]), sums(arr[middle:])
    return any(target - s in right for s in left)
