"""Nearest DashMart distances on a neighborhood grid.

A breadth-first search starts from every DashMart at the same time, so each cell
is settled the first time it is reached. The whole table is built in O(R * C)
time and space, and location queries are answered from that table.
"""
from __future__ import annotations

import math
from collections import deque
from collections.abc import Iterable, Sequence

DASHMART = "d"
OBSTACLE = "x"
FLOOR = "."

OBSTACLE_AS_OPEN = "as_open"
OBSTACLE_AS_UNREACHABLE = "as_unreachable"

Grid = Sequence[Sequence[str]]
Number = int | float

_CELLS = (DASHMART, OBSTACLE, FLOOR)
_RULES = (OBSTACLE_AS_OPEN, OBSTACLE_AS_UNREACHABLE)
_DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _validate_grid(grid: Grid) -> tuple[int, int]:
    """Return (rows, columns), or raise ValueError for a malformed grid."""
    if isinstance(grid, str):
        raise ValueError("grid must be a list of rows, not a single string")
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for r, row in enumerate(grid):
        if len(row) != cols:
            raise ValueError(f"row {r} has length {len(row)}, expected {cols}")
        for c, cell in enumerate(row):
            if cell not in _CELLS:
                raise ValueError(f"unknown cell {cell!r} at ({r}, {c})")
    return rows, cols


def _validate_options(unreachable: Number, obstacle_rule: str) -> None:
    """Raise ValueError for an ambiguous sentinel or an unknown obstacle rule."""
    if unreachable >= 0 and unreachable != math.inf:
        raise ValueError("unreachable must be negative or math.inf")
    if obstacle_rule not in _RULES:
        raise ValueError(f"unknown obstacle_rule {obstacle_rule!r}")


def _validate_locations(
    locations: Iterable[tuple[int, int]], rows: int, cols: int
) -> None:
    """Raise ValueError if any location is not a whole-number cell inside the grid."""
    for r, c in locations:
        if type(r) is not int or type(c) is not int:
            raise ValueError(f"location ({r!r}, {c!r}) must hold whole numbers")
        if not (0 <= r < rows and 0 <= c < cols):
            raise ValueError(f"location ({r}, {c}) is outside the grid")


def _search(grid: Grid, rows: int, cols: int) -> list[list[int | None]]:
    """Run the multi-source search. Cells that are never reached stay None."""
    steps: list[list[int | None]] = [[None] * cols for _ in range(rows)]
    queue: deque[tuple[int, int]] = deque()
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == DASHMART:
                steps[r][c] = 0
                queue.append((r, c))

    while queue:
        r, c = queue.popleft()
        for dr, dc in _DIRECTIONS:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue
            if steps[nr][nc] is not None:
                continue
            steps[nr][nc] = steps[r][c] + 1
            if grid[nr][nc] != OBSTACLE:
                queue.append((nr, nc))
    return steps


def nearest_dashmart_grid(
    grid: Grid,
    unreachable: Number = -1,
    obstacle_rule: str = OBSTACLE_AS_OPEN,
) -> list[list[Number]]:
    """Return a same-shaped grid with the fewest steps from each cell to any DashMart.

    Cells with no route get `unreachable`, and `obstacle_rule` selects the value of
    obstacle cells. Raise ValueError for a malformed grid or option.
    """
    rows, cols = _validate_grid(grid)
    _validate_options(unreachable, obstacle_rule)
    steps = _search(grid, rows, cols)
    hide_obstacles = obstacle_rule == OBSTACLE_AS_UNREACHABLE

    result: list[list[Number]] = []
    for r in range(rows):
        out_row: list[Number] = []
        for c in range(cols):
            value = steps[r][c]
            if value is None or (hide_obstacles and grid[r][c] == OBSTACLE):
                out_row.append(unreachable)
            else:
                out_row.append(value)
        result.append(out_row)
    return result


def nearest_dashmart_queries(
    grid: Grid,
    locations: Iterable[tuple[int, int]],
    unreachable: Number = -1,
    obstacle_rule: str = OBSTACLE_AS_OPEN,
) -> list[Number]:
    """Return the fewest steps to any DashMart for each (row, column) location.

    Answers follow the input order and use the same contract as the grid version.
    Raise ValueError for a location outside the grid.
    """
    table = nearest_dashmart_grid(grid, unreachable, obstacle_rule)
    rows = len(table)
    cols = len(table[0]) if rows else 0
    _validate_locations(locations, rows, cols)
    return [table[r][c] for r, c in locations]


if __name__ == "__main__":
    for line in nearest_dashmart_grid(["d..x.", ".xx.x", "...d."]):
        print(*(f"{value:2}" for value in line))
