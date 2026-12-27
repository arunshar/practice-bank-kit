"""w004: Smallest total distance to all buildings."""
from __future__ import annotations

from collections import deque

EMPTY = 0
BUILDING = 1
OBSTACLE = 2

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


def _totals(grid: list[list[int]]) -> dict[tuple[int, int], int]:
    """Map each empty cell that reaches every building to its distance sum."""
    rows, cols = _validate(grid)
    total = [[0] * cols for _ in range(rows)]
    # reached[r][c] counts the buildings that have reached this cell so far.
    reached = [[0] * cols for _ in range(rows)]
    buildings = [(r, c) for r in range(rows) for c in range(cols)
                 if grid[r][c] == BUILDING]

    for done, (start_r, start_c) in enumerate(buildings):
        # A cell is open to this pass only if all `done` earlier buildings
        # reached it. Raising its count to done + 1 also marks it visited.
        queue = deque([(start_r, start_c, 0)])
        found_any = False
        while queue:
            r, c, dist = queue.popleft()
            for dr, dc in _STEPS:
                nr, nc = r + dr, c + dc
                if (0 <= nr < rows and 0 <= nc < cols
                        and grid[nr][nc] == EMPTY and reached[nr][nc] == done):
                    reached[nr][nc] = done + 1
                    total[nr][nc] += dist + 1
                    found_any = True
                    queue.append((nr, nc, dist + 1))
        if not found_any:
            return {}  # No cell is shared by all buildings seen so far.

    return {(r, c): total[r][c] for r in range(rows) for c in range(cols)
            if grid[r][c] == EMPTY and reached[r][c] == len(buildings)}


def shortest_total_distance(grid: list[list[int]]) -> int:
    """Return the smallest sum of step counts from one empty cell to every building, or -1.

    Routes pass only through empty cells. Raises ValueError on a malformed grid.
    """
    return min(_totals(grid).values(), default=-1)


def best_house_cells(grid: list[list[int]]) -> list[tuple[int, int]]:
    """Variant 1: Return every empty cell with the smallest total, by row and then by column.

    The list is empty when no cell reaches all buildings.
    """
    totals = _totals(grid)
    best = min(totals.values(), default=-1)
    return [cell for cell, value in totals.items() if value == best]


def _line_costs(counts: list[int]) -> list[int]:
    """For each index i, return the sum of counts[j] * |i - j| over all j."""
    everyone = sum(counts)
    current = sum(j * count for j, count in enumerate(counts))  # cost at index 0
    behind = 0
    costs = []
    for count in counts:
        costs.append(current)
        behind += count
        # One step forward adds 1 for each building at or behind us and
        # removes 1 for each building ahead.
        current += behind - (everyone - behind)
    return costs


def shortest_total_distance_open(grid: list[list[int]]) -> int:
    """Variant 2: Return the smallest total when routes may cross any cell, or -1.

    The house still needs an empty cell.
    """
    rows, cols = _validate(grid)
    per_row = [sum(cell == BUILDING for cell in row) for row in grid]
    per_col = [sum(row[c] == BUILDING for row in grid) for c in range(cols)]
    row_cost, col_cost = _line_costs(per_row), _line_costs(per_col)
    return min((row_cost[r] + col_cost[c]
                for r in range(rows) for c in range(cols)
                if grid[r][c] == EMPTY), default=-1)
