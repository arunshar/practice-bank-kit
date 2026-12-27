"""Longest safe straight move for a robot on a board with lasers."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from typing import Sequence


def solution(
    num_rows: int,
    num_cols: int,
    cur_row: int,
    cur_col: int,
    laser_coordinates: Sequence[Sequence[int]],
) -> int:
    """Return the most steps the robot can take in one straight direction.

    Coordinates start at 1. Each laser makes its whole row and its whole column
    unsafe. The start cell is protected and does not count as a step.
    Raise ValueError for a board side below 1, for a start or a laser off the
    board, and for a laser entry that does not have exactly two numbers.
    """
    _check_board(num_rows, num_cols)
    _check_cell(num_rows, num_cols, cur_row, cur_col, "start")

    # The nearest blocked line on each side. The board edge acts like a blocked
    # line just outside the board, so one formula covers both cases.
    up, down = 0, num_rows + 1
    left, right = 0, num_cols + 1
    row_unsafe = col_unsafe = False

    for laser_row, laser_col in laser_coordinates:
        _check_cell(num_rows, num_cols, laser_row, laser_col, "laser")
        if laser_row < cur_row:
            up = max(up, laser_row)
        elif laser_row > cur_row:
            down = min(down, laser_row)
        else:
            row_unsafe = True
        if laser_col < cur_col:
            left = max(left, laser_col)
        elif laser_col > cur_col:
            right = min(right, laser_col)
        else:
            col_unsafe = True

    return _best_steps(
        cur_row, cur_col, up, down, left, right, row_unsafe, col_unsafe
    )


def max_safe_steps_unprotected(
    num_rows: int,
    num_cols: int,
    cur_row: int,
    cur_col: int,
    laser_coordinates: Sequence[Sequence[int]],
) -> int:
    """Return the most safe steps when the start cell has no protection.

    Return 0 when a laser covers the start row or the start column. Otherwise
    the rules and the ValueError cases are the same as for `solution`.
    """
    # This call also validates the input before the early return below.
    protected_answer = solution(
        num_rows, num_cols, cur_row, cur_col, laser_coordinates
    )
    for laser_row, laser_col in laser_coordinates:
        if laser_row == cur_row or laser_col == cur_col:
            return 0
    return protected_answer


def max_safe_steps_grid(grid: Sequence[str]) -> int:
    """Return the most steps from S in one straight direction on a text grid.

    S is the protected start, # is a wall, L is a laser and . is an empty cell.
    A laser makes its whole row and column unsafe, even behind a wall. The robot
    stops before a wall, an unsafe cell or the edge of the grid.
    Raise ValueError for an empty grid, rows of different lengths, an unknown
    character, or a number of S cells other than one.
    """
    if not grid or not grid[0]:
        raise ValueError("the grid must have at least one row and one column")
    num_rows, num_cols = len(grid), len(grid[0])

    starts: list[tuple[int, int]] = []
    laser_rows: set[int] = set()
    laser_cols: set[int] = set()
    for r, row in enumerate(grid):
        if len(row) != num_cols:
            raise ValueError("all grid rows must have the same length")
        if not set(row) <= set("S#L."):
            raise ValueError("the grid may hold only S, #, L and .")
        for c, cell in enumerate(row):
            if cell == "L":
                laser_rows.add(r)
                laser_cols.add(c)
            elif cell == "S":
                starts.append((r, c))
    if len(starts) != 1:
        raise ValueError("the grid must hold exactly one S")

    start_row, start_col = starts[0]
    best = 0
    for d_row, d_col in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        r, c = start_row + d_row, start_col + d_col
        steps = 0
        while (
            0 <= r < num_rows
            and 0 <= c < num_cols
            and grid[r][c] != "#"
            and r not in laser_rows
            and c not in laser_cols
        ):
            steps += 1
            r += d_row
            c += d_col
        best = max(best, steps)
    return best


def max_safe_steps_from_text(text: str) -> int:
    """Return the answer for a text grid whose first line is "R C".

    The next R lines are the grid rows, each with C characters.
    Raise ValueError when the header is not two positive ASCII numbers, when the
    rows do not match the header, or when `max_safe_steps_grid` would raise it.
    """
    # Split by line, so that a grid row with a gap in it is not read as two rows.
    lines = [line.strip(" \t\r") for line in text.strip(" \t\r\n").split("\n")]
    header = lines[0].split()
    if len(header) != 2:
        raise ValueError("the first line must hold R and C")
    num_rows, num_cols = _parse_size(header[0]), _parse_size(header[1])
    grid = lines[1:]
    if len(grid) != num_rows or any(len(row) != num_cols for row in grid):
        raise ValueError("the grid rows do not match the header")
    return max_safe_steps_grid(grid)


def max_safe_steps_many(
    num_rows: int,
    num_cols: int,
    laser_coordinates: Sequence[Sequence[int]],
    starts: Sequence[Sequence[int]],
) -> list[int]:
    """Return the `solution` answer for each (row, col) start, in input order.

    The board and the lasers are the same for every start.
    Raise ValueError in the same cases as `solution`.
    """
    _check_board(num_rows, num_cols)
    for laser_row, laser_col in laser_coordinates:
        _check_cell(num_rows, num_cols, laser_row, laser_col, "laser")
    rows = sorted({row for row, _ in laser_coordinates})
    cols = sorted({col for _, col in laser_coordinates})

    answers: list[int] = []
    for row, col in starts:
        _check_cell(num_rows, num_cols, row, col, "start")
        up, down, row_unsafe = _neighbors(rows, row, num_rows)
        left, right, col_unsafe = _neighbors(cols, col, num_cols)
        answers.append(
            _best_steps(row, col, up, down, left, right, row_unsafe, col_unsafe)
        )
    return answers


def _best_steps(
    row: int, col: int, up: int, down: int, left: int, right: int,
    row_unsafe: bool, col_unsafe: bool,
) -> int:
    """Combine the four gaps. An unsafe start line blocks moves along it."""
    vertical = 0 if col_unsafe else max(row - up - 1, down - row - 1)
    horizontal = 0 if row_unsafe else max(col - left - 1, right - col - 1)
    return max(vertical, horizontal)


def _neighbors(lines: list[int], position: int, size: int) -> tuple[int, int, bool]:
    """Return the nearest line below, the nearest above, and whether one matches."""
    low = bisect_left(lines, position)
    high = bisect_right(lines, position)
    before = lines[low - 1] if low > 0 else 0
    after = lines[high] if high < len(lines) else size + 1
    return before, after, low != high


def _check_board(num_rows: int, num_cols: int) -> None:
    if num_rows < 1 or num_cols < 1:
        raise ValueError("the board needs at least one row and one column")


def _check_cell(num_rows: int, num_cols: int, row: int, col: int, name: str) -> None:
    if not (1 <= row <= num_rows and 1 <= col <= num_cols):
        raise ValueError(f"the {name} ({row}, {col}) is off the board")


def _parse_size(token: str) -> int:
    # str.isdigit accepts digits outside ASCII, so compare with the ten digits.
    if any(ch not in "0123456789" for ch in token) or int(token) < 1:
        raise ValueError(f"bad board size: {token!r}")
    return int(token)
