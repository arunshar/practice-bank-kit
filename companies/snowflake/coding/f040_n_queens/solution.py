"""f040: N-Queens. Place n queens on an n by n board so that no two attack each other."""
from __future__ import annotations

from collections.abc import Iterable, Iterator

# All searches fill one row at a time, so they go only n + 1 calls deep. Python's default
# limit of 1000 frames matters only for n near 1000, far beyond what a full search can finish.


def _is_int(value: object) -> bool:
    """True for a real integer. Python treats True and False as integers, so exclude them."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_size(n: int) -> None:
    if not _is_int(n) or n < 1:
        raise ValueError(f"n must be an integer of at least 1, got {n!r}")


def _boards(n: int) -> Iterator[list[str]]:
    """Yield the boards one at a time, trying the columns of each row from left to right."""
    queen_column: list[int] = []  # queen_column[r] is the column of the queen in row r
    used_columns: set[int] = set()
    used_sums: set[int] = set()  # row + column is constant on a "/" diagonal
    used_differences: set[int] = set()  # row - column is constant on a "\" diagonal

    def fill(row: int) -> Iterator[list[str]]:
        if row == n:
            # The strings are new objects, so later changes to queen_column cannot alter them.
            yield ["." * column + "Q" + "." * (n - column - 1) for column in queen_column]
            return
        for column in range(n):
            if (
                column in used_columns
                or row + column in used_sums
                or row - column in used_differences
            ):
                continue
            # Choose this cell.
            queen_column.append(column)
            used_columns.add(column)
            used_sums.add(row + column)
            used_differences.add(row - column)
            # Explore the rows below.
            yield from fill(row + 1)
            # Undo the choice.
            queen_column.pop()
            used_columns.remove(column)
            used_sums.remove(row + column)
            used_differences.remove(row - column)

    return fill(0)


def solve_n_queens(n: int) -> list[list[str]]:
    """Return every board as a list of n strings that use "Q" and "."."""
    _check_size(n)
    return list(_boards(n))


def first_board(n: int) -> list[str] | None:
    """Return the first board of the full result, or None when no board exists."""
    _check_size(n)
    return next(_boards(n), None)


def _count(n: int, blocked_in_row: list[int]) -> int:
    """Count placements with bit masks. Bit c of every mask stands for column c.

    down_left and down_right hold the cells of the current row that queens above attack
    along "/" and "\\" diagonals.
    """
    full = (1 << n) - 1

    def fill(row: int, columns: int, down_left: int, down_right: int) -> int:
        if row == n:
            return 1
        total = 0
        free = full & ~(columns | down_left | down_right | blocked_in_row[row])
        while free:
            bit = free & -free  # the lowest free column
            free ^= bit
            total += fill(
                row + 1,
                columns | bit,
                (down_left | bit) >> 1,  # a "/" attack moves to column c - 1
                ((down_right | bit) << 1) & full,  # a "\" attack moves to column c + 1
            )
        return total

    return fill(0, 0, 0, 0)


def count_queens(n: int) -> int:
    """Return the number of boards."""
    _check_size(n)
    return _count(n, [0] * n)


def count_queens_blocked(n: int, blocked: Iterable[tuple[int, int]]) -> int:
    """Return the number of boards with no queen on a blocked (row, column) cell."""
    _check_size(n)
    blocked_in_row = [0] * n
    for row, column in blocked:
        # Check the range here. A negative row would silently index from the end of the list.
        if not (_is_int(row) and _is_int(column) and 0 <= row < n and 0 <= column < n):
            raise ValueError(f"cell ({row!r}, {column!r}) is not on a board of size {n}")
        blocked_in_row[row] |= 1 << column
    return _count(n, blocked_in_row)
