"""p099: median of a hidden array through counting queries.

An "oracle" is any object with the methods total(), count_less(x) and
count_greater(x). The counts are strict.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

# Value limits from the problem statement. Both ends are included.
LOW = -10**9
HIGH = 10**9


class Oracle(Protocol):
    """The three questions that can be asked about a hidden array."""

    def total(self) -> int:
        """Return the number of elements."""

    def count_less(self, x: int) -> int:
        """Return the number of elements strictly less than x."""

    def count_greater(self, x: int) -> int:
        """Return the number of elements strictly greater than x."""


def _median_rank(n: int) -> int:
    if n < 1:
        raise ValueError("the array is empty")
    return (n + 1) // 2


def _search(oracle: Oracle, n: int, k: int, low: int, high: int) -> int:
    """Return the smallest x in [low, high] with at least k elements <= x.

    The caller guarantees that such an x exists.
    """
    while low < high:
        mid = (low + high) // 2  # Floor division also works for negatives.
        if n - oracle.count_greater(mid) >= k:  # Elements <= mid.
            high = mid
        else:
            low = mid + 1
    return low


def find_median(nums: Sequence[int]) -> int:
    """Return the lower median of nums, using only counts as access to it.

    Every element must lie in [LOW, HIGH].
    """

    class Queries:
        # Stands in for the hidden array. Each query scans it once.
        def total(self) -> int:
            return len(nums)

        def count_less(self, x: int) -> int:
            return sum(1 for value in nums if value < x)

        def count_greater(self, x: int) -> int:
            return sum(1 for value in nums if value > x)

    return find_median_with_oracle(Queries())


def find_median_with_oracle(oracle: Oracle) -> int:
    """Return the lower median of the hidden array.

    Every element must lie in [LOW, HIGH].
    """
    n = oracle.total()
    return _search(oracle, n, _median_rank(n), LOW, HIGH)


def find_kth_smallest(oracle: Oracle, k: int, low: int = LOW, high: int = HIGH) -> int:
    """Return the k-th smallest element, with k counted from 1.

    Raise ValueError if k is not in 1..n, if low > high, or if the answer
    is outside [low, high].
    """
    if low > high:
        raise ValueError("low is greater than high")
    n = oracle.total()
    if not 1 <= k <= n:
        raise ValueError("k must be between 1 and the number of elements")
    # The answer is in range when fewer than k elements are below low
    # and at least k elements are at most high.
    if oracle.count_less(low) >= k or n - oracle.count_greater(high) < k:
        raise ValueError("the answer is outside [low, high]")
    return _search(oracle, n, k, low, high)


def find_median_unbounded(oracle: Oracle) -> int:
    """Return the lower median when the elements can be any integers."""
    n = oracle.total()
    k = _median_rank(n)
    # Double a step away from zero until the answer is bracketed.
    if n - oracle.count_greater(0) >= k:  # The answer is at most 0.
        low, high = -1, 0
        while n - oracle.count_greater(low) >= k:
            low, high = low * 2, low
        low += 1
    else:  # The answer is positive.
        low, high = 0, 1
        while n - oracle.count_greater(high) < k:
            low, high = high, high * 2
        low += 1
    return _search(oracle, n, k, low, high)


def find_average_median(oracle: Oracle) -> float:
    """Return the middle element, or the mean of the two middle elements.

    Every element must lie in [LOW, HIGH].
    """
    n = oracle.total()
    lower = _search(oracle, n, _median_rank(n), LOW, HIGH)
    # The upper middle equals the lower one when n is odd, or when enough
    # copies of the lower one cover position n // 2 + 1.
    if n - oracle.count_greater(lower) >= n // 2 + 1:
        return float(lower)
    upper = _search(oracle, n, n // 2 + 1, lower + 1, HIGH)
    return (lower + upper) / 2


def find_median_across_shards(shards: Sequence[Oracle]) -> int:
    """Return the lower median of all the parts taken together.

    Every element must lie in [LOW, HIGH].
    """

    class Combined:
        def total(self) -> int:
            return sum(shard.total() for shard in shards)

        def count_less(self, x: int) -> int:
            return sum(shard.count_less(x) for shard in shards)

        def count_greater(self, x: int) -> int:
            return sum(shard.count_greater(x) for shard in shards)

    return find_median_with_oracle(Combined())
