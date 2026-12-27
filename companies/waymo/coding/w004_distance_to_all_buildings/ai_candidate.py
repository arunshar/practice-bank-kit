"""Smallest total walking distance from one house to every building on a grid.

One breadth-first search per building gives the step count to each empty cell.
The per-building distances are then summed cell by cell.
"""
from __future__ import annotations

from collections import deque

EMPTY = 0
BUILDING = 1
OBSTACLE = 2

Cell = tuple[int, int]

_STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _validate(grid: list[list[int]]) -> tuple[int, int]:
    """Check the shape and the cell codes, and return (rows, columns)."""
    if not grid or not grid[0]:
        raise ValueError("grid needs at least one row and one column")
    cols = len(grid[0])
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for cell in row:
            # type() rejects True and 1.0, which compare equal to 1.
            if type(cell) is not int or cell not in (EMPTY, BUILDING, OBSTACLE):
                raise ValueError(f"unknown cell code: {cell!r}")
    return len(grid), cols


def _cells_of(grid: list[list[int]], code: int) -> list[Cell]:
    """Return the positions of every cell with the given code, in reading order."""
    return [(r, c) for r, row in enumerate(grid)
            for c, cell in enumerate(row) if cell == code]


def _distances_from(grid: list[list[int]], start: Cell) -> dict[Cell, int]:
    """Map each empty cell reachable from the building at `start` to its step count."""
    rows, cols = len(grid), len(grid[0])
    dist: dict[Cell, int] = {}
    queue = deque([(start, 0)])
    while queue:
        (r, c), steps = queue.popleft()
        for dr, dc in _STEPS:
            nr, nc = r + dr, c + dc
            if (0 <= nr < rows and 0 <= nc < cols
                    and grid[nr][nc] == EMPTY and (nr, nc) not in dist):
                dist[(nr, nc)] = steps + 1
                queue.append(((nr, nc), steps + 1))
    return dist


def _totals(grid: list[list[int]], buildings: list[Cell]) -> dict[Cell, int]:
    """Map each candidate house cell to the sum of its distances to the buildings."""
    if not buildings:
        return {cell: 0 for cell in _cells_of(grid, EMPTY)}

    totals = _distances_from(grid, buildings[0])
    for building in buildings[1:]:
        dist = _distances_from(grid, building)
        if not dist:
            return {}  # This building has no open neighbor.
        for cell, steps in dist.items():
            if cell in totals:
                totals[cell] += steps
    return totals


def shortest_total_distance(grid: list[list[int]]) -> int:
    """Return the smallest sum of step counts from one empty cell to every building, or -1.

    Routes pass only through empty cells. Raises ValueError on a malformed grid.
    """
    rows, cols = _validate(grid)
    buildings = _cells_of(grid, BUILDING)

    # Start above the largest total that a house can have on this grid.
    limit = (rows + cols) * len(buildings) + 1
    best = limit
    for total in _totals(grid, buildings).values():
        best = min(best, total)
    return best if best < limit else -1


def best_house_cells(grid: list[list[int]]) -> list[Cell]:
    """Variant 1: Return every empty cell with the smallest total, by row and then by column.

    The list is empty when no cell reaches all buildings.
    """
    _validate(grid)
    totals = _totals(grid, _cells_of(grid, BUILDING))
    if not totals:
        return []
    best = min(totals.values())
    return sorted(cell for cell, total in totals.items() if total == best)


def _line_costs(counts: list[int]) -> list[int]:
    """For each index i, return the sum of counts[j] * |i - j| over all j."""
    everyone = sum(counts)
    current = sum(j * count for j, count in enumerate(counts))
    behind = 0
    costs = []
    for count in counts:
        costs.append(current)
        behind += count
        current += 2 * behind - everyone
    return costs


def shortest_total_distance_open(grid: list[list[int]]) -> int:
    """Variant 2: Return the smallest total when routes may cross any cell, or -1.

    With no blocked cells the distance is |r - r'| + |c - c'|, so the row part and
    the column part are independent and each one is minimized in linear time.
    """
    rows, cols = _validate(grid)
    if not _cells_of(grid, EMPTY):
        return -1

    per_row = [0] * rows
    per_col = [0] * cols
    for r, c in _cells_of(grid, BUILDING):
        per_row[r] += 1
        per_col[c] += 1
    return min(_line_costs(per_row)) + min(_line_costs(per_col))
