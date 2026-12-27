"""Longest safe straight move for a robot on a board with row and column lasers.

A straight move is limited only by the nearest blocked line on each side, so the
coordinate versions work on lines and never build the board.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from typing import Sequence

DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def solution(
    num_rows: int,
    num_cols: int,
    cur_row: int,
    cur_col: int,
    laser_coordinates: Sequence[Sequence[int]],
) -> int:
    """Return the most steps the robot can take in one straight direction.

    Runs in O(K) time and O(1) extra space for K lasers.
    """
    _validate_board(num_rows, num_cols)
    _validate_cell(num_rows, num_cols, cur_row, cur_col, "start")

    # Lines just outside the board stand in for the edges.
    up, down = 0, num_rows + 1
    left, right = 0, num_cols + 1
    row_covered = False
    col_covered = False

    for laser_row, laser_col in laser_coordinates:
        _validate_cell(num_rows, num_cols, laser_row, laser_col, "laser")
        if laser_row < cur_row:
            up = max(up, laser_row)
        elif laser_row > cur_row:
            down = min(down, laser_row)
        else:
            row_covered = True
        if laser_col < cur_col:
            left = max(left, laser_col)
        elif laser_col > cur_col:
            right = min(right, laser_col)
        else:
            col_covered = True

    return _longest_move(
        (up, cur_row, down), (left, cur_col, right), row_covered, col_covered
    )


def max_safe_steps_unprotected(
    num_rows: int,
    num_cols: int,
    cur_row: int,
    cur_col: int,
    laser_coordinates: Sequence[Sequence[int]],
) -> int:
    """Return the most safe steps when the start cell has no protection."""
    # Solve first so that every laser is validated.
    steps = solution(num_rows, num_cols, cur_row, cur_col, laser_coordinates)
    if any(row == cur_row or col == cur_col for row, col in laser_coordinates):
        return 0
    return steps


def max_safe_steps_grid(grid: Sequence[str]) -> int:
    """Return the most steps from S in one straight direction on a text grid.

    S is the start, # is a wall, L is a laser and . is an empty cell.
    Runs in O(R * C) time.
    """
    if not grid or not grid[0]:
        raise ValueError("the grid must not be empty")
    num_rows, num_cols = len(grid), len(grid[0])

    start: tuple[int, int] | None = None
    laser_rows: set[int] = set()
    laser_cols: set[int] = set()
    for r, line in enumerate(grid):
        if len(line) != num_cols:
            raise ValueError("all grid rows must have the same length")
        for c, cell in enumerate(line):
            if cell == "S":
                if start is not None:
                    raise ValueError("the grid must hold exactly one S")
                start = (r, c)
            elif cell == "L":
                laser_rows.add(r)
                laser_cols.add(c)
            elif cell not in "#.":
                raise ValueError(f"unknown grid character: {cell!r}")
    if start is None:
        raise ValueError("the grid must hold exactly one S")

    start_row, start_col = start
    if start_row in laser_rows or start_col in laser_cols:
        return 0

    best = 0
    for d_row, d_col in DIRECTIONS:
        steps = 0
        r, c = start_row + d_row, start_col + d_col
        while 0 <= r < num_rows and 0 <= c < num_cols:
            if grid[r][c] == "#" or r in laser_rows or c in laser_cols:
                break
            steps += 1
            r += d_row
            c += d_col
        best = max(best, steps)
    return best


def max_safe_steps_from_text(text: str) -> int:
    """Parse an "R C" header and R grid rows, then solve the grid."""
    lines = [line.strip(" \t\r") for line in text.strip(" \t\r\n").split("\n")]
    header = lines[0].split()
    if len(header) != 2:
        raise ValueError("the first line must hold R and C")
    num_rows, num_cols = (_parse_side(token) for token in header)
    grid = lines[1:]
    if len(grid) != num_rows or any(len(line) != num_cols for line in grid):
        raise ValueError("the grid rows do not match the header")
    return max_safe_steps_grid(grid)


def max_safe_steps_many(
    num_rows: int,
    num_cols: int,
    laser_coordinates: Sequence[Sequence[int]],
    starts: Sequence[Sequence[int]],
) -> list[int]:
    """Return the `solution` answer for each start, in input order.

    Sorts the distinct laser lines once and uses binary search for each start,
    for O(K log K + Q log K) time with K lasers and Q starts.
    """
    _validate_board(num_rows, num_cols)
    for row, col in laser_coordinates:
        _validate_cell(num_rows, num_cols, row, col, "laser")
    laser_rows = sorted({row for row, _ in laser_coordinates})
    laser_cols = sorted({col for _, col in laser_coordinates})

    answers: list[int] = []
    for row, col in starts:
        _validate_cell(num_rows, num_cols, row, col, "start")
        up, down = _nearest_lines(laser_rows, row, num_rows)
        left, right = _nearest_lines(laser_cols, col, num_cols)
        answers.append(
            _longest_move(
                (up, row, down),
                (left, col, right),
                row in laser_rows,
                col in laser_cols,
            )
        )
    return answers


def _nearest_lines(lines: list[int], position: int, size: int) -> tuple[int, int]:
    """Return the closest line strictly before and strictly after `position`."""
    i = bisect_left(lines, position)
    j = bisect_right(lines, position)
    before = lines[i - 1] if i > 0 else 0
    after = lines[j] if j < len(lines) else size + 1
    return before, after


def _longest_move(
    row_limits: tuple[int, int, int],
    col_limits: tuple[int, int, int],
    row_covered: bool,
    col_covered: bool,
) -> int:
    """Return the best gap, given (before, position, after) on each axis."""
    up, row, down = row_limits
    left, col, right = col_limits
    vertical = 0 if row_covered else max(row - up, down - row) - 1
    horizontal = 0 if col_covered else max(col - left, right - col) - 1
    return max(vertical, horizontal)


def _validate_board(num_rows: int, num_cols: int) -> None:
    if num_rows < 1 or num_cols < 1:
        raise ValueError("the board needs at least one row and one column")


def _validate_cell(
    num_rows: int, num_cols: int, row: int, col: int, name: str
) -> None:
    if not (1 <= row <= num_rows and 1 <= col <= num_cols):
        raise ValueError(f"the {name} ({row}, {col}) is off the board")


def _parse_side(token: str) -> int:
    if not (token.isascii() and token.isdigit()) or int(token) < 1:
        raise ValueError(f"bad board size: {token!r}")
    return int(token)
