"""g052: Median of Two Sorted Arrays (LC 4) and the many-array follow-up.

Public API:
    find_median_sorted_arrays(a, b)   -> float, O(log min(m, n))
    kth_smallest_two(a, b, k)         -> number, O(log min(m, n))
    median_k_sorted_heap(arrays)      -> float, O((N/2) log k) with a min-heap
    median_k_sorted_value_search(arrays) -> float, O(k log L log V) for integers
    MedianFinder                      -> LC 295 streaming two-heap, for contrast
"""

from __future__ import annotations

import heapq
from bisect import bisect_right
from typing import List, Sequence, Union

Number = Union[int, float]

_NEG_INF = float("-inf")
_POS_INF = float("inf")


def find_median_sorted_arrays(a: Sequence[Number], b: Sequence[Number]) -> float:
    """Return the median of the union of two sorted arrays.

    The method binary searches for a cut in the shorter array. A cut at i in
    `a` and at j in `b` splits the union into a left half and a right half.
    The cut is correct when every left element is at most every right
    element, which reduces to a[i-1] <= b[j] and b[j-1] <= a[i].
    """
    if len(a) > len(b):
        a, b = b, a
    m, n = len(a), len(b)
    total = m + n
    if total == 0:
        raise ValueError("median of an empty collection is undefined")

    # The left half holds (total + 1) // 2 elements, so for an odd total
    # the median is the largest element on the left side.
    half = (total + 1) // 2
    lo, hi = 0, m
    while lo <= hi:
        i = (lo + hi) // 2  # elements taken from a
        j = half - i  # elements taken from b
        a_left = a[i - 1] if i > 0 else _NEG_INF
        a_right = a[i] if i < m else _POS_INF
        b_left = b[j - 1] if j > 0 else _NEG_INF
        b_right = b[j] if j < n else _POS_INF

        if a_left > b_right:
            hi = i - 1  # took too many from a
        elif b_left > a_right:
            lo = i + 1  # took too few from a
        else:
            left_max = max(a_left, b_left)
            if total % 2 == 1:
                return float(left_max)
            right_min = min(a_right, b_right)
            return (left_max + right_min) / 2.0
    # Unreachable when both inputs are sorted.
    raise ValueError("inputs must be sorted in non-decreasing order")


def kth_smallest_two(a: Sequence[Number], b: Sequence[Number], k: int) -> Number:
    """Return the k-th smallest element (1-indexed) of two sorted arrays.

    The same cut idea applies, but the left half has exactly k elements.
    """
    if len(a) > len(b):
        a, b = b, a
    m, n = len(a), len(b)
    if not 1 <= k <= m + n:
        raise ValueError("k must satisfy 1 <= k <= len(a) + len(b)")

    # i must leave j = k - i inside [0, n].
    lo, hi = max(0, k - n), min(k, m)
    while lo <= hi:
        i = (lo + hi) // 2
        j = k - i
        a_left = a[i - 1] if i > 0 else _NEG_INF
        a_right = a[i] if i < m else _POS_INF
        b_left = b[j - 1] if j > 0 else _NEG_INF
        b_right = b[j] if j < n else _POS_INF
        if a_left > b_right:
            hi = i - 1
        elif b_left > a_right:
            lo = i + 1
        else:
            return max(a_left, b_left)
    raise ValueError("inputs must be sorted in non-decreasing order")


def _middle_ranks(total: int) -> List[int]:
    """Return the 1-indexed ranks whose average is the median."""
    if total == 0:
        raise ValueError("median of an empty collection is undefined")
    if total % 2 == 1:
        return [total // 2 + 1]
    return [total // 2, total // 2 + 1]


def median_k_sorted_heap(arrays: Sequence[Sequence[Number]]) -> float:
    """Median of k sorted arrays by a lazy k-way merge with a min-heap.

    The heap holds one frontier element per array, so each pop costs
    O(log k). The merge stops after about N/2 pops.
    """
    total = sum(len(arr) for arr in arrays)
    ranks = _middle_ranks(total)
    heap = [(arr[0], idx, 0) for idx, arr in enumerate(arrays) if arr]
    heapq.heapify(heap)

    picked: List[Number] = []
    count = 0
    while heap and len(picked) < len(ranks):
        value, idx, pos = heapq.heappop(heap)
        count += 1
        if count in ranks:
            picked.append(value)
        if pos + 1 < len(arrays[idx]):
            heapq.heappush(heap, (arrays[idx][pos + 1], idx, pos + 1))
    return sum(picked) / len(picked)


def _kth_by_value_search(arrays: Sequence[Sequence[int]], k: int) -> int:
    """Smallest integer v with at least k elements <= v (1-indexed k).

    Each count uses bisect on every array, so one probe costs O(k log L).
    """
    nonempty = [arr for arr in arrays if arr]
    lo = min(arr[0] for arr in nonempty)
    hi = max(arr[-1] for arr in nonempty)
    while lo < hi:
        mid = (lo + hi) // 2  # floor division also works for negatives
        count = sum(bisect_right(arr, mid) for arr in nonempty)
        if count >= k:
            hi = mid
        else:
            lo = mid + 1
    return lo


def median_k_sorted_value_search(arrays: Sequence[Sequence[int]]) -> float:
    """Median of k sorted integer arrays by binary search on the answer.

    The answer value lies in [global min, global max]. For a candidate v,
    the number of elements <= v is monotone in v, so binary search finds
    the smallest v whose count reaches the target rank. Time is
    O(k log L log V), where L is the longest array and V is the value range.
    """
    total = sum(len(arr) for arr in arrays)
    ranks = _middle_ranks(total)
    values = [_kth_by_value_search(arrays, r) for r in ranks]
    return sum(values) / len(values)


class MedianFinder:
    """LC 295 streaming median with two heaps, kept only for contrast.

    Use it when numbers arrive one at a time and no order is known in
    advance. Each add is O(log N) and each query is O(1).
    """

    def __init__(self) -> None:
        self._low: List[Number] = []  # max-heap stored as negated values
        self._high: List[Number] = []  # min-heap

    def add_num(self, num: Number) -> None:
        heapq.heappush(self._low, -num)
        heapq.heappush(self._high, -heapq.heappop(self._low))
        if len(self._high) > len(self._low):
            heapq.heappush(self._low, -heapq.heappop(self._high))

    def find_median(self) -> float:
        if not self._low:
            raise ValueError("median of an empty collection is undefined")
        if len(self._low) > len(self._high):
            return float(-self._low[0])
        return (-self._low[0] + self._high[0]) / 2.0
