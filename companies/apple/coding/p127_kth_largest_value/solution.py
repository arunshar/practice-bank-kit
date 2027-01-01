"""p127: Kth largest value in an unsorted array."""

from __future__ import annotations

import heapq
import random
from typing import Iterable, Sequence


def _is_int(value: object) -> bool:
    """True for a real integer. bool is a subclass of int, so exclude it."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_value(value: object) -> None:
    if not _is_int(value):
        raise ValueError(f"every value must be an integer, got {value!r}")


def _check_position(k: object) -> None:
    if not _is_int(k) or k < 1:
        raise ValueError(f"k must be a positive integer, got {k!r}")


def _check_list(nums: Sequence[int], k: int) -> None:
    _check_position(k)
    if k > len(nums):
        raise ValueError(f"k = {k} is larger than the list length {len(nums)}")
    for value in nums:
        _check_value(value)


def kth_largest(nums: Sequence[int], k: int) -> int:
    """Return the value at position k (from 1) of nums ordered from largest to smallest.

    Equal values fill separate positions, and nums is not changed.
    Raise ValueError for a k outside 1..len(nums) or a value that is not an integer.
    """
    _check_list(nums, k)
    # Quickselect with a random pivot and a three-way partition, on a copy.
    items = list(nums)
    target = k - 1  # index of the answer in descending order
    left, right = 0, len(items) - 1

    # Invariant: the answer is in items[left..right], everything before left is
    # larger than that window, and everything after right is smaller.
    while True:
        pivot = items[random.randint(left, right)]
        # Descending layout: [ > pivot | == pivot | not seen yet | < pivot ]
        larger_end, scan, smaller_start = left, left, right
        while scan <= smaller_start:
            value = items[scan]
            if value > pivot:
                items[scan], items[larger_end] = items[larger_end], value
                larger_end += 1
                scan += 1
            elif value < pivot:
                # The swapped-in item has not been seen, so scan stays put.
                items[scan], items[smaller_start] = items[smaller_start], value
                smaller_start -= 1
            else:
                scan += 1

        # items[larger_end..smaller_start] now holds every copy of the pivot.
        if target < larger_end:
            right = larger_end - 1
        elif target > smaller_start:
            left = smaller_start + 1
        else:
            return pivot


def kth_largest_from_stream(values: Iterable[int], k: int) -> int:
    """Return the k-th largest of values, which may be readable only once.

    Equal values fill separate positions. Keep only about k values in memory.
    Raise ValueError for a bad k, a value that is not an integer, or fewer than k values.
    """
    _check_position(k)
    # A min-heap holds the k largest values so far, and its root is the smallest of them.
    kept: list[int] = []
    for value in values:
        _check_value(value)
        if len(kept) < k:
            heapq.heappush(kept, value)
        elif value > kept[0]:
            heapq.heapreplace(kept, value)
    if len(kept) < k:
        raise ValueError(f"k = {k} but only {len(kept)} values arrived")
    return kept[0]


def kth_largest_in_range(nums: Sequence[int], k: int, low: int, high: int) -> int:
    """Return the k-th largest of nums, whose values all lie in low..high inclusive.

    Equal values fill separate positions, and nums is not changed.
    Raise ValueError for a bad k, a bad range, or a value outside the range.
    """
    _check_list(nums, k)
    if not _is_int(low) or not _is_int(high) or low > high:
        raise ValueError(f"bad range: low = {low!r}, high = {high!r}")
    counts = [0] * (high - low + 1)
    for value in nums:
        # Without this check a value below low would index from the end of counts.
        if not low <= value <= high:
            raise ValueError(f"{value} is outside {low}..{high}")
        counts[value - low] += 1

    remaining = k
    for offset in range(high - low, -1, -1):
        remaining -= counts[offset]
        if remaining <= 0:
            return low + offset
    raise AssertionError("unreachable, because k <= len(nums)")


def _select_descending(items: list[int], k: int) -> int:
    """Median of medians. The recursion depth is about log base 5 of len(items)."""
    while len(items) > 5:
        medians = []
        for start in range(0, len(items), 5):
            group = sorted(items[start:start + 5])
            medians.append(group[len(group) // 2])
        pivot = _select_descending(medians, (len(medians) + 1) // 2)

        larger = [value for value in items if value > pivot]
        if k <= len(larger):
            items = larger
            continue
        smaller = [value for value in items if value < pivot]
        not_smaller = len(items) - len(smaller)
        if k <= not_smaller:
            return pivot
        k -= not_smaller
        items = smaller
    return sorted(items, reverse=True)[k - 1]


def kth_largest_guaranteed(nums: Sequence[int], k: int) -> int:
    """Return the same value as kth_largest, in linear time on every input.

    nums is not changed. Raise ValueError in the same cases as kth_largest.
    """
    _check_list(nums, k)
    return _select_descending(list(nums), k)


def kth_largest_distinct(nums: Sequence[int], k: int) -> int:
    """Return the k-th largest of the different values in nums, so copies count once.

    nums is not changed. Raise ValueError for a value that is not an integer, or when
    k is not between 1 and the number of different values.
    """
    _check_position(k)
    # Check before building the set, because True and 1 are equal set members.
    for value in nums:
        _check_value(value)
    return kth_largest(list(set(nums)), k)
