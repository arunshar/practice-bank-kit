"""Variance in plain Python: one list, a stream, many machines, and four variants."""

from __future__ import annotations

import math
from collections.abc import Hashable, Iterable, Sequence

# Squares of accepted values stay far below the largest float (about 1.8e308).
_LIMIT = 1e100
_SMALLEST_WEIGHT = 1e-100

# A summary of some values: (count, mean, sum of squared deviations from that mean).
_Summary = tuple[int, float, float]
_EMPTY: _Summary = (0, 0.0, 0.0)


# ---------- input checks ----------

def _number(value: float) -> float:
    """Return value as a float, or raise ValueError. A bool is not a number here."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"expected an int or a float, got {value!r}")
    # NaN fails this comparison, and so does infinity. Huge ints compare without overflow.
    if not -_LIMIT <= value <= _LIMIT:
        raise ValueError("a value must be finite and at most 1e100 in magnitude")
    return float(value)


def _weight(value: float) -> float:
    weight = _number(value)
    if weight != 0 and weight < _SMALLEST_WEIGHT:  # also catches negative weights
        raise ValueError("a weight must be 0 or between 1e-100 and 1e100")
    return weight


def _check_ddof(ddof: int) -> None:
    if type(ddof) is not int or ddof not in (0, 1):
        raise ValueError(f"ddof must be 0 or 1, got {ddof!r}")


# ---------- the two operations that every streaming and distributed version uses ----------

def _with_value(summary: _Summary, x: float) -> _Summary:
    """The summary after one more value (Welford's update)."""
    count, mean, m2 = summary
    count += 1
    delta = x - mean                 # distance to the OLD mean
    mean += delta / count
    return count, mean, m2 + delta * (x - mean)  # old distance times NEW distance


def _combine(a: _Summary, b: _Summary) -> _Summary:
    """The summary of two disjoint groups of values together."""
    count_a, mean_a, m2_a = a
    count_b, mean_b, m2_b = b
    if count_a == 0:
        return b
    if count_b == 0:
        return a
    count = count_a + count_b
    delta = mean_b - mean_a
    mean = mean_a + delta * (count_b / count)
    # The last term is the spread between the two group means.
    m2 = m2_a + m2_b + delta * delta * (count_a * count_b / count)
    return count, mean, m2


def _mean_of(summary: _Summary) -> float:
    if summary[0] == 0:
        raise ValueError("the mean of zero values is undefined")
    return summary[1]


def _variance_of(summary: _Summary, ddof: int) -> float:
    _check_ddof(ddof)
    count, _, m2 = summary
    if count <= ddof:
        raise ValueError(f"need more than {ddof} values, got {count}")
    return m2 / (count - ddof)


# ---------- base problem ----------

def variance(values: Iterable[float], ddof: int = 0) -> float:
    """Return the variance of values, dividing by the count minus ddof."""
    _check_ddof(ddof)
    data = [_number(x) for x in values]  # a list, because the data is read twice
    count = len(data)
    if count <= ddof:
        raise ValueError(f"need more than {ddof} values, got {count}")
    mean = math.fsum(data) / count
    gaps = [x - mean for x in data]
    # The rounded mean is slightly off, so the gaps do not sum to 0. Remove that error.
    drift = math.fsum(gaps)
    m2 = math.fsum(gap * gap for gap in gaps) - drift * drift / count
    return max(m2, 0.0) / (count - ddof)


# ---------- streaming and distributed ----------

class RunningVariance:
    """Mean and variance of all values seen so far, without keeping the values."""

    def __init__(self) -> None:
        self._summary = _EMPTY

    def add(self, value: float) -> None:
        """Include one more value."""
        self._summary = _with_value(self._summary, _number(value))

    def merge(self, other: RunningVariance) -> None:
        """Include every value that other has seen. The object other does not change."""
        if not isinstance(other, RunningVariance):
            raise ValueError("can only merge another RunningVariance")
        self._summary = _combine(self._summary, other._summary)

    @property
    def count(self) -> int:
        """Return how many values have been included."""
        return self._summary[0]

    @property
    def mean(self) -> float:
        """Return the mean of the included values."""
        return _mean_of(self._summary)

    def variance(self, ddof: int = 0) -> float:
        """Return the variance of the included values, dividing by the count minus ddof."""
        return _variance_of(self._summary, ddof)

    def to_record(self) -> list[float]:
        """Return the state as a short list of plain numbers that JSON can carry."""
        return list(self._summary)

    @classmethod
    def from_record(cls, record: Sequence[float]) -> RunningVariance:
        """Return an object with the state that to_record produced."""
        if not isinstance(record, (list, tuple)) or len(record) != 3:
            raise ValueError("not a record from to_record")
        count, mean, m2 = record
        if type(count) is not int or count < 0:
            raise ValueError("the record has a bad count")
        mean = _number(mean)
        # m2 can exceed the value limit, because it is a sum of squares.
        if type(m2) not in (int, float) or not 0 <= m2 < math.inf:
            raise ValueError("the record has a bad sum of squares")
        if count == 0 and (mean != 0 or m2 != 0):
            raise ValueError("an empty record must hold zeros")
        if count == 1 and m2 != 0:
            raise ValueError("one value has no spread")
        result = cls()
        result._summary = (count, mean, float(m2))
        return result


def _summarize_partition(values: Iterable[float]) -> list[float]:
    """The work of one machine. Only this short record travels over the network."""
    local = RunningVariance()
    for value in values:
        local.add(value)
    return local.to_record()


def distributed_variance(partitions: Iterable[Iterable[float]], ddof: int = 0) -> float:
    """Return the variance of all values in all partitions together."""
    _check_ddof(ddof)
    total = RunningVariance()
    # Each _summarize_partition call would run on its own machine. This loop is the reducer.
    for record in map(_summarize_partition, partitions):
        total.merge(RunningVariance.from_record(record))
    return total.variance(ddof)


# ---------- variants ----------

def variance_by_key(
    splits: Iterable[Iterable[tuple[Hashable, float]]], ddof: int = 0
) -> dict[Hashable, float | None]:
    """Return the variance of each key's values, or None for a key with too few values."""
    _check_ddof(ddof)
    grouped: dict[Hashable, list[_Summary]] = {}
    for split in splits:
        # Map with a combiner: one summary per key leaves the machine, not one per value.
        local: dict[Hashable, _Summary] = {}
        for key, value in split:
            local[key] = _with_value(local.get(key, _EMPTY), _number(value))
        # Shuffle: all summaries of one key meet in one place.
        for key, summary in local.items():
            grouped.setdefault(key, []).append(summary)
    # Reduce: combine the summaries of each key.
    result: dict[Hashable, float | None] = {}
    for key, summaries in grouped.items():
        total = _EMPTY
        for summary in summaries:
            total = _combine(total, summary)
        result[key] = _variance_of(total, ddof) if total[0] > ddof else None
    return result


def weighted_variance(values: Iterable[float], weights: Iterable[float]) -> float:
    """Return the weighted variance of values, dividing by the total weight."""
    pairs = [(_number(x), _weight(w)) for x, w in zip(values, weights, strict=True)]
    largest = max((w for _, w in pairs), default=0.0)
    if largest == 0:
        raise ValueError("the total weight must be positive")
    # Only the ratios of the weights matter. Scaling keeps tiny weights from underflowing.
    pairs = [(x, w / largest) for x, w in pairs]
    total = math.fsum(w for _, w in pairs)
    mean = math.fsum(w * x for x, w in pairs) / total
    return math.fsum(w * (x - mean) * (x - mean) for x, w in pairs) / total


class SlidingVariance:
    """Mean and variance of the most recent values only."""

    # Two stacks form a queue. Nothing is ever subtracted from a summary, so a large value
    # leaves no rounding error behind after it expires.

    def __init__(self, window: int) -> None:
        if type(window) is not int or window < 1:
            raise ValueError(f"window must be a positive integer, got {window!r}")
        self._window = window
        # Older part: entry i summarizes that value and every newer value of this part.
        # The oldest value is on top.
        self._older: list[_Summary] = []
        # Newer part: raw values in arrival order, plus one summary of all of them.
        self._newer: list[float] = []
        self._newer_summary = _EMPTY

    def add(self, value: float) -> None:
        """Include one more value and forget the oldest one when there are too many."""
        x = _number(value)  # check first, so that a bad value changes nothing
        if self.count == self._window:
            self._drop_oldest()
        self._newer.append(x)
        self._newer_summary = _with_value(self._newer_summary, x)

    def _drop_oldest(self) -> None:
        if not self._older:
            summary = _EMPTY
            while self._newer:
                summary = _with_value(summary, self._newer.pop())
                self._older.append(summary)
            self._newer_summary = _EMPTY
        self._older.pop()

    def _current(self) -> _Summary:
        return _combine(self._older[-1] if self._older else _EMPTY, self._newer_summary)

    @property
    def count(self) -> int:
        """Return how many values are included now."""
        return len(self._older) + len(self._newer)

    @property
    def mean(self) -> float:
        """Return the mean of the values that are included now."""
        return _mean_of(self._current())

    def variance(self, ddof: int = 0) -> float:
        """Return the variance of the included values, dividing by the count minus ddof."""
        return _variance_of(self._current(), ddof)
