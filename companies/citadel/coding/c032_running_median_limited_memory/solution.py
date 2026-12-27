"""Median of everything seen so far: exact, approximate, and small-integer versions."""

from __future__ import annotations

import heapq
import math
from bisect import bisect_right
from collections.abc import Sequence
from fractions import Fraction
from typing import Union

Number = Union[int, float]
MedianValue = Union[int, float, Fraction]

LOWER = "lower"
UPPER = "upper"
AVERAGE = "average"


def _check_number(value: Number) -> None:
    # type() is used so that True, which counts as an int instance, is rejected too.
    if type(value) is int:
        return
    if type(value) is not float or not math.isfinite(value):
        raise ValueError(f"value must be an int or a finite float, got {value!r}")


def _check_rule(rule: str) -> None:
    if rule not in (LOWER, UPPER, AVERAGE):
        raise ValueError(f"unknown median rule {rule!r}")


def _apply_rule(low: Number, high: Number, count: int, rule: str) -> MedianValue:
    """Combine the two middle values. They are the same item when count is odd."""
    if count % 2 == 1 or rule == LOWER:
        return low
    if rule == UPPER:
        return high
    return (Fraction(low) + Fraction(high)) / 2  # Exact, with no float rounding.


class ExactMedian:
    """Exact median of all values added so far.

    A value is an int or a finite float. Anything else raises ValueError.
    """

    def __init__(self) -> None:
        self._low: list[Number] = []  # Max-heap of the smaller half, stored negated.
        self._high: list[Number] = []  # Min-heap of the larger half.

    def __len__(self) -> int:
        """Return how many values have been added."""
        return len(self._low) + len(self._high)

    def add(self, value: Number) -> None:
        """Add one value to the stream."""
        _check_number(value)
        # Passing through the low heap keeps every low item <= every high item.
        moved = -heapq.heappushpop(self._low, -value)
        heapq.heappush(self._high, moved)
        # Size rule: the low half has the same size as the high half, or one more.
        if len(self._high) > len(self._low):
            heapq.heappush(self._low, -heapq.heappop(self._high))

    def median(self, rule: str = LOWER) -> MedianValue:
        """Return the median of the values added so far.

        For an even count, rule picks the smaller middle value (LOWER), the
        larger one (UPPER), or their exact mean as a Fraction (AVERAGE). For an
        odd count, every rule returns the middle value. Raise ValueError when no
        value was added or the rule is unknown.
        """
        _check_rule(rule)
        if not self._low:
            raise ValueError("the stream is empty")
        low = -self._low[0]
        high = self._high[0] if self._high else low
        return _apply_rule(low, high, len(self), rule)


class BoundedIntegerMedian:
    """Exact median of integers from 0 to max_value, both ends included.

    max_value is an int that is at least 0, otherwise ValueError is raised.
    The memory in use depends on max_value and not on the number of values.
    """

    def __init__(self, max_value: int) -> None:
        if type(max_value) is not int or max_value < 0:
            raise ValueError(f"max_value must be an integer >= 0, got {max_value!r}")
        self._max_value = max_value
        self._total = 0
        # Fenwick tree of counts. Node i covers the i & -i values ending at i - 1.
        self._node = [0] * (max_value + 2)

    def __len__(self) -> int:
        """Return how many values have been added."""
        return self._total

    def add(self, value: int) -> None:
        """Add one value. Raise ValueError unless it is an int in range."""
        if type(value) is not int or not 0 <= value <= self._max_value:
            raise ValueError(f"value must be an int in [0, {self._max_value}], got {value!r}")
        index = value + 1
        while index < len(self._node):
            self._node[index] += 1
            index += index & -index
        self._total += 1

    def median(self, rule: str = LOWER) -> MedianValue:
        """Return the median, with the same rules as ExactMedian.median."""
        _check_rule(rule)
        if self._total == 0:
            raise ValueError("the stream is empty")
        low = self._value_at_rank((self._total + 1) // 2)
        high = self._value_at_rank(self._total // 2 + 1)
        return _apply_rule(low, high, self._total, rule)

    def _value_at_rank(self, rank: int) -> int:
        """Return the smallest value whose prefix count reaches the 1-based rank."""
        size = len(self._node) - 1
        position = 0  # The smallest `position` values hold fewer than rank items.
        remaining = rank
        step = 1 << (size.bit_length() - 1)
        while step:
            candidate = position + step
            if candidate <= size and self._node[candidate] < remaining:
                position = candidate
                remaining -= self._node[candidate]
            step >>= 1
        return position


class ApproximateMedian:
    """Approximate median of all values added so far, with a guaranteed error.

    epsilon is a float or a Fraction with 0 < epsilon < 1/2, otherwise
    ValueError is raised. A value is an int or a finite float.
    """

    def __init__(self, epsilon: float | Fraction) -> None:
        if type(epsilon) not in (float, Fraction) or not 0 < epsilon < 0.5:
            raise ValueError(f"epsilon must be between 0 and 1/2, got {epsilon!r}")
        self._epsilon = Fraction(epsilon)
        self._period = max(1, math.floor(1 / (2 * self._epsilon)))
        self._count = 0
        # Greenwald-Khanna summary. Entry i holds a stream value v[i], a gap g[i]
        # and a slack d[i]. With rmin = g[0] + ... + g[i], the true rank of the
        # entry lies in [rmin, rmin + d[i]]. A query is accurate because
        # g[i] + d[i] <= max(1, floor(2 * epsilon * n)) holds for every entry.
        self._values: list[Number] = []
        self._gaps: list[int] = []
        self._slacks: list[int] = []

    def __len__(self) -> int:
        """Return how many values have been added."""
        return self._count

    def stored_count(self) -> int:
        """Return how many stream values the object is holding right now."""
        return len(self._values)

    def add(self, value: Number) -> None:
        """Add one value to the stream."""
        _check_number(value)
        spot = bisect_right(self._values, value)
        if spot in (0, len(self._values)):
            slack = 0  # The rank of a new minimum or maximum is known exactly.
        else:
            # The new value can sit anywhere before the entry that follows it.
            slack = self._gaps[spot] + self._slacks[spot] - 1
        self._values.insert(spot, value)
        self._gaps.insert(spot, 1)
        self._slacks.insert(spot, slack)
        self._count += 1
        if self._count % self._period == 0:
            self._compress()

    def median(self) -> Number:
        """Return a value from the stream that is close to the lower median.

        With n values in sorted order, the lower median has rank (n + 1) // 2.
        The returned value has a rank at most floor(epsilon * n) away from it.
        Raise ValueError when no value was added.
        """
        if self._count == 0:
            raise ValueError("the stream is empty")
        target = (self._count + 1) // 2
        best_value = self._values[0]
        best_error = self._count
        rank_min = 0
        for value, gap, slack in zip(self._values, self._gaps, self._slacks):
            rank_min += gap
            # Worst distance from the target to any rank this entry could have.
            error = max(target - rank_min, rank_min + slack - target)
            if error < best_error:
                best_value, best_error = value, error
        return best_value

    def _compress(self) -> None:
        """Merge entries into their right neighbour while the invariant allows it."""
        if len(self._values) < 3:
            return
        limit = max(1, math.floor(2 * self._epsilon * self._count))
        # Walk right to left and build reversed copies. The last entry (maximum)
        # absorbs others and stays. The first entry (minimum) is never merged.
        values = [self._values[-1]]
        gaps = [self._gaps[-1]]
        slacks = [self._slacks[-1]]
        for i in range(len(self._values) - 2, 0, -1):
            if self._gaps[i] + gaps[-1] + slacks[-1] <= limit:
                gaps[-1] += self._gaps[i]
            else:
                values.append(self._values[i])
                gaps.append(self._gaps[i])
                slacks.append(self._slacks[i])
        values.append(self._values[0])
        gaps.append(self._gaps[0])
        slacks.append(self._slacks[0])
        self._values = values[::-1]
        self._gaps = gaps[::-1]
        self._slacks = slacks[::-1]


def separating_suffix(
    first: Sequence[Number],
    second: Sequence[Number],
    low: Number = 0,
    high: Number = 1,
) -> list[Number]:
    """Return more stream values that make the medians of two streams differ.

    first and second have the same length n and hold values in [low, high]. When
    the returned list is added to the end of both, the two medians differ under
    every median rule. The list has fewer than n values, all in [low, high].
    Raise ValueError when the lengths differ, when a value is invalid or out of
    range, or when both streams hold the same values with the same counts.
    """
    for value in (low, high, *first, *second):
        _check_number(value)
        if not low <= value <= high:
            raise ValueError(f"{value!r} is outside [{low!r}, {high!r}]")
    if len(first) != len(second):
        raise ValueError("the two streams must have the same length")
    size = len(first)
    for index, (a, b) in enumerate(zip(sorted(first), sorted(second))):
        if a != b:
            # Pad on one side until this position is the single middle one.
            balance = 2 * index + 1 - size
            return [high] * balance if balance >= 0 else [low] * -balance
    raise ValueError("the two streams hold the same values")
