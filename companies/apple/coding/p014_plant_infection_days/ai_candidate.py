"""Plant infection spread: count the days until the field is stable.

The spread is a layered breadth-first search that starts from every infected
plant at once. Each healthy plant keeps a counter of infected neighbors, and it
falls sick when the counter reaches the threshold. Every plant enters the
frontier once, so the dense version runs in O(m * n) time and space. The sparse
version stores only infected and touched plants, so its cost follows the size of
the infected area.
"""

from __future__ import annotations

from typing import Iterable, Iterator, Sequence

HEALTHY = 0
INFECTED = 1
NEVER = -1

OFFSETS = (
    (-1, -1), (-1, 0), (-1, 1),
    (0, -1), (0, 1),
    (1, -1), (1, 0), (1, 1),
)


def _is_int(value: object) -> bool:
    """Return True for an integer that is not a boolean."""
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_threshold(k: int) -> None:
    """Raise ValueError unless k is an integer of at least 0."""
    if not _is_int(k) or k < 0:
        raise ValueError(f"k must be a non-negative integer, got {k!r}")


def _validate_grid(grid: Sequence[Sequence[int]]) -> tuple[int, int]:
    """Check the shape and the cell values, and return (rows, cols)."""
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
    """Yield the plants around (row, col), including the diagonal ones."""
    for d_row, d_col in OFFSETS:
        r, c = row + d_row, col + d_col
        if 0 <= r < rows and 0 <= c < cols:
            yield r, c


def days_until_stable(grid: Sequence[Sequence[int]], k: int) -> int:
    """Return the number of days on which at least one plant becomes infected."""
    table = infection_days(grid, k)
    return max((day for row in table for day in row if day != NEVER), default=0)


def infection_days(grid: Sequence[Sequence[int]], k: int) -> list[list[int]]:
    """Return a table with the day on which each plant becomes infected.

    Plants that are infected at the start get 0, and plants that are never
    infected get NEVER. The input grid is not modified.
    """
    rows, cols = _validate_grid(grid)
    _validate_threshold(k)

    day_of = [[0 if cell == INFECTED else NEVER for cell in row] for row in grid]
    infected_near = [[0] * cols for _ in range(rows)]
    frontier = [
        (r, c) for r in range(rows) for c in range(cols) if grid[r][c] == INFECTED
    ]

    day = 0
    while frontier:
        day += 1
        newly_infected: list[tuple[int, int]] = []
        for row, col in frontier:
            for r, c in _neighbors(row, col, rows, cols):
                if day_of[r][c] != NEVER:
                    continue
                infected_near[r][c] += 1
                if infected_near[r][c] >= k and (r, c) not in newly_infected:
                    newly_infected.append((r, c))
        # Apply the whole day at once so that all infections are simultaneous.
        for r, c in newly_infected:
            day_of[r][c] = day
        frontier = newly_infected
    return day_of


def days_until_stable_from_cells(
    rows: int, cols: int, infected_cells: Iterable[tuple[int, int]], k: int
) -> int:
    """Return the day count for a field given only by its infected plants.

    Only infected plants and their neighbors are stored, so rows and cols can be
    very large.
    """
    for size in (rows, cols):
        if not _is_int(size) or size < 1:
            raise ValueError(f"rows and cols must be positive integers, got {size!r}")
    _validate_threshold(k)

    infected: set[tuple[int, int]] = set()
    frontier: list[tuple[int, int]] = []
    for cell in infected_cells:
        try:
            row, col = cell
        except (TypeError, ValueError):
            raise ValueError(f"expected a (row, col) pair, got {cell!r}") from None
        if not _is_int(row) or not _is_int(col):
            raise ValueError(f"cell must hold integers, got {cell!r}")
        if not (0 <= row < rows and 0 <= col < cols):
            raise ValueError(f"cell {cell!r} is outside the field")
        infected.add((row, col))
        frontier.append((row, col))

    if k == 0:
        return 1 if len(infected) < rows * cols else 0

    infected_near: dict[tuple[int, int], int] = {}
    days = 0
    while frontier:
        newly_infected: list[tuple[int, int]] = []
        for row, col in frontier:
            for cell in _neighbors(row, col, rows, cols):
                if cell in infected:
                    continue
                infected_near[cell] = infected_near.get(cell, 0) + 1
                if infected_near[cell] == k:
                    infected.add(cell)
                    newly_infected.append(cell)
        if newly_infected:
            days += 1
        frontier = newly_infected
    return days
