"""Running median and k-th smallest queries over a stream of numbers.

MedianStream keeps two heaps, so add is O(log n) and median is O(1).
BoundedMedianStream counts values of a small integer range. KthSmallestStream
keeps a sorted list. BoundedKthStream and answer_kth_calls use a Fenwick tree.
"""
from __future__ import annotations

import heapq
import math
from bisect import bisect_left, insort
from collections.abc import Iterable
from typing import Union

Number = Union[int, float]


def _require_number(value: object) -> None:
    """Raise ValueError unless value is an int or a finite float."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"value must be an int or a float, got {value!r}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"value must be finite, got {value!r}")


def _require_int(name: str, value: object) -> None:
    """Raise ValueError unless value is an int. A bool does not count."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int, got {value!r}")


def _require_range(low: object, high: object) -> None:
    """Raise ValueError unless low and high form a valid closed range."""
    _require_int("low", low)
    _require_int("high", high)
    if low > high:
        raise ValueError(f"low {low} is above high {high}")


class FenwickTree:
    """Prefix counts over positions 1 to size."""

    def __init__(self, size: int) -> None:
        self.size = size
        self.tree = [0] * (size + 1)

    def increment(self, position: int) -> None:
        """Count one arrival at a 1-based position."""
        while position <= self.size:
            self.tree[position] += 1
            position += position & -position

    def find(self, rank: int) -> int:
        """Return the 1-based position that holds the given 1-based rank."""
        position = 0
        for bit in reversed(range(self.size.bit_length())):
            ahead = position + (1 << bit)
            if ahead <= self.size and self.tree[ahead] < rank:
                position = ahead
                rank -= self.tree[ahead]
        return position + 1


class MedianStream:
    """Track the median of any numbers with two balanced heaps."""

    def __init__(self) -> None:
        self._lower: list[Number] = []  # max-heap of the smaller half, negated
        self._upper: list[Number] = []  # min-heap of the larger half

    def add(self, value: Number) -> None:
        """Record one number."""
        _require_number(value)
        if not self._lower or value <= -self._lower[0]:
            heapq.heappush(self._lower, -value)
        else:
            heapq.heappush(self._upper, value)
        self._rebalance()

    def median(self) -> float:
        """Return the median of all numbers recorded so far."""
        if not self._lower:
            raise ValueError("no numbers have been recorded")
        if len(self._lower) > len(self._upper):
            return float(-self._lower[0])
        return (-self._lower[0] + self._upper[0]) / 2

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        return len(self._lower) + len(self._upper)

    def _rebalance(self) -> None:
        """Move one value across when the heaps drift apart in size."""
        if len(self._lower) > len(self._upper) + 1:
            heapq.heappush(self._upper, -heapq.heappop(self._lower))
        elif len(self._upper) > len(self._lower) + 1:
            heapq.heappush(self._lower, -heapq.heappop(self._upper))


class BoundedMedianStream:
    """Answer median and k-th smallest queries with one counter per value."""

    def __init__(self, low: int, high: int) -> None:
        _require_range(low, high)
        self._low = low
        self._high = high
        self._counts = [0] * (high - low + 1)
        self._total = 0

    def add(self, value: int) -> None:
        """Record one number."""
        _require_int("value", value)
        if not self._low <= value <= self._high:
            raise ValueError(f"value {value} is outside [{self._low}, {self._high}]")
        self._counts[value - self._low] += 1
        self._total += 1

    def kth_smallest(self, k: int) -> int:
        """Return the k-th smallest recorded number, where k = 1 is the smallest."""
        _require_int("k", k)
        if k > self._total:
            raise ValueError(f"k must be from 1 to {self._total}, got {k}")
        seen = 0
        for offset, amount in enumerate(self._counts):
            seen += amount
            if k <= seen:
                return self._low + offset
        raise ValueError("no numbers have been recorded")

    def median(self) -> float:
        """Return the median of all numbers recorded so far."""
        if self._total == 0:
            raise ValueError("no numbers have been recorded")
        first = self.kth_smallest((self._total + 1) // 2)
        second = self.kth_smallest(self._total // 2 + 1)
        return (first + second) / 2

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        return self._total


class KthSmallestStream:
    """Answer k-th smallest queries over any numbers."""

    def __init__(self) -> None:
        self._ordered: list[Number] = []

    def add(self, value: Number) -> None:
        """Record one number."""
        _require_number(value)
        insort(self._ordered, value)

    def kth_smallest(self, k: int) -> Number:
        """Return the k-th smallest recorded number, where k = 1 is the smallest."""
        _require_int("k", k)
        if not 1 <= k <= len(self._ordered):
            raise ValueError(f"k must be from 1 to {len(self._ordered)}, got {k}")
        return self._ordered[k - 1]

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        return len(self._ordered)


class BoundedKthStream:
    """Answer k-th smallest queries over ints in a known range."""

    def __init__(self, low: int, high: int) -> None:
        _require_range(low, high)
        self._low = low
        self._high = high
        self._tree = FenwickTree(high - low + 1)
        self._total = 0

    def add(self, value: int) -> None:
        """Record one number."""
        _require_int("value", value)
        if not self._low <= value <= self._high:
            raise ValueError(f"value {value} is outside [{self._low}, {self._high}]")
        self._tree.increment(value - self._low + 1)
        self._total += 1

    def kth_smallest(self, k: int) -> int:
        """Return the k-th smallest recorded number, where k = 1 is the smallest."""
        _require_int("k", k)
        if not 1 <= k <= self._total:
            raise ValueError(f"k must be from 1 to {self._total}, got {k}")
        return self._low + self._tree.find(k) - 1

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        return self._total


def answer_kth_calls(calls: Iterable[tuple[str, Number]]) -> list[Number]:
    """Return the answers of the "kth" calls in a known list of calls."""
    domain = set()
    for name, argument in calls:
        if name == "add":
            _require_number(argument)
            domain.add(argument)
        elif name != "kth":
            raise ValueError(f"unknown call: {name!r}")
    ordered = sorted(domain)
    tree = FenwickTree(len(ordered))
    total = 0
    answers = []
    for name, argument in calls:
        if name == "add":
            tree.increment(bisect_left(ordered, argument) + 1)
            total += 1
        else:
            _require_int("k", argument)
            if not 1 <= argument <= total:
                raise ValueError(f"k must be from 1 to {total}, got {argument}")
            answers.append(ordered[tree.find(argument) - 1])
    return answers
