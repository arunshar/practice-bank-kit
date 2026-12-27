"""Reference solution for p014: plant infection spread, days until stable."""

from __future__ import annotations

from typing import Iterable, Iterator, Sequence

HEALTHY = 0
INFECTED = 1
NEVER = -1


def _is_int(value: object) -> bool:
    """Return True for a real integer, and False for a boolean."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_threshold(k: int) -> None:
    if not _is_int(k) or k < 0:
        raise ValueError(f"k must be an integer that is 0 or more, got {k!r}")


def _shape(grid: Sequence[Sequence[int]]) -> tuple[int, int]:
    """Validate the grid and return (rows, cols)."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for cell in row:
            if not _is_int(cell) or cell not in (HEALTHY, INFECTED):
                raise ValueError(f"cell must be 0 or 1, got {cell!r}")
    return rows, cols


def _neighbors(row: int, col: int, rows: int, cols: int) -> Iterator[tuple[int, int]]:
    """Yield the cells inside the grid that touch (row, col) by side or corner."""
    for r in range(max(0, row - 1), min(rows, row + 2)):
        for c in range(max(0, col - 1), min(cols, col + 2)):
            if (r, c) != (row, col):
                yield r, c


def days_until_stable(grid: Sequence[Sequence[int]], k: int) -> int:
    """Return the number of days on which at least one plant becomes infected.

    The first day with no new infection is not counted. Return 0 when the grid
    has no cells or is already stable. Raise ValueError for rows of unequal
    length, for a cell other than the integers 0 and 1, or for a k that is not
    an integer of at least 0. Do not change the grid.
    """
    table = infection_days(grid, k)
    # The last infection day is also the number of active days, because the
    # spread ends at the first quiet day. A grid with no infected plant gives 0.
    return max((day for row in table for day in row if day != NEVER), default=0)


def infection_days(grid: Sequence[Sequence[int]], k: int) -> list[list[int]]:
    """Return a table with the day on which each plant becomes infected.

    A plant that is infected at the start gets 0, and a plant that is never
    infected gets NEVER. Return a table with the same shape as the grid. Raise
    ValueError for rows of unequal length, for a cell other than the integers
    0 and 1, or for a k that is not an integer of at least 0. Do not change
    the grid.
    """
    rows, cols = _shape(grid)
    _check_threshold(k)
    if k == 0:
        # Every healthy plant already meets the threshold on day 1. The loop
        # below only wakes a plant when a neighbor changes, so it needs k >= 1.
        return [[0 if cell == INFECTED else 1 for cell in row] for row in grid]

    day_of = [[0 if cell == INFECTED else NEVER for cell in row] for row in grid]
    # infected_near[r][c] is the number of infected neighbors announced so far.
    infected_near = [[0] * cols for _ in range(rows)]
    frontier = [
        (r, c) for r in range(rows) for c in range(cols) if grid[r][c] == INFECTED
    ]
    day = 0
    while frontier:
        day += 1
        next_frontier: list[tuple[int, int]] = []
        for row, col in frontier:
            for r, c in _neighbors(row, col, rows, cols):
                if day_of[r][c] != NEVER:
                    continue
                infected_near[r][c] += 1
                if infected_near[r][c] == k:
                    # The plant falls sick today. It joins the next frontier,
                    # so its own neighbors hear about it only tomorrow.
                    day_of[r][c] = day
                    next_frontier.append((r, c))
        frontier = next_frontier
    return day_of


def days_until_stable_from_cells(
    rows: int, cols: int, infected_cells: Iterable[tuple[int, int]], k: int
) -> int:
    """Return the same day count for a field given only by its infected plants.

    The field has rows * cols plants, and infected_cells lists the (row, col)
    pairs that are infected at the start. A repeated pair counts once. Raise
    ValueError when rows or cols is not an integer of at least 1, when a pair
    is outside the field or is not made of two integers, or when k is not an
    integer of at least 0.
    """
    for size in (rows, cols):
        if not _is_int(size) or size < 1:
            raise ValueError(f"rows and cols must be integers >= 1, got {size!r}")
    _check_threshold(k)
    infected: set[tuple[int, int]] = set()
    for cell in infected_cells:
        try:
            row, col = cell
        except (TypeError, ValueError):
            raise ValueError(f"expected a (row, col) pair, got {cell!r}") from None
        if not _is_int(row) or not _is_int(col):
            raise ValueError(f"cell must hold integers, got {(row, col)!r}")
        if not (0 <= row < rows and 0 <= col < cols):
            raise ValueError(f"cell {(row, col)!r} is outside the field")
        infected.add((row, col))

    if k == 0:
        return 1 if len(infected) < rows * cols else 0

    infected_near: dict[tuple[int, int], int] = {}  # only healthy, touched cells
    frontier = list(infected)
    days = 0
    while True:
        next_frontier: list[tuple[int, int]] = []
        for row, col in frontier:
            for cell in _neighbors(row, col, rows, cols):
                if cell in infected:
                    continue
                count = infected_near.get(cell, 0) + 1
                if count == k:
                    infected.add(cell)
                    infected_near.pop(cell, None)  # the count is no longer needed
                    next_frontier.append(cell)
                else:
                    infected_near[cell] = count
        if not next_frontier:
            return days
        days += 1
        frontier = next_frontier
