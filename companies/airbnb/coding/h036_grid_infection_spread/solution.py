"""Reference solution for h036: grid infection spread with a diagonal follow-up."""

from __future__ import annotations

from typing import Iterator, Sequence

EMPTY = 0
HEALTHY = 1
INFECTED = 2
NEVER = -1

_STRAIGHT = ((-1, 0), (1, 0), (0, -1), (0, 1))
_CORNERS = ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _shape(grid: Sequence[Sequence[int]], allowed: tuple[int, ...]) -> tuple[int, int]:
    """Validate the grid and return (rows, cols)."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for cell in row:
            # type() is used because True == 1 and 1.0 == 1 in Python.
            if type(cell) is not int or cell not in allowed:
                raise ValueError(f"cell must be one of {allowed}, got {cell!r}")
    return rows, cols


def _directions(diagonal: bool) -> tuple[tuple[int, int], ...]:
    """The follow-up changes only this table."""
    if not isinstance(diagonal, bool):
        raise ValueError(f"diagonal must be True or False, got {diagonal!r}")
    return _STRAIGHT + _CORNERS if diagonal else _STRAIGHT


def _neighbors(
    row: int, col: int, rows: int, cols: int, directions: tuple[tuple[int, int], ...]
) -> Iterator[tuple[int, int]]:
    """Yield the cells inside the grid that touch (row, col)."""
    for dr, dc in directions:
        r, c = row + dr, col + dc
        if 0 <= r < rows and 0 <= c < cols:
            yield r, c


def rounds_to_infect_all(grid: Sequence[Sequence[int]], diagonal: bool = False) -> int:
    """Return the number of rounds until no healthy person is left.

    Return -1 when some healthy person can never be infected, and 0 when nobody
    is healthy at the start. The infection moves up, down, left and right, and
    also through corners when diagonal is True. Raise ValueError for rows of
    unequal length, for a cell other than the integers 0, 1 and 2, or for a
    diagonal value that is not a boolean. Do not change the grid.
    """
    table = infection_rounds(grid, diagonal)
    last = 0
    for grid_row, round_row in zip(grid, table):
        for cell, when in zip(grid_row, round_row):
            if cell == HEALTHY and when == NEVER:
                return -1
            last = max(last, when)
    return last


def infection_rounds(
    grid: Sequence[Sequence[int]], diagonal: bool = False
) -> list[list[int]]:
    """Return a table with the round in which each person becomes infected.

    A person who is infected at the start gets 0. An empty cell and a person who
    is never infected get NEVER. The table has the same shape as the grid. The
    diagonal flag and the ValueError cases are the same as in
    rounds_to_infect_all. Do not change the grid.
    """
    rows, cols = _shape(grid, (EMPTY, HEALTHY, INFECTED))
    directions = _directions(diagonal)
    table = [[0 if cell == INFECTED else NEVER for cell in row] for row in grid]
    # All starting patients enter the first layer together.
    frontier = [
        (r, c) for r in range(rows) for c in range(cols) if grid[r][c] == INFECTED
    ]
    current_round = 0
    while frontier:
        current_round += 1
        next_frontier: list[tuple[int, int]] = []
        for row, col in frontier:
            for r, c in _neighbors(row, col, rows, cols, directions):
                if grid[r][c] == HEALTHY and table[r][c] == NEVER:
                    # Mark now, so that no second neighbor adds this person again.
                    table[r][c] = current_round
                    next_frontier.append((r, c))
        frontier = next_frontier
    return table


def largest_outbreak(grid: Sequence[Sequence[int]], diagonal: bool = False) -> int:
    """Return the most people that one first patient can infect in the end.

    The grid holds only 0 (empty) and 1 (healthy). The first patient is one of
    the healthy people and is part of the count. Return 0 when the grid holds no
    person. Raise ValueError for rows of unequal length, for a cell other than
    the integers 0 and 1, or for a diagonal value that is not a boolean. Do not
    change the grid.
    """
    rows, cols = _shape(grid, (EMPTY, HEALTHY))
    directions = _directions(diagonal)
    seen = [[False] * cols for _ in range(rows)]
    best = 0
    for start_row in range(rows):
        for start_col in range(cols):
            if grid[start_row][start_col] == EMPTY or seen[start_row][start_col]:
                continue
            # Everyone in one connected group infects the same set of people,
            # so one walk per group is enough.
            seen[start_row][start_col] = True
            stack = [(start_row, start_col)]
            size = 0
            while stack:
                row, col = stack.pop()
                size += 1
                for r, c in _neighbors(row, col, rows, cols, directions):
                    if grid[r][c] == HEALTHY and not seen[r][c]:
                        seen[r][c] = True
                        stack.append((r, c))
            best = max(best, size)
    return best
