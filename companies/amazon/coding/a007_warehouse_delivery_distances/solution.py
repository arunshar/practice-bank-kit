"""Total distance from drop-offs to their nearest warehouse, with variants."""

from collections import deque
from collections.abc import Iterator, Sequence
from typing import Optional

Cell = tuple[int, int]  # (row, column), both counted from 0

WAREHOUSE = "W"
DROP_OFF = "D"
BLOCKED = "#"
OPEN = "."

EMPTY = 0
FRESH = 1
ROTTEN = 2

_STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _check_grid(grid: Sequence[Sequence], allowed: tuple) -> tuple[int, int]:
    """Return (rows, columns), or raise ValueError for a malformed grid."""
    if not grid or not grid[0]:
        raise ValueError("the grid needs at least one row and one column")
    cols = len(grid[0])
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for value in row:
            if value not in allowed:
                raise ValueError(f"unknown cell value: {value!r}")
    return len(grid), cols


def _neighbors(cell: Cell, rows: int, cols: int) -> Iterator[Cell]:
    """Yield the cells that share a side with cell and lie inside the grid."""
    row, col = cell
    for d_row, d_col in _STEPS:
        r, c = row + d_row, col + d_col
        # Without the lower bound, -1 would silently wrap to the far edge.
        if 0 <= r < rows and 0 <= c < cols:
            yield r, c


def total_delivery_distance(grid: Sequence[Sequence[str]]) -> int:
    """Return the sum of the distances from each 'D' to its nearest 'W'.

    A step moves to a cell that shares a side, and '#' cells cannot be entered.
    Return -1 if some 'D' cannot reach any 'W', and 0 if there is no 'D'.
    Raise ValueError if the grid is empty, is not rectangular, or holds a value
    other than 'W', 'D', '#' and '.'.
    """
    rows, cols = _check_grid(grid, (WAREHOUSE, DROP_OFF, BLOCKED, OPEN))

    # Every warehouse starts in the queue at distance 0.
    distance = [[-1] * cols for _ in range(rows)]
    queue: deque[Cell] = deque()
    remaining = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == WAREHOUSE:
                distance[r][c] = 0
                queue.append((r, c))
            elif grid[r][c] == DROP_OFF:
                remaining += 1

    total = 0
    while queue and remaining:
        row, col = queue.popleft()
        for r, c in _neighbors((row, col), rows, cols):
            if grid[r][c] == BLOCKED or distance[r][c] != -1:
                continue
            # Marking on entry to the queue keeps each cell in it only once.
            distance[r][c] = distance[row][col] + 1
            if grid[r][c] == DROP_OFF:
                total += distance[r][c]
                remaining -= 1
            queue.append((r, c))
    return total if remaining == 0 else -1


def min_steps(grid: Sequence[Sequence[str]], start: Cell, target: Cell) -> int:
    """Return the fewest steps from start to target, both (row, column).

    The grid symbols and the movement match total_delivery_distance. Return 0
    if start equals target on a cell that is not blocked. Return -1 if no route
    exists or if either cell is blocked. Raise ValueError for a malformed grid
    or for a position outside the grid, including a negative one.
    """
    rows, cols = _check_grid(grid, (WAREHOUSE, DROP_OFF, BLOCKED, OPEN))
    for r, c in (start, target):
        if not (0 <= r < rows and 0 <= c < cols):
            raise ValueError(f"position outside the grid: {(r, c)}")
    start, target = tuple(start), tuple(target)
    if BLOCKED in (grid[start[0]][start[1]], grid[target[0]][target[1]]):
        return -1

    distance = {start: 0}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cell == target:
            return distance[cell]
        for r, c in _neighbors(cell, rows, cols):
            if grid[r][c] != BLOCKED and (r, c) not in distance:
                distance[r, c] = distance[cell] + 1
                queue.append((r, c))
    return -1


def minutes_to_rot(grid: Sequence[Sequence[int]]) -> int:
    """Return the number of minutes until no fresh orange is left.

    Cells are 0 (empty), 1 (fresh) or 2 (rotten). Each minute, every fresh
    orange that shares a side with a rotten one becomes rotten. Return 0 if no
    orange is fresh at the start, and -1 if some orange stays fresh forever.
    Raise ValueError for a malformed grid. The input is not changed.
    """
    rows, cols = _check_grid(grid, (EMPTY, FRESH, ROTTEN))
    fresh = {(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == FRESH}
    frontier = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == ROTTEN]

    minutes = 0
    while fresh and frontier:
        newly_rotten = []
        for cell in frontier:
            for neighbor in _neighbors(cell, rows, cols):
                if neighbor in fresh:
                    fresh.remove(neighbor)
                    newly_rotten.append(neighbor)
        minutes += 1
        frontier = newly_rotten
    return -1 if fresh else minutes


def nearest_warehouse_by_drop_off(
    grid: Sequence[Sequence[str]],
) -> dict[Cell, Optional[tuple[int, Cell]]]:
    """Return a dict from each 'D' cell to (distance, warehouse cell).

    The value is None for a drop-off that cannot reach any warehouse. When
    several warehouses are equally near, use the one with the smallest row and
    then the smallest column. Raise ValueError for a malformed grid.
    """
    rows, cols = _check_grid(grid, (WAREHOUSE, DROP_OFF, BLOCKED, OPEN))
    # Row-major seeding gives the tie rule. solution.md explains why.
    best: dict[Cell, tuple[int, Cell]] = {
        (r, c): (0, (r, c))
        for r in range(rows)
        for c in range(cols)
        if grid[r][c] == WAREHOUSE
    }
    queue = deque(best)
    while queue:
        cell = queue.popleft()
        steps, warehouse = best[cell]
        for r, c in _neighbors(cell, rows, cols):
            if grid[r][c] != BLOCKED and (r, c) not in best:
                best[r, c] = (steps + 1, warehouse)
                queue.append((r, c))
    return {
        (r, c): best.get((r, c))
        for r in range(rows)
        for c in range(cols)
        if grid[r][c] == DROP_OFF
    }
