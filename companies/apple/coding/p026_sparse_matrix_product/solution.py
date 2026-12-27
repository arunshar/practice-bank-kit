"""Products of matrices whose cells are mostly zero, in three input formats."""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Iterable, Sequence

Dense = list[list[int]]
Shape = tuple[int, int]
Entry = tuple[int, int, int]  # (row, column, value)


def _is_int(value: object) -> bool:
    """bool is a subclass of int, so it is ruled out by name."""
    return isinstance(value, int) and not isinstance(value, bool)


def _dense_shape(matrix: Sequence[Sequence[int]], name: str) -> Shape:
    """Check a dense matrix and return (rows, columns)."""
    if not matrix or not matrix[0]:
        raise ValueError(f"{name} needs at least one row and one column")
    width = len(matrix[0])
    for row in matrix:
        if len(row) != width:
            raise ValueError(f"{name} has rows of different lengths")
        if not all(_is_int(value) for value in row):
            raise ValueError(f"{name} holds a value that is not an integer")
    return len(matrix), width


def _check_shape(shape: Shape, name: str) -> Shape:
    rows, cols = shape
    if not _is_int(rows) or not _is_int(cols) or rows < 1 or cols < 1:
        raise ValueError(f"{name} needs two positive integer dimensions")
    return rows, cols


def _clean_entries(shape: Shape, entries: Iterable[Entry], name: str) -> list[Entry]:
    """Check every entry, then return the nonzero ones in the order given."""
    rows, cols = shape
    seen: set[tuple[int, int]] = set()
    kept: list[Entry] = []
    for row, col, value in entries:
        if not (_is_int(row) and _is_int(col) and _is_int(value)):
            raise ValueError(f"{name} has an entry that is not made of integers")
        # A negative index would silently read from the end of a Python list.
        if not (0 <= row < rows and 0 <= col < cols):
            raise ValueError(f"{name} has an entry outside its shape")
        if (row, col) in seen:
            raise ValueError(f"{name} lists the same cell twice")
        seen.add((row, col))
        if value != 0:
            kept.append((row, col, value))
    return kept


def _check_inner(a_cols: int, b_rows: int) -> None:
    if a_cols != b_rows:
        raise ValueError("the columns of a must match the rows of b")


def multiply(a: Sequence[Sequence[int]], b: Sequence[Sequence[int]]) -> Dense:
    """Return the matrix product of a and b as a new list of rows.

    Raise ValueError when a matrix is empty or ragged, holds a value that is
    not an integer, or when the two shapes do not fit together.
    """
    a_rows, a_cols = _dense_shape(a, "a")
    b_rows, b_cols = _dense_shape(b, "b")
    _check_inner(a_cols, b_rows)

    # Keep only the nonzero cells of each row of b.
    b_nonzero = [[(j, v) for j, v in enumerate(row) if v != 0] for row in b]

    # Build each output row separately, so that no two rows share one list.
    product = [[0] * b_cols for _ in range(a_rows)]
    for a_row, out_row in zip(a, product):
        for t, left in enumerate(a_row):
            if left == 0:
                continue
            for j, right in b_nonzero[t]:
                out_row[j] += left * right
    return product


def multiply_entries(
    a_shape: Shape,
    a_entries: Iterable[Entry],
    b_shape: Shape,
    b_entries: Iterable[Entry],
) -> list[Entry]:
    """Return the nonzero cells of the product as (row, column, value) tuples.

    The result is sorted by row and then by column. Input entries may come in
    any order. Raise ValueError for a dimension below one, a cell outside its
    shape, a repeated cell, a part that is not an integer, or two shapes that
    do not fit together.
    """
    a_shape = _check_shape(a_shape, "a")
    b_shape = _check_shape(b_shape, "b")
    _check_inner(a_shape[1], b_shape[0])

    # Only rows that hold something get a key, so the dimensions cost nothing.
    a_by_row: dict[int, list[tuple[int, int]]] = {}
    for i, t, value in _clean_entries(a_shape, a_entries, "a"):
        a_by_row.setdefault(i, []).append((t, value))
    b_by_row: dict[int, list[tuple[int, int]]] = {}
    for t, j, value in _clean_entries(b_shape, b_entries, "b"):
        b_by_row.setdefault(t, []).append((j, value))

    result: list[Entry] = []
    for i in sorted(a_by_row):
        totals: dict[int, int] = {}
        for t, left in a_by_row[i]:
            for j, right in b_by_row.get(t, ()):
                totals[j] = totals.get(j, 0) + left * right
        # Terms can cancel, so test each finished total and not each term.
        result.extend((i, j, totals[j]) for j in sorted(totals) if totals[j] != 0)
    return result


class SparseMatrix:
    """An integer matrix that keeps only its nonzero cells."""

    # Private layout (compressed sparse row). The nonzero cells of row i sit at
    # positions _starts[i] up to, but not including, _starts[i + 1] of the two
    # parallel lists _columns and _values. Columns rise inside each row.

    def __init__(self, rows: int, cols: int, entries: Iterable[Entry]) -> None:
        """Build a matrix from (row, column, value) tuples in any order.

        Raise ValueError for a dimension below one, a cell outside the shape,
        a repeated cell, or a part that is not an integer.
        """
        shape = _check_shape((rows, cols), "the matrix")
        self._store(shape, sorted(_clean_entries(shape, entries, "the matrix")))

    def _store(self, shape: Shape, ordered: list[Entry]) -> None:
        """Fill the three lists from clean entries sorted by row and column."""
        self.shape = shape
        self._starts = [0] * (shape[0] + 1)
        self._columns = [col for _, col, _ in ordered]
        self._values = [value for _, _, value in ordered]
        for row, _, _ in ordered:
            self._starts[row + 1] += 1  # First hold the count of each row.
        for row in range(shape[0]):
            self._starts[row + 1] += self._starts[row]  # Then a running sum.

    @classmethod
    def from_dense(cls, matrix: Sequence[Sequence[int]]) -> SparseMatrix:
        """Return a SparseMatrix equal to a list of rows.

        Raise ValueError when the input is empty, ragged or not all integers.
        """
        rows, cols = _dense_shape(matrix, "the matrix")
        entries = [
            (i, j, value)
            for i, row in enumerate(matrix)
            for j, value in enumerate(row)
            if value != 0
        ]
        return cls(rows, cols, entries)

    def to_dense(self) -> Dense:
        """Return the full matrix as a new list of rows, zeros included."""
        rows, cols = self.shape
        dense = [[0] * cols for _ in range(rows)]
        for row, col, value in self.entries():
            dense[row][col] = value
        return dense

    def entries(self) -> list[Entry]:
        """Return the nonzero cells sorted by row and then by column."""
        return [
            (row, self._columns[p], self._values[p])
            for row in range(self.shape[0])
            for p in range(self._starts[row], self._starts[row + 1])
        ]

    def nonzero_count(self) -> int:
        """Return how many cells are not zero."""
        return len(self._values)

    def get(self, row: int, col: int) -> int:
        """Return the value of one cell. Raise ValueError outside the shape."""
        rows, cols = self.shape
        if not (_is_int(row) and _is_int(col)):
            raise ValueError("a cell needs two integer indices")
        if not (0 <= row < rows and 0 <= col < cols):
            raise ValueError("the cell lies outside the matrix")
        end = self._starts[row + 1]
        p = bisect_left(self._columns, col, self._starts[row], end)
        return self._values[p] if p < end and self._columns[p] == col else 0

    def multiply(self, other: SparseMatrix) -> SparseMatrix:
        """Return the product of this matrix and other as a new SparseMatrix.

        Raise ValueError when the two shapes do not fit together.
        """
        _check_inner(self.shape[1], other.shape[0])
        ordered: list[Entry] = []
        for i in range(self.shape[0]):
            totals: dict[int, int] = {}
            for p in range(self._starts[i], self._starts[i + 1]):
                t, left = self._columns[p], self._values[p]
                for q in range(other._starts[t], other._starts[t + 1]):
                    j = other._columns[q]
                    totals[j] = totals.get(j, 0) + left * other._values[q]
            ordered.extend((i, j, totals[j]) for j in sorted(totals) if totals[j] != 0)
        # The entries are already clean and sorted, so skip the public checks.
        product = SparseMatrix.__new__(SparseMatrix)
        product._store((self.shape[0], other.shape[1]), ordered)
        return product
