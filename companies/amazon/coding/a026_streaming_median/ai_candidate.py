"""Streaming median trackers.

MedianStream keeps two heaps, so add is O(log n) and median is O(1).
BoundedMedianStream and MostlyBoundedMedianStream count values that fall in a
known integer range. make_median_tracker picks the right tracker for a caller.
"""
from __future__ import annotations

import heapq
import math
from typing import Optional, Union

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


class BaselineMedianStream(MedianTracker):
    """Store every number and sort on each query."""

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
        return (ordered[(n - 1) // 2] + ordered[n // 2]) / 2

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        return len(self._values)


class MedianStream(MedianTracker):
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


class BoundedMedianStream(MedianTracker):
    """Track the median of ints in [low, high] with one counter per value."""

    def __init__(self, low: int, high: int) -> None:
        _require_range(low, high)
        self._low = low
        self._high = high
        self._counts = [0] * (high - low + 1)
        self._total = 0

    def add(self, value: Number) -> None:
        """Record one number."""
        _require_int("value", value)
        if not self._low <= value <= self._high:
            raise ValueError(f"value {value} is outside [{self._low}, {self._high}]")
        self._counts[value - self._low] += 1
        self._total += 1

    def median(self) -> float:
        """Return the median of all numbers recorded so far."""
        if self._total == 0:
            raise ValueError("no numbers have been recorded")
        first = self._select((self._total - 1) // 2)
        second = self._select(self._total // 2)
        return (first + second) / 2

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        return self._total

    def _select(self, rank: int) -> int:
        """Return the value at a 0-based rank in sorted order."""
        seen = 0
        for offset, amount in enumerate(self._counts):
            seen += amount
            if rank < seen:
                return self._low + offset
        raise IndexError("rank is out of range")


class MostlyBoundedMedianStream(MedianTracker):
    """Track the median of ints that mostly fall in [low, high].

    Values in the range are counted. Outliers go to one list per side, and the
    lists are sorted lazily, only when a middle position falls among them.
    """

    def __init__(self, low: int, high: int) -> None:
        _require_range(low, high)
        self._low = low
        self._high = high
        self._counts = [0] * (high - low + 1)
        self._below: list[int] = []
        self._above: list[int] = []
        self._tails_sorted = True
        self._total = 0

    def add(self, value: Number) -> None:
        """Record one number."""
        _require_int("value", value)
        if value < self._low:
            self._below.append(value)
            self._tails_sorted = False
        elif value > self._high:
            self._above.append(value)
        else:
            self._counts[value - self._low] += 1
        self._total += 1

    def median(self) -> float:
        """Return the median of all numbers recorded so far."""
        if self._total == 0:
            raise ValueError("no numbers have been recorded")
        first = self._select((self._total - 1) // 2)
        second = self._select(self._total // 2)
        return (first + second) / 2

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        return self._total

    def _sort_tails(self) -> None:
        """Sort both outlier lists if they changed since the last sort."""
        if not self._tails_sorted:
            self._below.sort()
            self._above.sort()
            self._tails_sorted = True

    def _select(self, rank: int) -> int:
        """Return the value at a 0-based rank in sorted order."""
        if rank < len(self._below):
            self._sort_tails()
            return self._below[rank]
        seen = len(self._below)
        for offset, amount in enumerate(self._counts):
            seen += amount
            if rank < seen:
                return self._low + offset
        self._sort_tails()
        return self._above[rank - seen]


def make_median_tracker(low: Optional[int] = None, high: Optional[int] = None,
                        allow_outliers: bool = False) -> MedianTracker:
    """Return the tracker that suits the promised values."""
    if (low is None) != (high is None):
        raise ValueError("give both ends of the range or neither")
    if not low and not high:
        if allow_outliers:
            raise ValueError("allow_outliers needs a range")
        return MedianStream()
    if allow_outliers:
        return MostlyBoundedMedianStream(low, high)
    return BoundedMedianStream(low, high)
