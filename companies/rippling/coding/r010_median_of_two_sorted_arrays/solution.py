"""r010: median of two sorted lists.

No function changes its input. Each input list must be in non-decreasing order.
The code trusts the caller and does not check this.
"""
from __future__ import annotations

from bisect import bisect_right
from typing import Sequence


def find_median_sorted_arrays(nums1: Sequence[int], nums2: Sequence[int]) -> float:
    """Return the median of both lists together as a float.

    For an even total, return the average of the two middle values, without
    rounding it to a whole number. The values must be numbers.
    Raise ValueError when both lists are empty.
    """
    # Time O(log(min(m, n))), extra space O(1).
    # a is the shorter list, so the search range is small and j below is a legal index.
    a, b = (nums1, nums2) if len(nums1) <= len(nums2) else (nums2, nums1)
    m, n = len(a), len(b)
    total = m + n
    if total == 0:
        raise ValueError("the median of zero values is not defined")

    # The left side holds half of the values, plus the middle one when total is odd.
    half = (total + 1) // 2

    # Take i values from a and j = half - i values from b for the left side.
    # Find the smallest i in [0, m] with i == m or a[i] >= b[j - 1].
    lo, hi = 0, m
    while lo < hi:
        i = (lo + hi) // 2
        # Here i < m <= half <= n, so 0 <= half - i - 1 < n and both reads are legal.
        if a[i] < b[half - i - 1]:
            lo = i + 1  # a[i] belongs to the left side, so take more from a.
        else:
            hi = i
    i, j = lo, half - lo

    # The largest value on the left is next to the cut in one of the two lists.
    if i == 0:
        left_max = b[j - 1]
    elif j == 0:
        left_max = a[i - 1]
    else:
        left_max = max(a[i - 1], b[j - 1])
    if total % 2 == 1:
        return float(left_max)

    # The total is even, so the smallest value on the right is the other middle value.
    if i == m:
        right_min = b[j]
    elif j == n:
        right_min = a[i]
    else:
        right_min = min(a[i], b[j])
    return (left_max + right_min) / 2


def kth_smallest_of_two(nums1: Sequence[int], nums2: Sequence[int], k: int) -> int:
    """Return the k-th smallest value of both lists, where k starts at 1.

    Raise ValueError when k is below 1 or above the number of values.
    """
    # Time O(log(min(m, n, k))), extra space O(1).
    a, b = (nums1, nums2) if len(nums1) <= len(nums2) else (nums2, nums1)
    m, n = len(a), len(b)
    if not 1 <= k <= m + n:
        raise ValueError(f"k must be between 1 and {m + n}, got {k}")

    # The left side holds exactly k values: i from a and k - i from b.
    # Neither list can give more values than it has, and this limits i on both ends.
    lo, hi = max(0, k - n), min(k, m)
    while lo < hi:
        i = (lo + hi) // 2
        if a[i] < b[k - i - 1]:
            lo = i + 1
        else:
            hi = i
    i, j = lo, k - lo
    if i == 0:
        return b[j - 1]
    if j == 0:
        return a[i - 1]
    return max(a[i - 1], b[j - 1])


def median_of_many(lists: Sequence[Sequence[int]]) -> float:
    """Return the median of all the lists together as a float.

    Each list holds integers. Empty lists are allowed.
    Raise ValueError when there are no values at all.
    """
    # With q lists (empty ones count too), longest length L, and R = max value - min value + 1,
    # the time is O(q log L log R). The extra space is O(q).
    filled = [values for values in lists if len(values) > 0]
    total = sum(len(values) for values in filled)
    if total == 0:
        raise ValueError("the median of zero values is not defined")
    smallest = min(values[0] for values in filled)
    largest = max(values[-1] for values in filled)

    def kth(k: int) -> int:
        """Return the smallest v such that at least k values are <= v."""
        lo, hi = smallest, largest
        while lo < hi:
            mid = (lo + hi) // 2  # Floor division keeps lo <= mid < hi below zero too.
            if sum(bisect_right(values, mid) for values in filled) >= k:
                hi = mid
            else:
                lo = mid + 1
        return lo

    lower = kth((total + 1) // 2)
    if total % 2 == 1:
        return float(lower)
    return (lower + kth(total // 2 + 1)) / 2
