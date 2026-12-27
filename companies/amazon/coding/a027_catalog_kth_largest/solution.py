"""a027: kth-largest and top-k selection over a product catalog."""

from __future__ import annotations

import heapq
import random
from collections import Counter
from typing import Any, Callable, Hashable, Iterable, List, Optional, Tuple, Union

Number = Union[int, float]


def _check_k(k: int) -> None:
    """Reject a rank that is not a positive int. A bool is not a rank."""
    if type(k) is not int or k < 1:
        raise ValueError("k must be a positive int")


def _check_value(value: Number) -> None:
    """Reject NaN, the only number that is not equal to itself."""
    if value != value:
        raise ValueError("NaN has no rank")


def kth_largest_baseline(values: Iterable[Number], k: int) -> Number:
    """Return the kth-largest value. Equal values each take their own rank.

    Raise ValueError when k is not an int from 1 to the number of values, or
    when a value is NaN.
    """
    _check_k(k)
    ordered = list(values)
    for value in ordered:
        _check_value(value)
    if k > len(ordered):
        raise ValueError("k is larger than the number of values")
    ordered.sort(reverse=True)
    return ordered[k - 1]


def kth_largest(values: Iterable[Number], k: int) -> Number:
    """Return the kth-largest value. Equal values each take their own rank.

    values can be a list or an iterator that is readable only once.
    Raise ValueError when k is not an int from 1 to the number of values, or
    when a value is NaN.
    """
    stream = KthLargestStream(k, values)
    answer = stream.current()
    if answer is None:
        raise ValueError("k is larger than the number of values")
    return answer


class KthLargestStream:
    """Report the kth-largest value while values keep arriving.

    Raise ValueError when k is not a positive int or an initial value is NaN.
    """

    def __init__(self, k: int, initial: Iterable[Number] = ()) -> None:
        _check_k(k)
        self._k = k
        # Min-heap of the k largest values so far. The root is the answer.
        self._best: List[Number] = []
        for value in initial:
            self.add(value)

    def add(self, value: Number) -> Optional[Number]:
        """Record value and return the kth largest so far.

        Return None while fewer than k values have arrived. Raise ValueError
        for NaN and leave the recorded values unchanged.
        """
        _check_value(value)
        if len(self._best) < self._k:
            heapq.heappush(self._best, value)
        elif value > self._best[0]:
            # The old root now has k larger-or-equal values above it.
            heapq.heapreplace(self._best, value)
        return self.current()

    def current(self) -> Optional[Number]:
        """Return the kth largest so far, or None with fewer than k values."""
        return self._best[0] if len(self._best) == self._k else None


def top_k_frequent(values: Iterable[Hashable], k: int) -> List[Hashable]:
    """Return the k distinct values that occur most often, in any order.

    Any choice is fine when counts tie at the cut. Raise ValueError when k is
    not an int from 1 to the number of distinct values.
    """
    _check_k(k)
    counts = Counter(values)
    if k > len(counts):
        raise ValueError("k is larger than the number of distinct values")
    # The position breaks count ties, so the values are never compared.
    best: List[Tuple[int, int, Hashable]] = []
    for position, (value, count) in enumerate(counts.items()):
        entry = (count, position, value)
        if len(best) < k:
            heapq.heappush(best, entry)
        elif count > best[0][0]:
            heapq.heapreplace(best, entry)
    return [value for _, _, value in best]


def kth_largest_distinct(values: Iterable[Number], k: int) -> Number:
    """Return the kth-largest value when equal values share one rank.

    Raise ValueError when k is not an int from 1 to the number of distinct
    values, or when a value is NaN.
    """
    _check_k(k)
    best: List[Number] = []  # min-heap of the k largest distinct values
    members = set()  # the same values, for a fast duplicate check
    for value in values:
        _check_value(value)
        if value in members:
            continue
        if len(best) < k:
            heapq.heappush(best, value)
            members.add(value)
        elif value > best[0]:
            members.remove(heapq.heapreplace(best, value))
            members.add(value)
    if len(best) < k:
        raise ValueError("k is larger than the number of distinct values")
    return best[0]


def top_k_products(products: Iterable[Tuple[Any, Number]], k: int) -> List[Any]:
    """Return the IDs of the k products with the highest scores, best first.

    Each product is a pair (product_id, score). The smaller ID comes first
    when scores are equal. Raise ValueError when k is not an int from 1 to the
    number of products, or when a score is NaN.
    """
    _check_k(k)

    def ranking_keys():
        for product_id, score in products:
            _check_value(score)
            yield (-score, product_id)

    # nsmallest keeps at most k keys at a time and returns them in order.
    best = heapq.nsmallest(k, ranking_keys())
    if len(best) < k:
        raise ValueError("k is larger than the number of products")
    return [product_id for _, product_id in best]


def kth_largest_in_place(values: List[Number], k: int) -> Number:
    """Return the kth-largest value, and possibly reorder the list.

    The list keeps the same values. Raise ValueError when k is not an int from
    1 to the number of values, or when a value is NaN. The list is unchanged
    when an error is raised.
    """
    _check_k(k)
    if k > len(values):
        raise ValueError("k is larger than the number of values")
    for value in values:
        _check_value(value)

    target = k - 1  # index of the answer in falling order
    low, high = 0, len(values) - 1
    while True:
        pivot = values[random.randint(low, high)]
        # Split values[low..high] into: above pivot, equal, below pivot.
        above_end, scan, below_start = low, low, high
        while scan <= below_start:
            value = values[scan]
            if value > pivot:
                values[scan], values[above_end] = values[above_end], value
                above_end += 1
                scan += 1
            elif value < pivot:
                values[scan], values[below_start] = values[below_start], value
                below_start -= 1  # the value swapped in is not checked yet
            else:
                scan += 1
        if target < above_end:
            high = above_end - 1
        elif target > below_start:
            low = below_start + 1
        else:
            return pivot


def kth_largest_reread(read_values: Callable[[], Iterable[int]], k: int) -> int:
    """Return the kth-largest int from a catalog that can be read many times.

    Each call to read_values() starts a new pass over the same ints. Raise
    ValueError when k is not an int from 1 to the number of values, or when a
    value is not an int.
    """
    _check_k(k)
    count = 0
    low = high = 0
    for value in read_values():
        if type(value) is not int:
            raise ValueError("every value must be an int")
        low = value if count == 0 else min(low, value)
        high = value if count == 0 else max(high, value)
        count += 1
    if k > count:
        raise ValueError("k is larger than the number of values")

    # Find the largest x such that at least k values are >= x.
    while low < high:
        middle = low + (high - low + 1) // 2  # rounds up, so low must grow
        if sum(1 for value in read_values() if value >= middle) >= k:
            low = middle
        else:
            high = middle - 1
    return low
