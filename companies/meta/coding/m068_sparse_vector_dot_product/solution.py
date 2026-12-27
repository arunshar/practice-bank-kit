"""Dot products of mostly zero integer vectors, and a matrix version."""

from __future__ import annotations

from typing import Iterable, Sequence


def _is_plain_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


class SparseVector:
    """A stored integer vector that can compute dot products."""

    def __init__(self, nums: Sequence[int]) -> None:
        """Store the vector nums. Later edits to nums have no effect."""
        self._length = len(nums)
        self._values = {i: value for i, value in enumerate(nums) if value != 0}

    def dot_product(self, other: SparseVector) -> int:
        """Return the dot product with another SparseVector.

        Raise ValueError when the lengths differ.
        """
        if self._length != other._length:
            raise ValueError("vectors must have the same length")
        small, large = self._values, other._values
        if len(small) > len(large):
            small, large = large, small
        # A missing index means that the other factor is zero.
        return sum(value * large.get(i, 0) for i, value in small.items())

    def dot_product_dense(self, nums: Sequence[int]) -> int:
        """Return the dot product with an ordinary list of integers.

        Raise ValueError when the lengths differ.
        """
        if self._length != len(nums):
            raise ValueError("vectors must have the same length")
        return sum(value * nums[i] for i, value in self._values.items())


class TupleVector:
    """A stored integer vector given by (index, value) tuples."""

    def __init__(self, length: int, pairs: Iterable[tuple[int, int]]) -> None:
        """Store a vector of the given length. Unlisted positions are zero.

        The pairs may come in any order. Raise ValueError for a bad length,
        and for an index that is repeated, out of range or not an integer.
        """
        if not _is_plain_int(length) or length < 0:
            raise ValueError("length must be a nonnegative integer")
        checked = []
        for index, value in pairs:
            if not _is_plain_int(index) or not 0 <= index < length:
                raise ValueError(f"index {index!r} is not in the vector")
            checked.append((index, value))
        checked.sort(key=lambda pair: pair[0])
        for left, right in zip(checked, checked[1:]):
            if left[0] == right[0]:
                raise ValueError(f"index {left[0]} appears more than once")
        self._length = length
        self._pairs = tuple(pair for pair in checked if pair[1] != 0)

    @classmethod
    def from_dense(cls, nums: Sequence[int]) -> TupleVector:
        """Return the TupleVector for an ordinary list of integers."""
        return cls(len(nums), ((i, v) for i, v in enumerate(nums) if v != 0))

    @property
    def pairs(self) -> tuple[tuple[int, int], ...]:
        """Return the nonzero (index, value) tuples in increasing index order."""
        return self._pairs

    def dot_product(self, other: TupleVector) -> int:
        """Return the dot product with another TupleVector.

        Raise ValueError when the lengths differ.
        """
        if self._length != other._length:
            raise ValueError("vectors must have the same length")
        small, large = self._pairs, other._pairs
        if len(small) > len(large):
            small, large = large, small
        # bit_length bounds the number of halving steps in one search.
        search_cost = len(small) * len(large).bit_length()
        if search_cost < len(small) + len(large):
            return _dot_by_search(small, large)
        return _dot_by_merge(small, large)


def _dot_by_merge(
    a: tuple[tuple[int, int], ...], b: tuple[tuple[int, int], ...]
) -> int:
    """Walk both sorted pair lists together."""
    total = i = j = 0
    while i < len(a) and j < len(b):
        index_a, value_a = a[i]
        index_b, value_b = b[j]
        if index_a == index_b:
            total += value_a * value_b
            i += 1
            j += 1
        elif index_a < index_b:
            i += 1
        else:
            j += 1
    return total


def _dot_by_search(
    small: tuple[tuple[int, int], ...], large: tuple[tuple[int, int], ...]
) -> int:
    """Binary search the long list for each index of the short list."""
    total = 0
    start = 0  # Every entry before start has an index that is too small.
    for index, value in small:
        low, high = start, len(large)
        while low < high:
            middle = (low + high) // 2
            if large[middle][0] < index:
                low = middle + 1
            else:
                high = middle
        if low == len(large):
            break  # All later indices are larger still, so none can match.
        if large[low][0] == index:
            total += value * large[low][1]
        start = low
    return total


def _check_matrix(matrix: Sequence[Sequence[int]]) -> None:
    if not matrix or not matrix[0]:
        raise ValueError("a matrix needs at least one row and one column")
    if any(len(row) != len(matrix[0]) for row in matrix):
        raise ValueError("all rows must have the same length")


def multiply_matrices(
    a: Sequence[Sequence[int]], b: Sequence[Sequence[int]]
) -> list[list[int]]:
    """Return the matrix product of a and b as a new list of rows.

    Raise ValueError for an empty or ragged matrix, or when the column count
    of a differs from the row count of b.
    """
    _check_matrix(a)
    _check_matrix(b)
    if len(a[0]) != len(b):
        raise ValueError("columns of a must equal rows of b")
    b_rows = [[(j, v) for j, v in enumerate(row) if v != 0] for row in b]
    result = []
    for row in a:
        out = [0] * len(b[0])
        for k, factor in enumerate(row):
            if factor != 0:
                # Row k of b contributes factor times itself to this row.
                for j, value in b_rows[k]:
                    out[j] += factor * value
        result.append(out)
    return result
