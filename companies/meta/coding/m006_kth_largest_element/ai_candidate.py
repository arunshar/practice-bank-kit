"""K-th largest element: quickselect, heap, streaming and worst-case linear versions.

Positions count from 1, and equal values take separate positions unless a
function says otherwise.
"""
from __future__ import annotations

import heapq
import random
from typing import Iterable, List, Optional, Sequence

_SMALL = 10
_GROUP = 5


def _validate(k: int, size: Optional[int] = None) -> None:
    """Raise ValueError unless k is a plain int in 1..size (no upper bound without size)."""
    if type(k) is not int:
        raise ValueError(f"k must be an integer, got {k!r}")
    if k < 1 or (size is not None and k > size):
        raise ValueError(f"k is out of range: {k}")


def kth_largest(nums: Sequence[int], k: int) -> int:
    """Return the k-th largest value of nums without changing nums.

    Expected time O(n), extra memory O(n) for the working copy.
    """
    return kth_largest_in_place(list(nums), k)


def kth_largest_in_place(nums: List[int], k: int) -> int:
    """Return the k-th largest value with quickselect, reordering nums as it goes.

    Uses a random pivot and a three-way partition in descending order.
    Expected time O(n), extra memory O(1).
    """
    _validate(k, len(nums))
    target = k - 1
    left, right = 0, len(nums) - 1
    while left < right:
        pivot = nums[random.randint(left, right)]
        high, i, low = left, left, right
        while i <= low:
            if nums[i] > pivot:
                nums[high], nums[i] = nums[i], nums[high]
                high += 1
                i += 1
            elif nums[i] < pivot:
                nums[low], nums[i] = nums[i], nums[low]
                low -= 1
            else:
                i += 1
        if target < high:
            right = high - 1
        elif target > low:
            left = low + 1
        else:
            return pivot
    return nums[target]


def kth_largest_one_pass(values: Iterable[int], k: int) -> int:
    """Return the k-th largest value of an iterable that can be read only once.

    Keeps a min-heap of the k largest values. Time O(n log k), memory O(k).
    """
    _validate(k)
    heap: List[int] = []
    for value in values:
        if len(heap) < k:
            heapq.heappush(heap, value)
        elif value > heap[0]:
            heapq.heapreplace(heap, value)
    _validate(k, len(heap))
    return heap[0]


def kth_smallest(nums: Sequence[int], k: int) -> int:
    """Return the k-th smallest value of nums without changing nums.

    Position k from the bottom is position n - k + 1 from the top.
    """
    _validate(k, len(nums))
    return kth_largest(nums, len(nums) - k + 1)


def kth_largest_distinct(nums: Sequence[int], k: int) -> int:
    """Return the k-th largest value of nums, counting each different value once.

    Collects the different values, then runs quickselect on them.
    Expected time O(n), extra memory O(n).
    """
    unique: List[int] = []
    for value in nums:
        if value not in unique:
            unique.append(value)
    return kth_largest_in_place(unique, k)


def _median_of_medians(values: List[int]) -> int:
    """Return a pivot that is guaranteed to be near the middle of values."""
    medians = []
    for start in range(0, len(values), _GROUP):
        group = sorted(values[start:start + _GROUP])
        medians.append(group[len(group) // 2])
    return _select(medians, len(medians) // 2)


def _select(values: List[int], target: int) -> int:
    """Return the value at index target of values in descending order."""
    while len(values) > _SMALL:
        pivot = _median_of_medians(values)
        larger = [value for value in values if value > pivot]
        smaller = [value for value in values if value < pivot]
        if target < len(larger):
            values = larger
        elif target == len(larger):
            return pivot
        else:
            target -= len(larger) + 1
            values = smaller
    return sorted(values, reverse=True)[target]


def kth_largest_guaranteed(nums: Sequence[int], k: int) -> int:
    """Return the k-th largest value in worst-case O(n) time, without changing nums.

    Selects with median-of-medians pivots, so the running time does not depend
    on luck or on the input order.
    """
    _validate(k, len(nums))
    return _select(list(nums), k - 1)


class KthLargestStream:
    """Report the k-th largest value seen so far as values arrive one at a time.

    Keeps only the k largest values, with the smallest of them at the root of a
    min-heap. Each add takes O(log k) time.
    """

    def __init__(self, k: int, initial: Iterable[int] = ()) -> None:
        _validate(k)
        self._k = k
        self._heap: List[int] = heapq.nlargest(k, initial)

    def add(self, value: int) -> Optional[int]:
        """Record value and return the k-th largest so far, or None if there are fewer than k."""
        if len(self._heap) < self._k:
            heapq.heappush(self._heap, value)
        elif value > self._heap[0]:
            heapq.heapreplace(self._heap, value)
        return self._heap[0] if len(self._heap) == self._k else None
