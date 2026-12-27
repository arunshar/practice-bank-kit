"""f052: Median from a data stream."""
from __future__ import annotations

import heapq


def _require_int(name: str, value: object) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int, got {value!r}")


# ---------------------------------------------------------------- brute force

class BaselineMedianFinder:
    """A simple correct version to compare against."""

    # Keep everything in a list and sort a copy for each query.

    def __init__(self) -> None:
        self._values: list[int] = []

    def addNum(self, num: int) -> None:
        """Record one integer."""
        _require_int("num", num)
        self._values.append(num)

    def findMedian(self) -> float:
        """Return the median of all integers recorded so far."""
        if not self._values:
            raise ValueError("no integers have been recorded")
        ordered = sorted(self._values)
        n = len(ordered)
        # For an odd n both indices are the middle one.
        return (ordered[(n - 1) // 2] + ordered[n // 2]) / 2


# ---------------------------------------------------------------- base problem

class MedianFinder:
    """Base problem. Any integers may arrive."""

    # Two heaps. Two facts hold after every add:
    #   order: every value in the lower half <= every value in the upper half
    #   size:  the lower half has as many values as the upper half, or one more

    def __init__(self) -> None:
        self._lower: list[int] = []  # max-heap, stored as negated values
        self._upper: list[int] = []  # min-heap

    def addNum(self, num: int) -> None:
        """Record one integer."""
        _require_int("num", num)
        if len(self._lower) == len(self._upper):
            # The lower half must grow. Pass the value through the upper half,
            # so the smallest candidate is the one that moves down.
            smallest = heapq.heappushpop(self._upper, num)
            heapq.heappush(self._lower, -smallest)
        else:
            # The upper half must grow, so the largest candidate moves up.
            largest = -heapq.heappushpop(self._lower, -num)
            heapq.heappush(self._upper, largest)

    def findMedian(self) -> float:
        """Return the median of all integers recorded so far."""
        if not self._lower:
            raise ValueError("no integers have been recorded")
        if len(self._lower) > len(self._upper):
            return float(-self._lower[0])
        return (-self._lower[0] + self._upper[0]) / 2


# ---------------------------------------------------------------- follow-ups 1 and 2

class BoundedMedianFinder:
    """Follow-up 1. Every value is an int in [low, high]."""

    # The class of follow-up 2 does the counting, and this class closes off its tails.

    def __init__(self, low: int, high: int) -> None:
        self._finder = MostlyBoundedMedianFinder(low, high)
        self._low = low
        self._high = high

    def addNum(self, num: int) -> None:
        """Record one integer."""
        _require_int("num", num)
        if not self._low <= num <= self._high:
            raise ValueError(f"{num} is outside [{self._low}, {self._high}]")
        self._finder.addNum(num)

    def findMedian(self) -> float:
        """Return the median of all integers recorded so far."""
        return self._finder.findMedian()


class MostlyBoundedMedianFinder:
    """Follow-up 2. Most values are ints in [low, high], and the rest are ints outside it."""

    # One counter per value in the range, plus one plain list for each tail.
    # A tail is sorted only when a middle position really falls inside it.

    def __init__(self, low: int, high: int) -> None:
        _require_int("low", low)
        _require_int("high", high)
        if low > high:
            raise ValueError(f"low {low} is above high {high}")
        self._low = low
        self._high = high
        self._buckets = [0] * (high - low + 1)
        self._below: list[int] = []
        self._above: list[int] = []
        self._total = 0

    def addNum(self, num: int) -> None:
        """Record one integer."""
        _require_int("num", num)
        # The range test comes first. Without it, a value just under low would
        # give a negative index and silently change a bucket at the far end.
        if num < self._low:
            self._below.append(num)
        elif num > self._high:
            self._above.append(num)
        else:
            self._buckets[num - self._low] += 1
        self._total += 1

    def findMedian(self) -> float:
        """Return the median of all integers recorded so far."""
        if self._total == 0:
            raise ValueError("no integers have been recorded")
        left = (self._total - 1) // 2
        right = self._total // 2
        first = self._value_at(left)
        second = first if right == left else self._value_at(right)
        return (first + second) / 2

    def _value_at(self, position: int) -> int:
        """Return the value at a 0-based position in sorted order."""
        if position < len(self._below):
            self._below.sort()
            return self._below[position]
        position -= len(self._below)
        for offset, amount in enumerate(self._buckets):
            if position < amount:
                return self._low + offset
            position -= amount
        self._above.sort()
        return self._above[position]


# ---------------------------------------------------------------- follow-up 3

class WindowMedianFinder:
    """Follow-up 3. Only the latest `size` integers count."""

    # Two heaps of (key, arrival number), with lazy deletion. The order and size
    # facts of MedianFinder hold for the live entries. An entry is expired once
    # `size` newer values have arrived, and it is dropped when it reaches a top.

    def __init__(self, size: int) -> None:
        _require_int("size", size)
        if size < 1:
            raise ValueError(f"size must be at least 1, got {size}")
        self._size = size
        self._arrivals = 0
        self._oldest_live = 0  # arrival number of the oldest value in the window
        self._heaps: list[list[tuple[int, int]]] = [[], []]  # 0 is lower, 1 is upper
        self._live = [0, 0]
        # The half that holds each live value, stored at arrival number % size.
        self._half_of = [0] * size

    def addNum(self, num: int) -> None:
        """Record one integer."""
        _require_int("num", num)
        if self._arrivals >= self._size:
            self._live[self._half_of[self._oldest_live % self._size]] -= 1
            self._oldest_live += 1
            self._drop_expired()
            self._rebalance()
        # After the repair, an empty lower half means that both halves are empty.
        goes_low = self._live[0] == 0 or num <= -self._heaps[0][0][0]
        self._push(0 if goes_low else 1, num, self._arrivals)
        self._arrivals += 1
        self._rebalance()

    def findMedian(self) -> float:
        """Return the median of the latest `size` integers, or of all while fewer have arrived."""
        if self._arrivals == 0:
            raise ValueError("no integers have been recorded")
        largest_low = -self._heaps[0][0][0]
        if self._live[0] > self._live[1]:
            return float(largest_low)
        return (largest_low + self._heaps[1][0][0]) / 2

    def _push(self, half: int, num: int, arrival: int) -> None:
        heapq.heappush(self._heaps[half], (-num if half == 0 else num, arrival))
        self._live[half] += 1
        self._half_of[arrival % self._size] = half

    def _rebalance(self) -> None:
        """Move at most one value, so the lower half has as many live values or one more."""
        if self._live[0] > self._live[1] + 1:
            source = 0
        elif self._live[0] < self._live[1]:
            source = 1
        else:
            return
        key, arrival = heapq.heappop(self._heaps[source])
        self._live[source] -= 1
        self._push(1 - source, -key if source == 0 else key, arrival)
        self._drop_expired()

    def _drop_expired(self) -> None:
        """Make both tops live, and stop expired entries from piling up deep in a heap."""
        for heap in self._heaps:
            if len(heap) > 2 * self._size:
                heap[:] = [entry for entry in heap if entry[1] >= self._oldest_live]
                heapq.heapify(heap)
            while heap and heap[0][1] < self._oldest_live:
                heapq.heappop(heap)
