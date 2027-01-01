"""g137: compact storage for a vector with repeated values, and dot products."""

from __future__ import annotations

from bisect import bisect_right
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence

Run = tuple[int, int]  # (value, run length)


def _check_int(number: object, name: str) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(number, bool) or not isinstance(number, int):
        raise ValueError(f"{name} must be an integer, got {number!r}")


def _check_same_length(first: int, second: int) -> None:
    if first != second:
        raise ValueError(f"the vectors have different lengths: {first} and {second}")


def _append_run(runs: list[Run], value: int, count: int) -> None:
    """Add a run at the end, and join it to the last run when the values match."""
    if runs and runs[-1][0] == value:
        runs[-1] = (value, runs[-1][1] + count)
    else:
        runs.append((value, count))


# ---------------------------------------------------------------------------
# Part 1: the storage format. Part 2: the dot product.
# ---------------------------------------------------------------------------


def encode_runs(values: Iterable[int]) -> list[Run]:
    """Return the vector as (value, run length) pairs.

    Neighboring pairs hold different values. Raise ValueError for an entry that
    is not an integer.
    """
    runs: list[Run] = []
    for value in values:
        _check_int(value, "value")
        _append_run(runs, value, 1)
    return runs


def _checked_length(runs: Sequence[Run]) -> int:
    """Check every run and return the length of the full vector."""
    # The callers read the runs again, and a generator would be empty by then.
    if not isinstance(runs, (list, tuple)):
        raise ValueError("runs must be a list or a tuple")
    total = 0
    for run in runs:
        if not isinstance(run, (list, tuple)) or len(run) != 2:
            raise ValueError(f"a run must be a (value, run length) pair, got {run!r}")
        value, count = run
        _check_int(value, "value")
        _check_int(count, "run length")
        if count < 1:
            raise ValueError(f"a run length must be at least 1, got {count}")
        total += count
    return total


def dot_product(first: Sequence[Run], second: Sequence[Run]) -> int:
    """Return the dot product of two vectors given as (value, run length) pairs.

    Raise ValueError for an invalid run or for vectors of different lengths.
    """
    _check_same_length(_checked_length(first), _checked_length(second))
    return _dot(first, second)


def _dot(first: Sequence[Run], second: Sequence[Run]) -> int:
    """Return the dot product of valid runs with equal total lengths."""
    total = 0
    i = j = 0
    left_i = left_j = 0  # entries of the current runs that are not used yet
    value_i = value_j = 0
    while True:
        if left_i == 0:
            if i == len(first):
                return total  # the lengths match, so the other side is done too
            value_i, left_i = first[i]
            i += 1
        if left_j == 0:
            value_j, left_j = second[j]
            j += 1
        overlap = min(left_i, left_j)
        total += value_i * value_j * overlap
        left_i -= overlap
        left_j -= overlap


class RunLengthVector:
    """A fixed vector of integers that is stored in compact form."""

    def __init__(self, values: Iterable[int] = ()) -> None:
        """Store a plain vector. Raise ValueError for a non-integer entry."""
        self._set_runs(encode_runs(values))

    @classmethod
    def from_runs(cls, runs: Sequence[Run]) -> RunLengthVector:
        """Return the vector for (value, run length) pairs.

        Raise ValueError for an invalid run.
        """
        _checked_length(runs)
        joined: list[Run] = []
        for value, count in runs:
            _append_run(joined, value, count)
        vector = cls()
        vector._set_runs(joined)
        return vector

    def _set_runs(self, runs: list[Run]) -> None:
        self._runs = runs
        # Run r starts at _starts[r], and the entries before it add up to
        # _sums[r]. Both lists end with the total.
        self._starts, self._sums = [0], [0]
        for value, count in runs:
            self._starts.append(self._starts[-1] + count)
            self._sums.append(self._sums[-1] + value * count)

    def runs(self) -> list[Run]:
        """Return the (value, run length) pairs, where neighboring values differ."""
        return list(self._runs)

    def length(self) -> int:
        """Return the number of entries of the full vector."""
        return self._starts[-1]

    def dot(self, other: RunLengthVector) -> int:
        """Return the dot product with another RunLengthVector.

        Raise ValueError for another type or a different length.
        """
        if not isinstance(other, RunLengthVector):
            raise ValueError("other must be a RunLengthVector")
        _check_same_length(self.length(), other.length())
        return _dot(self._runs, other._runs)

    def _sum_before(self, position: int) -> int:
        """Return the sum of the entries at indexes below position."""
        r = bisect_right(self._starts, position) - 1
        if r == len(self._runs):  # position is the end of the vector
            return self._sums[-1]
        return self._sums[r] + (position - self._starts[r]) * self._runs[r][0]

    def dot_with_few_runs(self, runs: Sequence[Run]) -> int:
        """Return the dot product with a vector that has only a few runs.

        Raise ValueError for an invalid run or a different length.
        """
        _check_same_length(self.length(), _checked_length(runs))
        total = position = before = 0
        for value, count in runs:
            position += count
            through = self._sum_before(position)
            total += value * (through - before)
            before = through
        return total


# ---------------------------------------------------------------------------
# Variants: other storage formats.
# ---------------------------------------------------------------------------


def encode_sparse(values: Iterable[int]) -> dict[int, int]:
    """Return a dictionary from index to value for the entries that are not zero.

    Raise ValueError for an entry that is not an integer.
    """
    sparse = {}
    for index, value in enumerate(values):
        _check_int(value, "value")
        if value != 0:
            sparse[index] = value
    return sparse


def dot_product_sparse(first: Mapping[int, int], second: Mapping[int, int]) -> int:
    """Return the dot product of two vectors given as index-to-value mappings.

    A missing index means 0. The mappings do not know the vector lengths, so the
    caller must make sure that the lengths are equal.
    """
    if len(first) > len(second):
        first, second = second, first
    return sum(value * second[index] for index, value in first.items() if index in second)


class DefaultVector:
    """A fixed vector stored as its most common value plus the exceptions.

    `default` is the most common value. `changes` maps the index of each other
    entry to its difference from the default.
    """

    def __init__(self, values: Sequence[int]) -> None:
        """Store a plain vector. Raise ValueError for a non-integer entry.

        Among equally common values, the one that appears first is the default.
        """
        for value in values:
            _check_int(value, "value")
        self._length = len(values)
        self.default = Counter(values).most_common(1)[0][0] if values else 0
        self.changes = {index: value - self.default
                        for index, value in enumerate(values) if value != self.default}
        self._change_sum = sum(self.changes.values())

    def length(self) -> int:
        """Return the number of entries of the full vector."""
        return self._length

    def dot(self, other: DefaultVector) -> int:
        """Return the dot product with another DefaultVector.

        Raise ValueError for another type or a different length.
        """
        if not isinstance(other, DefaultVector):
            raise ValueError("other must be a DefaultVector")
        _check_same_length(self._length, other._length)
        return (self._length * self.default * other.default
                + self.default * other._change_sum
                + other.default * self._change_sum
                + dot_product_sparse(self.changes, other.changes))
