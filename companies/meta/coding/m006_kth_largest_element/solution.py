"""Reference solution for m006: k-th largest element of an unsorted array."""
from __future__ import annotations

import heapq
import random
from typing import Iterable, List, Optional, Sequence


def _check_k(k: int, size: Optional[int] = None) -> None:
    """Raise ValueError unless k is a plain int with 1 <= k (<= size, when given)."""
    if isinstance(k, bool) or not isinstance(k, int):
        raise ValueError("k must be an integer")
    if k < 1:
        raise ValueError("k must be at least 1")
    if size is not None and k > size:
        raise ValueError("k is larger than the number of values")


def kth_largest(nums: Sequence[int], k: int) -> int:
    """Return the value at position k (from 1) of nums ordered from largest to smallest.

    Equal values take separate positions. nums stays unchanged.
    Raise ValueError when k is not an integer from 1 to len(nums).
    """
    return kth_largest_in_place(list(nums), k)


def kth_largest_in_place(nums: List[int], k: int) -> int:
    """Return the same result as kth_largest. This version may reorder nums.

    Afterward nums holds the same values with the same counts.
    Raise ValueError, and leave nums as it was, when k is not an integer
    from 1 to len(nums).
    """
    _check_k(k, len(nums))
    target = k - 1  # index of the answer in descending order
    lo, hi = 0, len(nums) - 1
    # Invariant: everything left of lo is larger than everything in [lo, hi],
    # everything right of hi is smaller, and lo <= target <= hi.
    while True:
        pivot = nums[random.randint(lo, hi)]
        # Three-way partition of [lo, hi]:
        #   [lo, first_equal) > pivot, [first_equal, scan) == pivot,
        #   [scan, last_equal] not read yet, (last_equal, hi] < pivot.
        first_equal, scan, last_equal = lo, lo, hi
        while scan <= last_equal:
            value = nums[scan]
            if value > pivot:
                nums[scan], nums[first_equal] = nums[first_equal], value
                first_equal += 1
                scan += 1
            elif value < pivot:
                # The value swapped in is unread, so scan stays where it is.
                nums[scan], nums[last_equal] = nums[last_equal], value
                last_equal -= 1
            else:
                scan += 1
        if target < first_equal:
            hi = first_equal - 1
        elif target > last_equal:
            lo = last_equal + 1
        else:
            return pivot


def kth_largest_one_pass(values: Iterable[int], k: int) -> int:
    """Return the same result as kth_largest for any iterable of integers.

    values may be a generator, so it can be read only once.
    Raise ValueError when k is not an integer from 1 to the number of values.
    """
    _check_k(k)
    best: List[int] = []  # min-heap with the k largest values so far
    for value in values:
        if len(best) < k:
            heapq.heappush(best, value)
        elif value > best[0]:
            heapq.heapreplace(best, value)
    _check_k(k, len(best))
    return best[0]


def kth_smallest(nums: Sequence[int], k: int) -> int:
    """Return the value at position k (from 1) of nums ordered from smallest to largest.

    Equal values take separate positions. nums stays unchanged.
    Raise ValueError when k is not an integer from 1 to len(nums).
    """
    _check_k(k, len(nums))
    # Position k from the bottom is position n - k + 1 from the top.
    return kth_largest(nums, len(nums) - k + 1)


def kth_largest_distinct(nums: Sequence[int], k: int) -> int:
    """Return the k-th largest value of nums when each different value counts once.

    nums stays unchanged. Raise ValueError when k is not an integer from 1 to
    the number of different values.
    """
    return kth_largest_in_place(list(set(nums)), k)


def _select_descending(values: List[int], target: int) -> int:
    """Value at index target of values in descending order, by median of medians."""
    while len(values) > 10:
        groups = (sorted(values[i:i + 5]) for i in range(0, len(values), 5))
        medians = [group[len(group) // 2] for group in groups]
        # Each nested call sees a fifth of the values, so the depth is logarithmic.
        pivot = _select_descending(medians, len(medians) // 2)
        larger = [value for value in values if value > pivot]
        smaller = [value for value in values if value < pivot]
        equal_count = len(values) - len(larger) - len(smaller)
        if target < len(larger):
            values = larger
        elif target < len(larger) + equal_count:
            return pivot
        else:
            target -= len(larger) + equal_count
            values = smaller
    return sorted(values, reverse=True)[target]


def kth_largest_guaranteed(nums: Sequence[int], k: int) -> int:
    """Return the same result as kth_largest, with the same errors.

    The running time must not depend on luck or on the order of nums.
    nums stays unchanged.
    """
    _check_k(k, len(nums))
    return _select_descending(list(nums), k - 1)


class KthLargestStream:
    """Report the k-th largest of all values seen so far, as new values arrive.

    Equal values take separate positions. initial holds the values seen before
    the first call to add, and it stays unchanged.
    Raise ValueError when k is not an integer that is at least 1.
    """

    def __init__(self, k: int, initial: Iterable[int] = ()) -> None:
        _check_k(k)
        self._k = k
        self._best: List[int] = []  # min-heap with the k largest values so far
        for value in initial:
            self.add(value)

    def add(self, value: int) -> Optional[int]:
        """Record value, then return the k-th largest value seen so far.

        Return None while fewer than k values have been seen.
        """
        if len(self._best) < self._k:
            heapq.heappush(self._best, value)
        elif value > self._best[0]:
            heapq.heapreplace(self._best, value)
        return self._best[0] if len(self._best) == self._k else None
