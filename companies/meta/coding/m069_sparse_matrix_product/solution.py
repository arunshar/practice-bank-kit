"""m069: multiply sparse matrices, with vector, entry-list and compressed-row forms."""

from __future__ import annotations

from bisect import bisect_left
from typing import Iterable, Sequence

Matrix = list[list[int]]
Shape = tuple[int, int]
Entry = tuple[int, int, int]


def _check_size(size: int, name: str) -> None:
    if type(size) is not int or size < 1:
        raise ValueError(f"{name} must be an integer of at least 1")


def _check_index(index: int, size: int, name: str) -> None:
    # A negative index would silently read from the end of a Python list.
    if type(index) is not int or not 0 <= index < size:
        raise ValueError(f"{name} {index!r} is outside 0..{size - 1}")


def _check_matrix(matrix: Sequence[Sequence[int]], name: str) -> Shape:
    if not matrix or not matrix[0]:
        raise ValueError(f"{name} needs at least one row and one column")
    width = len(matrix[0])
    if any(len(row) != width for row in matrix):
        raise ValueError(f"{name} has rows of different lengths")
    return len(matrix), width


def multiply(a: Sequence[Sequence[int]], b: Sequence[Sequence[int]]) -> Matrix:
    """Return the matrix product of a and b as a new full list of rows.

    Raise ValueError for an empty or ragged matrix, or when the number of
    columns of a differs from the number of rows of b.
    """
    _, a_cols = _check_matrix(a, "a")
    b_rows, b_cols = _check_matrix(b, "b")
    if a_cols != b_rows:
        raise ValueError("columns of a must equal rows of b")

    # Scan b once and keep only the nonzero (column, value) pairs of each row.
    b_nonzero = [[(j, y) for j, y in enumerate(row) if y != 0] for row in b]

    product: Matrix = []
    for a_row in a:
        out = [0] * b_cols
        for t, x in enumerate(a_row):
            if x == 0:
                continue
            # a[i][t] scales row t of b, and the result adds into output row i.
            for j, y in b_nonzero[t]:
                out[j] += x * y
        product.append(out)
    return product


class SparseVector:
    """A fixed-length vector of integers in which most values are 0."""

    def __init__(self, values: Sequence[int]) -> None:
        """Build the vector from a full list. Raise ValueError if it is empty."""
        _check_size(len(values), "length")
        self._length = len(values)
        self._indices = [i for i, x in enumerate(values) if x != 0]
        self._values = [values[i] for i in self._indices]

    @classmethod
    def from_pairs(cls, length: int, pairs: Iterable[tuple[int, int]]) -> SparseVector:
        """Build a vector of the given length from (index, value) pairs.

        Pairs may come in any order, and values at a repeated index are added.
        Raise ValueError for a length below 1 or an index outside the vector.
        """
        _check_size(length, "length")
        totals: dict[int, int] = {}
        for index, value in pairs:
            _check_index(index, length, "index")
            totals[index] = totals.get(index, 0) + value
        vector = cls.__new__(cls)
        vector._length = length
        vector._indices = sorted(i for i, x in totals.items() if x != 0)
        vector._values = [totals[i] for i in vector._indices]
        return vector

    def dot(self, other: SparseVector) -> int:
        """Return the dot product. Raise ValueError if the lengths differ."""
        if self._length != other._length:
            raise ValueError("vectors must have the same length")
        short, long = self, other
        if len(short._indices) > len(long._indices):
            short, long = long, short
        p, q = len(short._indices), len(long._indices)
        # Searching costs about p * log2(q). Walking both lists costs p + q.
        if p * q.bit_length() < p + q:
            return short._dot_by_search(long)
        return short._dot_by_merge(long)

    def _dot_by_merge(self, other: SparseVector) -> int:
        total = i = j = 0
        while i < len(self._indices) and j < len(other._indices):
            left, right = self._indices[i], other._indices[j]
            if left == right:
                total += self._values[i] * other._values[j]
                i += 1
                j += 1
            elif left < right:
                i += 1
            else:
                j += 1
        return total

    def _dot_by_search(self, longer: SparseVector) -> int:
        total = position = 0
        for index, value in zip(self._indices, self._values):
            # Indices rise, so each search can start where the last one ended.
            position = bisect_left(longer._indices, index, position)
            if position == len(longer._indices):
                break
            if longer._indices[position] == index:
                total += value * longer._values[position]
        return total


def _group_by_row(
    shape: Shape, entries: Iterable[Entry], name: str
) -> dict[int, dict[int, int]]:
    """Map each used row to its nonzero {column: value}, adding repeated positions."""
    rows: dict[int, dict[int, int]] = {}
    for row, column, value in entries:
        _check_index(row, shape[0], f"{name} row")
        _check_index(column, shape[1], f"{name} column")
        if value != 0:
            cells = rows.setdefault(row, {})
            cells[column] = cells.get(column, 0) + value
    # Repeated positions can cancel. Dropping those zeros here keeps the later
    # work proportional to the number of truly nonzero products.
    return {
        row: {column: value for column, value in cells.items() if value != 0}
        for row, cells in rows.items()
    }


def multiply_entries(
    a_shape: Shape, a_entries: Iterable[Entry], b_shape: Shape, b_entries: Iterable[Entry]
) -> list[Entry]:
    """Return the nonzero (row, column, value) entries of the product.

    The result is sorted by row and then by column. Input entries may come in
    any order, and values at a repeated position are added. Raise ValueError
    for a dimension below 1, shapes that do not match, or an index out of range.
    """
    for shape, name in ((a_shape, "a"), (b_shape, "b")):
        _check_size(shape[0], f"rows of {name}")
        _check_size(shape[1], f"columns of {name}")
    if a_shape[1] != b_shape[0]:
        raise ValueError("columns of a must equal rows of b")

    a_rows = _group_by_row(a_shape, a_entries, "a")
    b_rows = _group_by_row(b_shape, b_entries, "b")

    result: list[Entry] = []
    for i in sorted(a_rows):
        totals: dict[int, int] = {}
        for t, x in a_rows[i].items():
            for j, y in b_rows.get(t, {}).items():
                totals[j] = totals.get(j, 0) + x * y
        # Products can cancel, so the zero test has to come after the sums.
        result.extend((i, j, totals[j]) for j in sorted(totals) if totals[j] != 0)
    return result


def compressed_rows_times_vector(
    row_starts: Sequence[int],
    columns: Sequence[int],
    values: Sequence[int],
    vector: Sequence[int],
) -> list[int]:
    """Return the product of a compressed-row matrix and a full vector.

    Row i holds the stored values at positions row_starts[i] up to but not
    including row_starts[i + 1]. The matrix has len(vector) columns. Raise
    ValueError when the arrays are inconsistent or a column is out of range.
    """
    _check_size(len(vector), "vector length")
    if len(row_starts) < 2:
        raise ValueError("the matrix needs at least one row")
    if len(columns) != len(values):
        raise ValueError("columns and values must have the same length")
    if row_starts[0] != 0 or row_starts[-1] != len(values):
        raise ValueError("row_starts must begin at 0 and end at the value count")
    if any(row_starts[i] > row_starts[i + 1] for i in range(len(row_starts) - 1)):
        raise ValueError("row_starts must never decrease")
    for column in columns:
        _check_index(column, len(vector), "column")

    return [
        sum(values[p] * vector[columns[p]] for p in range(row_starts[i], row_starts[i + 1]))
        for i in range(len(row_starts) - 1)
    ]
