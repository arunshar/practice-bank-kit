"""a026: Median of a data stream."""
from __future__ import annotations

import heapq
import math
from typing import Optional, Union

Number = Union[int, float]


def _require_number(value: object) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"value must be an int or a float, got {value!r}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"value must be finite, got {value!r}")


def _require_int(name: str, value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int, got {value!r}")


class MedianTracker:
    """The interface that every tracker shares."""

    def add(self, value: Number) -> None:
        """Record one number."""
        raise NotImplementedError

    def median(self) -> float:
        """Return the median of all numbers recorded so far."""
        raise NotImplementedError

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        raise NotImplementedError


# ---------------------------------------------------------------- brute force

class BaselineMedianStream(MedianTracker):
    """A simple correct version to compare against."""

    # Keep everything in a list and sort a copy for each query.

    def __init__(self) -> None:
        self._values: list[Number] = []

    def add(self, value: Number) -> None:
        """Record one number."""
        _require_number(value)
        self._values.append(value)

    def median(self) -> float:
        """Return the median of all numbers recorded so far."""
        if not self._values:
            raise ValueError("no numbers have been recorded")
        ordered = sorted(self._values)
        n = len(ordered)
        # For an odd n both indices are the middle one.
        return (ordered[(n - 1) // 2] + ordered[n // 2]) / 2

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        return len(self._values)


# ---------------------------------------------------------------- base problem

class MedianStream(MedianTracker):
    """Base problem. Any numbers may arrive."""

    # Two heaps. Two facts hold after every add:
    #   order: every value in the lower half <= every value in the upper half
    #   size:  the lower half has as many values as the upper half, or one more

    def __init__(self) -> None:
        self._lower: list[Number] = []  # max-heap, stored as negated values
        self._upper: list[Number] = []  # min-heap

    def add(self, value: Number) -> None:
        """Record one number."""
        _require_number(value)
        if len(self._lower) == len(self._upper):
            # The lower half must grow. Pass the value through the upper half,
            # so the smallest candidate is the one that moves down.
            smallest = heapq.heappushpop(self._upper, value)
            heapq.heappush(self._lower, -smallest)
        else:
            # The upper half must grow, so the largest candidate moves up.
            largest = -heapq.heappushpop(self._lower, -value)
            heapq.heappush(self._upper, largest)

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


# ---------------------------------------------------------------- follow-ups 1 and 2

class BoundedMedianStream(MedianTracker):
    """Follow-up 1. Every value is an int in [low, high]."""

    # The tracker of follow-up 2 does the counting, and this class closes off its tails.

    def __init__(self, low: int, high: int) -> None:
        self._tracker = MostlyBoundedMedianStream(low, high)
        self._low = low
        self._high = high

    def add(self, value: Number) -> None:
        """Record one number."""
        _require_int("value", value)
        if not self._low <= value <= self._high:
            raise ValueError(f"value {value} is outside [{self._low}, {self._high}]")
        self._tracker.add(value)

    def median(self) -> float:
        """Return the median of all numbers recorded so far."""
        return self._tracker.median()

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        return self._tracker.count()


class MostlyBoundedMedianStream(MedianTracker):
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

    def add(self, value: Number) -> None:
        """Record one number."""
        _require_int("value", value)
        # The range test comes first. Without it, a value just under low would
        # give a negative index and silently change a bucket at the far end.
        if value < self._low:
            self._below.append(value)
        elif value > self._high:
            self._above.append(value)
        else:
            self._buckets[value - self._low] += 1
        self._total += 1

    def median(self) -> float:
        """Return the median of all numbers recorded so far."""
        if self._total == 0:
            raise ValueError("no numbers have been recorded")
        left = (self._total - 1) // 2
        right = self._total // 2
        first = self._value_at(left)
        second = first if right == left else self._value_at(right)
        return (first + second) / 2

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        return self._total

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


# ---------------------------------------------------------------- variant 1

def make_median_tracker(low: Optional[int] = None, high: Optional[int] = None,
                        allow_outliers: bool = False) -> MedianTracker:
    """Variant 1. Return a tracker that suits the promised values."""
    if (low is None) != (high is None):
        raise ValueError("give both ends of the range or neither")
    if low is None or high is None:
        if allow_outliers:
            raise ValueError("allow_outliers needs a range")
        return MedianStream()
    if allow_outliers:
        return MostlyBoundedMedianStream(low, high)
    return BoundedMedianStream(low, high)
