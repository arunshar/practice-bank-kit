"""l034: Sparse vector and sparse matrix products."""

from __future__ import annotations

import math
from bisect import bisect_left
from typing import Iterable, Iterator, Sequence, Union

Number = Union[int, float]


def _check_dimension(size: int) -> int:
    """Return size, or raise ValueError when it is not a nonnegative int."""
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ValueError(f"a dimension must be a nonnegative int, got {size!r}")
    return size


def _check_index(index: int, size: int) -> int:
    """Return index, or raise ValueError when it is outside 0..size-1."""
    if isinstance(index, bool) or not isinstance(index, int):
        raise ValueError(f"an index must be an int, got {index!r}")
    if not 0 <= index < size:
        raise ValueError(f"index {index} is outside 0..{size - 1}")
    return index


def _check_value(value: Number) -> Number:
    """Return value, or raise ValueError when it is not a finite number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"a value must be an int or a float, got {value!r}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("a value must be finite")
    return value


# ---------- base problem: cells change one by one ----------

class SparseVector:
    """A vector of fixed length. Every cell starts at zero and can be set at any time."""

    def __init__(self, length: int) -> None:
        """Start with all cells at zero. Raise ValueError for a bad length."""
        self._length = _check_dimension(length)
        self._cells: dict[int, Number] = {}  # index -> value, nonzero cells only

    @property
    def length(self) -> int:
        """The number of cells, zeros included."""
        return self._length

    def set(self, idx: int, val: Number) -> None:
        """Replace the value at idx. Raise ValueError for a bad index or value."""
        _check_index(idx, self._length)
        if _check_value(val) != 0:
            self._cells[idx] = val
        else:
            self._cells.pop(idx, None)  # A stored zero would waste memory.

    def get(self, idx: int) -> Number:
        """Return the value at idx, which is 0 for a cell that was never set."""
        return self._cells.get(_check_index(idx, self._length), 0)

    def entries(self) -> list[tuple[int, Number]]:
        """Return the nonzero (index, value) pairs in increasing index order."""
        return sorted(self._cells.items())

    def dot(self, other: SparseVector) -> Number:
        """Return the sum of self[i] * other[i] over all positions.

        Return 0 when no position is nonzero in both vectors. Raise
        ValueError when the lengths differ.
        """
        if self._length != other._length:
            raise ValueError("the vectors have different lengths")
        small, large = self._cells, other._cells
        if len(small) > len(large):
            small, large = large, small
        total: Number = 0
        for index, value in small.items():
            if index in large:
                total += value * large[index]
        return total


class SparseMatrix:
    """A matrix of fixed shape. Every cell starts at zero and can be set at any time."""

    def __init__(self, rows: int, cols: int) -> None:
        """Start with all cells at zero. Raise ValueError for a bad dimension."""
        self._shape = (_check_dimension(rows), _check_dimension(cols))
        # row -> {column -> value}. Zero cells and empty rows are never stored.
        self._rows: dict[int, dict[int, Number]] = {}

    @property
    def shape(self) -> tuple[int, int]:
        """The pair (number of rows, number of columns)."""
        return self._shape

    def set(self, r: int, c: int, val: Number) -> None:
        """Replace the value at row r, column c. Raise ValueError for a bad index or value."""
        _check_index(r, self._shape[0])
        _check_index(c, self._shape[1])
        if _check_value(val) != 0:
            self._rows.setdefault(r, {})[c] = val
        elif r in self._rows:
            self._rows[r].pop(c, None)
            if not self._rows[r]:
                del self._rows[r]

    def get(self, r: int, c: int) -> Number:
        """Return the value at row r, column c, which is 0 for a cell that was never set."""
        _check_index(r, self._shape[0])
        _check_index(c, self._shape[1])
        return self._rows[r].get(c, 0) if r in self._rows else 0

    def entries(self) -> list[tuple[int, int, Number]]:
        """Return the nonzero (row, column, value) triples in order of row and then column."""
        return [(r, c, v) for r in sorted(self._rows) for c, v in sorted(self._rows[r].items())]

    def matmul(self, other: SparseMatrix) -> SparseMatrix:
        """Return the matrix product self * other as a new SparseMatrix.

        Raise ValueError when the number of columns of self differs from the
        number of rows of other.
        """
        if self._shape[1] != other._shape[0]:
            raise ValueError("the shapes do not match")
        result = SparseMatrix(self._shape[0], other._shape[1])
        for r, row in self._rows.items():
            # Row r of the product is the sum of self[r][k] * (row k of other).
            sums: dict[int, Number] = {}
            for k, factor in row.items():
                if k in other._rows:
                    for c, value in other._rows[k].items():
                        sums[c] = sums.get(c, 0) + factor * value
            # Sums can cancel to zero, so filter after adding everything.
            kept = {c: v for c, v in sums.items() if v != 0}
            if kept:
                result._rows[r] = kept
        return result

    def to_csr(self) -> tuple[list[Number], list[int], list[int]]:
        """Variant 1: Return (data, indices, indptr).

        The cells of row r are data[indptr[r]:indptr[r + 1]], and indices holds
        their columns in increasing order. indptr has one more item than the
        matrix has rows.
        """
        data: list[Number] = []
        indices: list[int] = []
        indptr = [0]
        for r in range(self._shape[0]):
            for c, v in sorted(self._rows.get(r, {}).items()):
                indices.append(c)
                data.append(v)
            indptr.append(len(data))
        return data, indices, indptr


# ---------- practice variants: read-only objects in compressed form ----------

class CompressedVector:
    """A fixed vector of numbers that keeps only its nonzero cells."""

    # _indices is strictly increasing, and _values is parallel to it.

    def __init__(self, values: Iterable[Number]) -> None:
        """Build the vector from all of its values, zeros included.

        Raise ValueError for a value that is not an int or a finite float.
        """
        indices: list[int] = []
        kept: list[Number] = []
        length = 0
        for value in values:
            if _check_value(value) != 0:
                indices.append(length)
                kept.append(value)
            length += 1
        self._set(length, indices, kept)

    def _set(self, length: int, indices: list[int], values: list[Number]) -> None:
        self._length = length
        self._indices = indices
        self._values = values

    @classmethod
    def _trusted(
        cls, length: int, indices: list[int], values: list[Number]
    ) -> CompressedVector:
        """Wrap parallel lists that are already sorted and free of zeros."""
        vector = cls.__new__(cls)
        vector._set(length, indices, values)
        return vector

    @classmethod
    def from_entries(
        cls, length: int, entries: Iterable[tuple[int, Number]]
    ) -> CompressedVector:
        """Build a vector of the given length from (index, value) pairs.

        The pairs may come in any order, and cells that are not named are
        zero. Raise ValueError for a bad length, index or value, and for an
        index that appears twice.
        """
        _check_dimension(length)
        checked = [(_check_index(i, length), _check_value(v)) for i, v in entries]
        checked.sort(key=lambda pair: pair[0])
        for (before, _), (after, _) in zip(checked, checked[1:]):
            if before == after:
                raise ValueError(f"index {after} appears twice")
        kept = [(i, v) for i, v in checked if v != 0]
        return cls._trusted(length, [i for i, _ in kept], [v for _, v in kept])

    @property
    def length(self) -> int:
        """The number of cells, zeros included."""
        return self._length

    def entries(self) -> list[tuple[int, Number]]:
        """Return the nonzero (index, value) pairs in increasing index order."""
        return list(zip(self._indices, self._values))

    def dot(self, other: CompressedVector) -> Number:
        """Return the sum of self[i] * other[i] over all positions.

        Return 0 when no position is nonzero in both vectors. Raise
        ValueError when the lengths differ.
        """
        if self._length != other._length:
            raise ValueError("the vectors have different lengths")
        a, b = self._indices, other._indices
        total: Number = 0
        i = j = 0
        # The smaller current index has no partner left, so it can be skipped.
        while i < len(a) and j < len(b):
            if a[i] < b[j]:
                i += 1
            elif a[i] > b[j]:
                j += 1
            else:
                total += self._values[i] * other._values[j]
                i += 1
                j += 1
        return total


def dot_uneven(first: CompressedVector, second: CompressedVector) -> Number:
    """Return the same number as first.dot(second).

    Either vector may have far more nonzero cells than the other. Raise
    ValueError when the lengths differ.
    """
    small, large = first, second
    if len(small._indices) > len(large._indices):
        small, large = large, small
    # A search costs about log2(k_large) steps. Use it only when it is cheaper
    # than walking through both lists.
    k_small, k_large = len(small._indices), len(large._indices)
    if (
        first._length != second._length
        or k_small * k_large.bit_length() >= k_small + k_large
    ):
        return first.dot(second)
    total: Number = 0
    start = 0
    for index, value in zip(small._indices, small._values):
        # Both lists are sorted, so the search never has to go back.
        start = bisect_left(large._indices, index, start)
        if start == k_large:
            break
        if large._indices[start] == index:
            total += value * large._values[start]
    return total


class CompressedMatrix:
    """A fixed matrix of numbers that keeps only its nonzero cells."""

    # Compressed rows, without the empty ones:
    #   _row_ids  row numbers that have a nonzero cell, strictly increasing
    #   _starts   row _row_ids[s] owns positions _starts[s] to _starts[s+1]-1
    #   _columns  column of each cell, strictly increasing inside one row
    #   _values   value of each cell, parallel to _columns

    def __init__(self, rows: Sequence[Sequence[Number]]) -> None:
        """Build the matrix from all of its rows, zeros included.

        An empty list gives a matrix of shape (0, 0). Raise ValueError when
        the rows have different lengths, and for a value that is not an int
        or a finite float.
        """
        num_cols = len(rows[0]) if rows else 0
        self._begin(len(rows), num_cols)
        for row_id, row in enumerate(rows):
            if len(row) != num_cols:
                raise ValueError("the rows have different lengths")
            self._append_row(
                row_id, [(c, v) for c, v in enumerate(row) if _check_value(v) != 0]
            )

    def _begin(self, num_rows: int, num_cols: int) -> None:
        """Start as a zero matrix, ready for _append_row calls."""
        self._shape = (num_rows, num_cols)
        self._row_ids: list[int] = []
        self._starts: list[int] = [0]
        self._columns: list[int] = []
        self._values: list[Number] = []

    def _append_row(self, row_id: int, cells: list[tuple[int, Number]]) -> None:
        """Add sorted nonzero cells as a row below all rows added so far."""
        if cells:
            self._row_ids.append(row_id)
            self._columns.extend(c for c, _ in cells)
            self._values.extend(v for _, v in cells)
            self._starts.append(len(self._columns))

    @classmethod
    def _zero(cls, num_rows: int, num_cols: int) -> CompressedMatrix:
        matrix = cls.__new__(cls)
        matrix._begin(num_rows, num_cols)
        return matrix

    @classmethod
    def from_entries(
        cls,
        num_rows: int,
        num_cols: int,
        entries: Iterable[tuple[int, int, Number]],
    ) -> CompressedMatrix:
        """Build a num_rows by num_cols matrix from (row, column, value) triples.

        The triples may come in any order, and cells that are not named are
        zero. Raise ValueError for a bad dimension, index or value, and for a
        coordinate that appears twice.
        """
        _check_dimension(num_rows)
        _check_dimension(num_cols)
        checked = [
            (_check_index(r, num_rows), _check_index(c, num_cols), _check_value(v))
            for r, c, v in entries
        ]
        checked.sort(key=lambda cell: cell[:2])
        for before, after in zip(checked, checked[1:]):
            if before[:2] == after[:2]:
                raise ValueError(f"coordinate {after[:2]} appears twice")
        matrix = cls._zero(num_rows, num_cols)
        position = 0
        while position < len(checked):
            row_id = checked[position][0]
            cells: list[tuple[int, Number]] = []
            while position < len(checked) and checked[position][0] == row_id:
                _, column, value = checked[position]
                if value != 0:
                    cells.append((column, value))
                position += 1
            matrix._append_row(row_id, cells)
        return matrix

    @property
    def shape(self) -> tuple[int, int]:
        """The pair (number of rows, number of columns)."""
        return self._shape

    def entries(self) -> list[tuple[int, int, Number]]:
        """Return the nonzero (row, column, value) triples.

        They come in increasing order of row and then column.
        """
        return [
            (row_id, self._columns[p], self._values[p])
            for slot, row_id in enumerate(self._row_ids)
            for p in range(self._starts[slot], self._starts[slot + 1])
        ]

    def multiply(self, other: CompressedMatrix) -> CompressedMatrix:
        """Return the matrix product self * other as a new CompressedMatrix.

        Raise ValueError when the number of columns of self differs from the
        number of rows of other.
        """
        rows = product_rows(self, other)
        result = CompressedMatrix._zero(self._shape[0], other._shape[1])
        for row_id, cells in rows:
            result._append_row(row_id, cells)
        return result

    def multiply_vector(self, vector: CompressedVector) -> CompressedVector:
        """Return the product self * vector as a CompressedVector.

        Raise ValueError when the number of columns differs from the length
        of the vector.
        """
        if self._shape[1] != vector._length:
            raise ValueError("the shapes do not match")
        weight = dict(zip(vector._indices, vector._values))
        indices: list[int] = []
        values: list[Number] = []
        for slot, row_id in enumerate(self._row_ids):
            total: Number = 0
            for p in range(self._starts[slot], self._starts[slot + 1]):
                if self._columns[p] in weight:
                    total += self._values[p] * weight[self._columns[p]]
            if total != 0:
                indices.append(row_id)
                values.append(total)
        return CompressedVector._trusted(self._shape[0], indices, values)


def product_rows(
    left: CompressedMatrix, right: CompressedMatrix
) -> Iterator[tuple[int, list[tuple[int, Number]]]]:
    """Return an iterator over the nonzero rows of left * right.

    Each item is (row, cells), where cells lists the nonzero (column, value)
    pairs in increasing column order. Rows come in increasing order, and a row
    with no nonzero cell is left out. Raise ValueError at the call when the
    shapes do not match.
    """
    if left._shape[1] != right._shape[0]:
        raise ValueError("the shapes do not match")
    # A generator body runs only at the first next(), so the check above has to
    # live outside of it.
    return _generate_rows(left, right)


def _generate_rows(
    left: CompressedMatrix, right: CompressedMatrix
) -> Iterator[tuple[int, list[tuple[int, Number]]]]:
    slot_of_row = {row_id: slot for slot, row_id in enumerate(right._row_ids)}
    for left_slot, row_id in enumerate(left._row_ids):
        # Row i of the product is the sum of left[i][k] * (row k of right).
        sums: dict[int, Number] = {}
        for p in range(left._starts[left_slot], left._starts[left_slot + 1]):
            slot = slot_of_row.get(left._columns[p])
            if slot is None:
                continue
            factor = left._values[p]
            for q in range(right._starts[slot], right._starts[slot + 1]):
                column = right._columns[q]
                sums[column] = sums.get(column, 0) + factor * right._values[q]
        # Sums can cancel to zero, so filter after adding everything.
        cells = sorted((c, v) for c, v in sums.items() if v != 0)
        if cells:
            yield row_id, cells
