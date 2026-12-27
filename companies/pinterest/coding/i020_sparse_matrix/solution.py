"""Store, print, add and multiply matrices whose cells are mostly zero."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

Triple = tuple[int, int, int]  # (row, column, value)
Cells = dict[tuple[int, int], int]  # (row, column) -> non-zero value


def _is_int(value: object) -> bool:
    """bool is a subclass of int, so it is ruled out by name."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_index(index: object, size: int | None) -> None:
    """Reject a bad index. A size of None means that the limit is unknown."""
    if not _is_int(index) or index < 0 or (size is not None and index >= size):
        raise ValueError(f"index {index!r} is not valid")


def _read_cells(
    triples: Iterable[Triple], rows: int | None = None, cols: int | None = None
) -> Cells:
    """Check every triple and return the non-zero cells."""
    cells: Cells = {}
    seen: set[tuple[int, int]] = set()  # Also remembers cells given as zero.
    for triple in triples:
        try:
            row, col, value = triple
        except (TypeError, ValueError):
            raise ValueError(f"{triple!r} is not a (row, col, value) triple") from None
        _check_index(row, rows)
        _check_index(col, cols)
        if not _is_int(value):
            raise ValueError(f"value {value!r} is not an integer")
        if (row, col) in seen:
            raise ValueError(f"cell {(row, col)} is listed twice")
        seen.add((row, col))
        if value != 0:
            cells[row, col] = value
    return cells


def _sorted_triples(cells: Cells) -> list[Triple]:
    return [(row, col, cells[row, col]) for row, col in sorted(cells)]


def _add_cells(a: Cells, b: Cells) -> Cells:
    total = dict(a)  # A copy, so the operands stay unchanged.
    for key, value in b.items():
        new_value = total.get(key, 0) + value
        if new_value != 0:
            total[key] = new_value
        else:
            del total[key]  # b holds no zeros, so key must have come from a.
    return total


def _multiply_cells(a: Cells, b: Cells) -> Cells:
    # Group b by row. A cell (i, k) of a pairs only with cells (k, j) of b.
    b_by_row: dict[int, list[tuple[int, int]]] = {}
    for (k, j), right in b.items():
        b_by_row.setdefault(k, []).append((j, right))

    total: Cells = {}
    for (i, k), left in a.items():
        for j, right in b_by_row.get(k, ()):
            total[i, j] = total.get((i, j), 0) + left * right
    # A total can pass through zero and leave it again, so filter at the end.
    return {key: value for key, value in total.items() if value != 0}


class SparseMatrix:
    """An integer matrix that keeps only its non-zero cells."""

    def __init__(self, rows: int, cols: int, triples: Iterable[Triple] = ()) -> None:
        """Build a matrix from (row, col, value) triples in any order.

        Raise ValueError for a dimension below one, a cell outside the shape,
        a cell listed twice, or a part that is not an integer.
        """
        if not _is_int(rows) or not _is_int(cols) or rows < 1 or cols < 1:
            raise ValueError("both dimensions must be positive integers")
        self._rows = rows
        self._cols = cols
        self._cells = _read_cells(triples, rows, cols)

    @classmethod
    def from_dense(cls, grid: Sequence[Sequence[int]]) -> SparseMatrix:
        """Return the matrix given by a list of rows.

        Raise ValueError when the grid is empty, has rows of different
        lengths, or holds a value that is not an integer.
        """
        if not grid or not grid[0]:
            raise ValueError("the grid needs at least one row and one column")
        cols = len(grid[0])
        if any(len(row) != cols for row in grid):
            raise ValueError("the grid has rows of different lengths")
        # Drop plain zeros here. The constructor still sees None, False or "".
        triples = (
            (i, j, value)
            for i, row in enumerate(grid)
            for j, value in enumerate(row)
            if not (_is_int(value) and value == 0)
        )
        return cls(len(grid), cols, triples)

    @classmethod
    def _from_cells(cls, rows: int, cols: int, cells: Cells) -> SparseMatrix:
        """Wrap cells that are already clean, without checking them again."""
        matrix = cls(rows, cols)
        matrix._cells = cells
        return matrix

    @property
    def shape(self) -> tuple[int, int]:
        """The pair (number of rows, number of columns)."""
        return self._rows, self._cols

    def get(self, row: int, col: int) -> int:
        """Return the value of one cell. Raise ValueError outside the shape."""
        _check_index(row, self._rows)
        _check_index(col, self._cols)
        return self._cells.get((row, col), 0)

    def triples(self) -> list[Triple]:
        """Return the non-zero cells as (row, col, value), by row then column."""
        return _sorted_triples(self._cells)

    def to_dense(self) -> list[list[int]]:
        """Return the full grid, zeros included, as a new list of rows."""
        grid = [[0] * self._cols for _ in range(self._rows)]
        for (row, col), value in self._cells.items():
            grid[row][col] = value
        return grid

    def __str__(self) -> str:
        """Return the full grid as text: one line per row, one space between values."""
        return "\n".join(" ".join(map(str, row)) for row in self.to_dense())

    def add(self, other: SparseMatrix) -> SparseMatrix:
        """Return self + other as a new matrix.

        Raise ValueError when the shapes differ, and TypeError when other is
        not a SparseMatrix.
        """
        if not isinstance(other, SparseMatrix):
            raise TypeError("other must be a SparseMatrix")
        if self.shape != other.shape:
            raise ValueError(f"cannot add shapes {self.shape} and {other.shape}")
        return self._from_cells(*self.shape, _add_cells(self._cells, other._cells))

    def multiply(self, other: SparseMatrix) -> SparseMatrix:
        """Return the matrix product self x other as a new matrix.

        Raise ValueError when the columns of self do not equal the rows of
        other, and TypeError when other is not a SparseMatrix.
        """
        if not isinstance(other, SparseMatrix):
            raise TypeError("other must be a SparseMatrix")
        if self._cols != other._rows:
            raise ValueError(f"cannot multiply shapes {self.shape} and {other.shape}")
        cells = _multiply_cells(self._cells, other._cells)
        return self._from_cells(self._rows, other._cols, cells)


def add_triples(a: Iterable[Triple], b: Iterable[Triple]) -> list[Triple]:
    """Return the non-zero cells of a + b as triples, by row then column.

    Both inputs are (row, col, value) triples in any order. The shapes are
    assumed to be equal. Raise ValueError for a negative index, a cell listed
    twice in one input, or a part that is not an integer.
    """
    return _sorted_triples(_add_cells(_read_cells(a), _read_cells(b)))


def multiply_triples(a: Iterable[Triple], b: Iterable[Triple]) -> list[Triple]:
    """Return the non-zero cells of the matrix product a x b as triples.

    The result is ordered by row then column. Both inputs are
    (row, col, value) triples in any order. The shapes are assumed to fit.
    Raise ValueError for a negative index, a cell listed twice in one input,
    or a part that is not an integer.
    """
    return _sorted_triples(_multiply_cells(_read_cells(a), _read_cells(b)))
