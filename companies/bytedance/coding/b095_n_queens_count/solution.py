"""b095: N-Queens II, count the ways to place n queens that do not attack each other.

Every counting function keeps three bit masks for the row that it is about to fill.
Bit c of a mask stands for column c of that row.

  columns     columns that already hold a queen
  down_left   cells of this row that a queen above attacks along a "/" diagonal
  down_right  cells of this row that a queen above attacks along a "\\" diagonal

A step to the next row shifts the two diagonal masks by one bit in opposite directions.
A "/" attack moves to column c - 1, which is a right shift. A "\\" attack moves to column
c + 1, which is a left shift.

The recursive functions go n + 1 calls deep. Python's default limit is 1000 frames, so they
raise RecursionError only for n near 1000, where the count would not finish anyway.
"""
from __future__ import annotations

from collections.abc import Iterable


def _is_int(value: object) -> bool:
    """True for a real integer. Python treats True and False as integers, so exclude them."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_size(n: int) -> None:
    if not _is_int(n) or n < 1:
        raise ValueError(f"n must be an integer of at least 1, got {n!r}")


def _count_from(full: int, columns: int, down_left: int, down_right: int) -> int:
    """Count the ways to fill the remaining rows. `full` has one bit set per column."""
    if columns == full:  # n columns are used, so all n rows have a queen
        return 1
    total = 0
    free = full & ~(columns | down_left | down_right)
    while free:
        bit = free & -free  # the lowest free column
        free ^= bit
        total += _count_from(
            full,
            columns | bit,
            (down_left | bit) >> 1,
            ((down_right | bit) << 1) & full,  # bits that leave the board are dropped
        )
    return total


def count_queens(n: int) -> int:
    """Return the number of ways to place n queens on an n by n board (base problem)."""
    _check_size(n)
    return _count_from((1 << n) - 1, 0, 0, 0)


def count_queens_symmetric(n: int) -> int:
    """Return the same number with about half of the search, by left-right mirror symmetry."""
    _check_size(n)
    full = (1 << n) - 1

    def with_first_queen(column: int) -> int:
        bit = 1 << column
        return _count_from(full, bit, bit >> 1, (bit << 1) & full)

    # The mirror of a board whose first queen is in the left half has it in the right half.
    total = 2 * sum(with_first_queen(column) for column in range(n // 2))
    if n % 2 == 1:  # the middle column is its own mirror, so count it once
        total += with_first_queen(n // 2)
    return total


def count_queens_iterative(n: int) -> int:
    """Return the same number with an explicit stack in place of recursion."""
    _check_size(n)
    full = (1 << n) - 1
    total = 0
    stack = [(0, 0, 0)]  # (columns, down_left, down_right) of boards still to extend
    while stack:
        columns, down_left, down_right = stack.pop()
        if columns == full:
            total += 1
            continue
        free = full & ~(columns | down_left | down_right)
        while free:
            bit = free & -free
            free ^= bit
            stack.append(
                (columns | bit, (down_left | bit) >> 1, ((down_right | bit) << 1) & full)
            )
    return total


def list_placements(n: int) -> list[list[int]]:
    """Return every placement as a list whose entry r is the queen's column in row r.

    Columns are tried from left to right, so the placements come in lexicographic order.
    """
    _check_size(n)
    placements: list[list[int]] = []
    chosen: list[int] = []
    used_columns: set[int] = set()
    used_sums: set[int] = set()  # row + column is constant on a "/" diagonal
    used_differences: set[int] = set()  # row - column is constant on a "\" diagonal

    def fill(row: int) -> None:
        if row == n:
            placements.append(chosen.copy())  # copy, because `chosen` keeps changing
            return
        for column in range(n):
            if (
                column in used_columns
                or row + column in used_sums
                or row - column in used_differences
            ):
                continue
            chosen.append(column)
            used_columns.add(column)
            used_sums.add(row + column)
            used_differences.add(row - column)
            fill(row + 1)
            chosen.pop()
            used_columns.remove(column)
            used_sums.remove(row + column)
            used_differences.remove(row - column)

    fill(0)
    return placements


def count_queens_blocked(n: int, blocked: Iterable[tuple[int, int]]) -> int:
    """Count placements in which no queen stands on a blocked (row, column) cell.

    A blocked cell cannot hold a queen, but queens still attack across it.
    """
    _check_size(n)
    full = (1 << n) - 1
    blocked_in_row = [0] * n
    for row, column in blocked:
        # Check the range here. A negative row would silently index from the end of the list.
        if not (_is_int(row) and _is_int(column) and 0 <= row < n and 0 <= column < n):
            raise ValueError(f"cell ({row!r}, {column!r}) is not on a board of size {n}")
        blocked_in_row[row] |= 1 << column

    def fill(row: int, columns: int, down_left: int, down_right: int) -> int:
        if row == n:
            return 1
        total = 0
        free = full & ~(columns | down_left | down_right | blocked_in_row[row])
        while free:
            bit = free & -free
            free ^= bit
            total += fill(
                row + 1, columns | bit, (down_left | bit) >> 1, ((down_right | bit) << 1) & full
            )
        return total

    return fill(0, 0, 0, 0)
