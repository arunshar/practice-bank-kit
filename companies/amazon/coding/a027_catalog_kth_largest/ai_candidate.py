"""Kth-largest and top-k selection over a product catalog.

Covers the batch rank, a live stream, ranks by frequency and among distinct
values, a product leaderboard, and two low-memory versions.
"""

from __future__ import annotations

import heapq
import random
from collections import Counter
from typing import Any, Callable, Hashable, Iterable, Iterator, List, Optional, Tuple, Union

Number = Union[int, float]


def _validate_k(k: int) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be a positive int")


def _validate_value(value: Number) -> None:
    if value != value:
        raise ValueError("NaN cannot be ranked")


def _validated(values: Iterable[Number]) -> Iterator[Number]:
    """Yield the values one at a time and reject NaN."""
    for value in values:
        _validate_value(value)
        yield value


def kth_largest_baseline(values: Iterable[Number], k: int) -> Number:
    """Return the kth-largest value by sorting. O(n log n) time, O(n) memory."""
    _validate_k(k)
    ordered = sorted(_validated(values), reverse=True)
    if k > len(ordered):
        raise ValueError("k is larger than the number of values")
    return ordered[k - 1]


def kth_largest(values: Iterable[Number], k: int) -> Number:
    """Return the kth-largest value in one pass. O(n log k) time, O(k) memory."""
    _validate_k(k)
    best = heapq.nlargest(k, _validated(values))
    if len(best) < k:
        raise ValueError("k is larger than the number of values")
    return best[-1]


class KthLargestStream:
    """Track the kth-largest value of a stream with a min-heap of size k."""

    def __init__(self, k: int, initial: Iterable[Number] = ()) -> None:
        _validate_k(k)
        self._k = k
        self._heap: List[Number] = []
        for value in initial:
            self.add(value)

    def add(self, value: Number) -> Optional[Number]:
        """Record one value and return the current answer. O(log k) time."""
        _validate_value(value)
        if len(self._heap) < self._k:
            heapq.heappush(self._heap, value)
        elif value > self._heap[0]:
            heapq.heapreplace(self._heap, value)
        return self.current()

    def current(self) -> Optional[Number]:
        """Return the current answer, or None when there is none. O(1) time."""
        return self._heap[0] if self._heap else None


def top_k_frequent(values: Iterable[Hashable], k: int) -> List[Hashable]:
    """Return the k most common distinct values. O(n + u log k) time."""
    _validate_k(k)
    counts = Counter(values)
    if k > len(counts):
        raise ValueError("k is larger than the number of distinct values")
    return heapq.nlargest(k, counts, key=counts.__getitem__)


def kth_largest_distinct(values: Iterable[Number], k: int) -> Number:
    """Return the kth-largest distinct value. O(n log k) time, O(k) memory."""
    _validate_k(k)
    heap: List[Number] = []
    in_heap = set()
    for value in _validated(values):
        if value in in_heap:
            continue
        if len(heap) < k:
            heapq.heappush(heap, value)
            in_heap.add(value)
        elif value > heap[0]:
            in_heap.discard(heapq.heapreplace(heap, value))
            in_heap.add(value)
    if len(heap) < k:
        raise ValueError("k is larger than the number of distinct values")
    return heap[0]


def top_k_products(products: Iterable[Tuple[Any, Number]], k: int) -> List[Any]:
    """Return the IDs of the k best products, best first.

    Products are ordered by falling score, then by rising ID.
    """
    _validate_k(k)
    scores = dict(products)
    for score in scores.values():
        _validate_value(score)
    if k > len(scores):
        raise ValueError("k is larger than the number of products")
    return heapq.nsmallest(k, scores, key=lambda product_id: (-scores[product_id], product_id))


def kth_largest_in_place(values: List[Number], k: int) -> Number:
    """Return the kth-largest value with quickselect, reordering the list.

    O(n) time on average and O(1) extra memory.
    """
    _validate_k(k)
    if k > len(values):
        raise ValueError("k is larger than the number of values")
    for value in values:
        _validate_value(value)

    target = k - 1
    left, right = 0, len(values) - 1
    while True:
        pivot = values[random.randint(left, right)]
        # Three-way partition: larger values, then equal values, then smaller values.
        larger, i, smaller = left, left, right
        while i <= smaller:
            if values[i] > pivot:
                values[i], values[larger] = values[larger], values[i]
                larger += 1
            elif values[i] < pivot:
                values[i], values[smaller] = values[smaller], values[i]
                smaller -= 1
            i += 1
        if target < larger:
            right = larger - 1
        elif target > smaller:
            left = smaller + 1
        else:
            return pivot


def kth_largest_reread(read_values: Callable[[], Iterable[int]], k: int) -> int:
    """Return the kth-largest int by binary search over the value range.

    Each probe makes one pass over the data and keeps only a counter.
    """
    _validate_k(k)
    count = 0
    low = high = 0
    for value in read_values():
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("every value must be an int")
        if count == 0:
            low = high = value
        else:
            low, high = min(low, value), max(high, value)
        count += 1
    if k > count:
        raise ValueError("k is larger than the number of values")

    while low < high:
        middle = (low + high + 1) // 2
        at_least = sum(value >= middle for value in read_values())
        if at_least >= k:
            low = middle
        else:
            high = middle - 1
    return low
