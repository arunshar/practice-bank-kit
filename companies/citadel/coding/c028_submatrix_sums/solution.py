"""c028: Matrix pass that keeps the border, then sums of k by k blocks."""
from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterable, Iterator, Sequence

Matrix = list[list[int]]


def _check_matrix(matrix: Sequence[Sequence[int]]) -> tuple[int, int]:
    """Return (rows, columns), or raise ValueError for a bad shape."""
    if not matrix or not matrix[0]:
        raise ValueError("the matrix needs at least one row and one column")
    width = len(matrix[0])
    if any(len(row) != width for row in matrix):
        raise ValueError("all rows must have the same length")
    return len(matrix), width


def _is_int(value: object) -> bool:
    """True for a real integer. bool is a subclass of int, so rule it out."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_size(k: int) -> None:
    if not _is_int(k) or k < 1:
        raise ValueError(f"k must be an integer of at least 1, not {k!r}")


def _prefix_table(matrix: Sequence[Sequence[int]]) -> Matrix:
    """Build P, where P[r][c] is the sum of the first r rows and first c columns.

    P has one extra row and one extra column of zeros, so no query needs a
    special case at the top or left edge.
    """
    width = len(matrix[0])
    table = [[0] * (width + 1)]
    for row in matrix:
        above = table[-1]
        current = [0] * (width + 1)
        running = 0  # sum of this row so far
        for c, value in enumerate(row):
            running += value
            current[c + 1] = above[c + 1] + running
        table.append(current)
    return table


def _area(table: Matrix, top: int, left: int, bottom: int, right: int) -> int:
    """Sum of rows top..bottom-1 and columns left..right-1 (half-open)."""
    return (table[bottom][right] - table[top][right]
            - table[bottom][left] + table[top][left])


# ---------------------------------------------------------------- task 1
def apply_to_inner(matrix: Matrix, rule: Callable[[int], int]) -> None:
    """Replace every cell that is not on the border with rule(old value), in place.

    The first and last rows and columns stay unchanged. Raise ValueError for an
    empty matrix or for rows of different lengths.
    """
    rows, cols = _check_matrix(matrix)
    # Both ranges are empty when the matrix is too thin to have an inside.
    for r in range(1, rows - 1):
        for c in range(1, cols - 1):
            matrix[r][c] = rule(matrix[r][c])


# ---------------------------------------------------------------- task 2
def block_sums(matrix: Sequence[Sequence[int]], k: int) -> Matrix:
    """Return the sum of every k by k block, without changing the matrix.

    Entry [r][c] belongs to the block whose top left cell is (r, c). Return []
    when no block fits. Raise ValueError for a bad matrix or a bad k.
    """
    rows, cols = _check_matrix(matrix)
    _check_size(k)
    if k > rows or k > cols:
        return []
    table = _prefix_table(matrix)
    return [[_area(table, r, c, r + k, c + k) for c in range(cols - k + 1)]
            for r in range(rows - k + 1)]


# ------------------------------------------------------------- variant 1
def replace_with_block_sums(matrix: Matrix, k: int) -> None:
    """Replace each cell with the sum of the k by k block centred on it, in place.

    All sums use the original values. A cell whose centred block does not fit
    stays unchanged. Raise ValueError for a bad matrix, a bad k or an even k.
    """
    _check_matrix(matrix)
    _check_size(k)
    if k % 2 == 0:
        raise ValueError("k must be odd, because an even block has no centre cell")
    half = k // 2
    # Every sum is finished before the first write, so no sum sees a new value.
    for r, sums in enumerate(block_sums(matrix, k)):
        matrix[r + half][half:half + len(sums)] = sums


# ------------------------------------------------------------- variant 2
def tile_sums(matrix: Sequence[Sequence[int]], k: int) -> Matrix:
    """Return the sums of the side by side k by k tiles, from the top left corner.

    Ignore leftover rows and columns that cannot fill a tile. Return [] when no
    tile fits. Raise ValueError for a bad matrix or a bad k.
    """
    rows, cols = _check_matrix(matrix)
    _check_size(k)
    if k > rows or k > cols:
        return []
    # Tiles share no cells, so adding each one directly reads a cell once.
    return [[sum(sum(matrix[r][left:left + k]) for r in range(top, top + k))
             for left in range(0, cols - k + 1, k)]
            for top in range(0, rows - k + 1, k)]


# ------------------------------------------------------------- variant 3
def largest_block(matrix: Sequence[Sequence[int]], k: int) -> tuple[int, int, int] | None:
    """Return (total, row, column) of the k by k block with the largest sum.

    The position is the top left cell. Equal sums go to the smallest row, then
    to the smallest column. Return None when no block fits. Raise ValueError for
    a bad matrix or a bad k.
    """
    best: tuple[int, int, int] | None = None
    for r, sums in enumerate(block_sums(matrix, k)):
        for c, total in enumerate(sums):
            if best is None or total > best[0]:  # strict, so the first one wins
                best = (total, r, c)
    return best


# ------------------------------------------------------------- variant 4
def block_sum_rows(rows: Iterable[Sequence[int]], k: int) -> Iterator[list[int]]:
    """Yield the rows of block_sums(matrix, k) while the matrix rows arrive.

    Yield each result row as soon as its last input row has been read. Raise
    ValueError at once for a bad k, and on reading an empty row or a row whose
    length differs from the first.
    """
    _check_size(k)  # outside the generator, so that it runs at call time
    return _stream(rows, k)


def _stream(rows: Iterable[Sequence[int]], k: int) -> Iterator[list[int]]:
    recent: deque[tuple[int, ...]] = deque()  # at most k rows
    column: list[int] = []  # column[c] is the sum of column c over `recent`
    for incoming in rows:
        row = tuple(incoming)  # a copy, in case the caller reuses its buffer
        if not row:
            raise ValueError("a row needs at least one column")
        if not column:
            column = [0] * len(row)
        if len(row) != len(column):
            raise ValueError("all rows must have the same length")
        if k > len(row):
            continue  # no block fits, so store nothing and only check shapes
        if len(recent) == k:  # drop the oldest row first, so at most k are stored
            for c, value in enumerate(recent.popleft()):
                column[c] -= value
        recent.append(row)
        for c, value in enumerate(row):
            column[c] += value
        if len(recent) == k:
            window = sum(column[:k])
            sums = [window]
            for c in range(k, len(column)):
                window += column[c] - column[c - k]
                sums.append(window)
            yield sums


# ------------------------------------------------------------- variant 5
class RectangleSums:
    """Answer sum queries for any rectangle of a fixed matrix.

    Later changes to the original matrix do not affect the answers.
    """

    def __init__(self, matrix: Sequence[Sequence[int]]) -> None:
        """Prepare the matrix. Raise ValueError for a bad shape."""
        self._rows, self._cols = _check_matrix(matrix)
        self._table = _prefix_table(matrix)

    def total(self, top: int, left: int, bottom: int, right: int) -> int:
        """Return the sum of the rectangle, with all four edges included.

        Raise ValueError when an index is outside the matrix or not an integer,
        or when top > bottom or left > right.
        """
        if not all(_is_int(i) for i in (top, left, bottom, right)):
            raise ValueError("indices must be integers")
        if not (0 <= top <= bottom < self._rows and 0 <= left <= right < self._cols):
            raise ValueError("the rectangle is empty or outside the matrix")
        return _area(self._table, top, left, bottom + 1, right + 1)
