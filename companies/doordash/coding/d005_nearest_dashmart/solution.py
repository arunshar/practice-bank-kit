"""Distance to the nearest DashMart on a grid: reference solution.

One breadth-first search starts from every DashMart at once. A second search
that ignores obstacles supplies the obstacle values when the contract asks for them.
"""
from __future__ import annotations

import math
from collections import deque
from collections.abc import Iterable, Sequence

DASHMART = "d"
OBSTACLE = "x"
FLOOR = "."

# The two contracts for the value of an obstacle cell.
OBSTACLE_AS_OPEN = "as_open"
OBSTACLE_AS_UNREACHABLE = "as_unreachable"

Grid = Sequence[Sequence[str]]
Number = int | float


def _check_grid(grid: Grid) -> tuple[int, int]:
    """Return (rows, columns), or raise ValueError for a malformed grid."""
    if isinstance(grid, str):
        raise ValueError("grid must be a list of rows, not one string")
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for r, row in enumerate(grid):
        if len(row) != cols:
            raise ValueError(f"row {r} has length {len(row)}, expected {cols}")
        for c, cell in enumerate(row):
            if cell not in (DASHMART, OBSTACLE, FLOOR):
                raise ValueError(f"unknown cell {cell!r} at ({r}, {c})")
    return rows, cols


def _check_contract(unreachable: Number, obstacle_rule: str) -> None:
    # NaN fails both comparisons, so it is rejected too.
    if not (unreachable < 0 or unreachable == math.inf):
        raise ValueError("unreachable must be negative or math.inf")
    if obstacle_rule not in (OBSTACLE_AS_OPEN, OBSTACLE_AS_UNREACHABLE):
        raise ValueError(f"unknown obstacle_rule {obstacle_rule!r}")


def _steps_from_dashmarts(
    grid: Grid, rows: int, cols: int, through_obstacles: bool
) -> list[list[int | None]]:
    """Multi-source BFS. A cell that the search never reaches stays None."""
    steps: list[list[int | None]] = [[None] * cols for _ in range(rows)]
    queue: deque[tuple[int, int]] = deque()

    # Every DashMart enters at distance 0 before the search starts.
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == DASHMART:
                steps[r][c] = 0
                queue.append((r, c))

    while queue:
        r, c = queue.popleft()
        next_steps = steps[r][c] + 1
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue
            if steps[nr][nc] is not None:
                continue  # an earlier visit was at least as short
            if grid[nr][nc] == OBSTACLE and not through_obstacles:
                continue
            # Mark on entry to the queue, so no cell is queued twice.
            steps[nr][nc] = next_steps
            queue.append((nr, nc))
    return steps


def nearest_dashmart_grid(
    grid: Grid,
    unreachable: Number = -1,
    obstacle_rule: str = OBSTACLE_AS_OPEN,
) -> list[list[Number]]:
    """Return a grid of the same shape with the fewest steps from each cell to any DashMart.

    Cells with no route get `unreachable`. `obstacle_rule` sets the obstacle values.
    Raise ValueError for a malformed grid or contract.
    """
    rows, cols = _check_grid(grid)
    _check_contract(unreachable, obstacle_rule)

    walking = _steps_from_dashmarts(grid, rows, cols, through_obstacles=False)
    ignoring = None
    if obstacle_rule == OBSTACLE_AS_OPEN:
        ignoring = _steps_from_dashmarts(grid, rows, cols, through_obstacles=True)

    result: list[list[Number]] = []
    for r in range(rows):
        out_row: list[Number] = []
        for c in range(cols):
            use_ignoring = ignoring is not None and grid[r][c] == OBSTACLE
            value = ignoring[r][c] if use_ignoring else walking[r][c]
            out_row.append(unreachable if value is None else value)
        result.append(out_row)
    return result


def nearest_dashmart_queries(
    grid: Grid,
    locations: Iterable[tuple[int, int]],
    unreachable: Number = -1,
    obstacle_rule: str = OBSTACLE_AS_OPEN,
) -> list[Number]:
    """Variant 1: Return the fewest steps to any DashMart for each (row, column) location.

    The answers follow the input sequence and use the same contract as the grid version.
    Raise ValueError for a location outside the grid.
    """
    table = nearest_dashmart_grid(grid, unreachable, obstacle_rule)
    rows = len(table)
    cols = len(table[0]) if rows else 0
    answers: list[Number] = []
    for r, c in locations:
        # A negative index would silently read from the end of a Python list.
        if type(r) is not int or type(c) is not int:  # this also refuses True and False
            raise ValueError(f"location ({r!r}, {c!r}) must hold whole numbers")
        if not (0 <= r < rows and 0 <= c < cols):
            raise ValueError(f"location ({r}, {c}) is outside the grid")
        answers.append(table[r][c])
    return answers


if __name__ == "__main__":
    for line in nearest_dashmart_grid(["d..x.", ".xx.x", "...d."]):
        print(*(f"{value:2}" for value in line))
