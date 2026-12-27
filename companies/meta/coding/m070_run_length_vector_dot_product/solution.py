"""m070: dot product of run-length encoded vectors."""
from __future__ import annotations

from bisect import bisect_right
from typing import Iterator, Sequence

Run = tuple[int, int]  # (count, value)


def _check_int(number: object, name: str) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(number, bool) or not isinstance(number, int):
        raise ValueError(f"{name} must be an integer, got {number!r}")


def _checked_length(runs: Sequence[Run]) -> int:
    """Validate every run and return the length of the full vector."""
    # The callers read the runs again, and a generator would be empty by then.
    if not isinstance(runs, (list, tuple)):
        raise ValueError("runs must be a list or a tuple")
    total = 0
    for run in runs:
        if not isinstance(run, (tuple, list)) or len(run) != 2:
            raise ValueError(f"a run must be a (count, value) pair, got {run!r}")
        count, value = run
        _check_int(count, "count")
        _check_int(value, "value")
        if count < 1:
            raise ValueError(f"count must be at least 1, got {count}")
        total += count
    return total


def _append_run(runs: list[Run], count: int, value: int) -> None:
    """Add a run at the end, and merge it when the last value is the same."""
    if runs and runs[-1][1] == value:
        runs[-1] = (runs[-1][0] + count, value)
    else:
        runs.append((count, value))


def _overlaps(first: Sequence[Run], second: Sequence[Run]) -> Iterator[tuple[int, int, int]]:
    """Yield (overlap, first value, second value) for valid runs of equal length."""
    i = j = 0
    left_i = left_j = 0  # unused entries in the current run of each side
    while True:
        # Load the next run on a side only after its current run is used up.
        if left_i == 0:
            if i == len(first):
                return  # equal lengths, so the other side is finished as well
            left_i, value_i = first[i]
            i += 1
        if left_j == 0:
            left_j, value_j = second[j]
            j += 1
        overlap = min(left_i, left_j)
        yield overlap, value_i, value_j
        left_i -= overlap
        left_j -= overlap


def _check_same_length(first_length: int, second_length: int) -> None:
    if first_length != second_length:
        raise ValueError(f"lengths differ: {first_length} and {second_length}")


def dot_product_runs(first: Sequence[Run], second: Sequence[Run]) -> int:
    """Return the dot product of two vectors given as (count, value) runs.

    Raise ValueError for an invalid run or for vectors of different lengths.
    """
    _check_same_length(_checked_length(first), _checked_length(second))
    return sum(n * a * b for n, a, b in _overlaps(first, second))


def dot_product_with_list(runs: Sequence[Run], values: Sequence[int]) -> int:
    """Return the dot product of a vector given as runs and a plain list.

    Raise ValueError for invalid input or for vectors of different lengths.
    """
    _check_same_length(_checked_length(runs), len(values))
    for entry in values:
        _check_int(entry, "value")
    total = 0
    position = 0
    for count, value in runs:
        if value != 0:  # a zero run adds nothing, so its entries can be skipped
            total += value * sum(values[k] for k in range(position, position + count))
        position += count
    return total


def elementwise_product_runs(first: Sequence[Run], second: Sequence[Run]) -> list[Run]:
    """Return the products by position as (count, value) runs.

    Neighboring runs in the result hold different values. Raise ValueError for
    an invalid run or for vectors of different lengths.
    """
    _check_same_length(_checked_length(first), _checked_length(second))
    result: list[Run] = []
    for count, a, b in _overlaps(first, second):
        _append_run(result, count, a * b)
    return result


class RunLengthVector:
    """A fixed vector of integers that is stored as (count, value) runs."""

    def __init__(self, values: Sequence[int]) -> None:
        """Build the vector from a plain list. Raise ValueError for a non-integer."""
        runs: list[Run] = []
        for value in values:
            _check_int(value, "value")
            _append_run(runs, 1, value)
        self._set_runs(runs)

    @classmethod
    def from_runs(cls, runs: Sequence[Run]) -> RunLengthVector:
        """Return a vector built from (count, value) runs.

        Raise ValueError for an invalid run.
        """
        _checked_length(runs)
        merged: list[Run] = []
        for count, value in runs:
            _append_run(merged, count, value)
        vector = cls([])
        vector._set_runs(merged)
        return vector

    def _set_runs(self, runs: list[Run]) -> None:
        self._runs = runs
        # _starts[r] is the position where run r starts, and _sums[r] is the sum
        # of all entries before it. Both lists end with the total.
        self._starts = [0]
        self._sums = [0]
        for count, value in runs:
            self._starts.append(self._starts[-1] + count)
            self._sums.append(self._sums[-1] + count * value)

    def runs(self) -> list[Run]:
        """Return the (count, value) runs, where neighboring values differ."""
        return list(self._runs)

    def length(self) -> int:
        """Return the number of entries in the full vector."""
        return self._starts[-1]

    def dot(self, other: RunLengthVector) -> int:
        """Return the dot product with another RunLengthVector.

        Raise ValueError for another type or for a different length.
        """
        if not isinstance(other, RunLengthVector):
            raise ValueError("other must be a RunLengthVector")
        _check_same_length(self.length(), other.length())
        return sum(n * a * b for n, a, b in _overlaps(self._runs, other._runs))

    def _sum_before(self, position: int) -> int:
        """Return the sum of the entries at indices below position."""
        if position == self.length():
            return self._sums[-1]
        r = bisect_right(self._starts, position) - 1  # the run that holds position
        return self._sums[r] + (position - self._starts[r]) * self._runs[r][1]

    def range_sum(self, start: int, stop: int) -> int:
        """Return the sum of the entries from start up to but not including stop.

        Raise ValueError unless 0 <= start <= stop <= length().
        """
        _check_int(start, "start")
        _check_int(stop, "stop")
        if not 0 <= start <= stop <= self.length():
            raise ValueError(f"invalid range [{start}, {stop}) for length {self.length()}")
        return self._sum_before(stop) - self._sum_before(start)

    def dot_with_few_runs(self, runs: Sequence[Run]) -> int:
        """Return the dot product with a vector given as a few (count, value) runs.

        Raise ValueError for an invalid run or for a different length.
        """
        _check_same_length(self.length(), _checked_length(runs))
        total = 0
        position = 0
        for count, value in runs:
            if value != 0:
                total += value * self.range_sum(position, position + count)
            position += count
        return total
