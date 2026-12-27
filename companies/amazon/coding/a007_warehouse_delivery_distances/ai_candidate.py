"""Warehouse delivery distances on a grid, solved with multi-source BFS.

One search starts from every warehouse at once, so the first time it reaches a
cell gives that cell's distance to its nearest warehouse. The same search also
answers the point-to-point variant and the per-drop-off report.
"""

from collections.abc import Iterable, Iterator, Sequence
from typing import Optional

Cell = tuple[int, int]  # (row, column), both counted from 0

WAREHOUSE = "W"
DROP_OFF = "D"
BLOCKED = "#"
OPEN = "."

EMPTY = 0
FRESH = 1
ROTTEN = 2

MAP_SYMBOLS = (WAREHOUSE, DROP_OFF, BLOCKED, OPEN)
ORANGE_STATES = (EMPTY, FRESH, ROTTEN)

_DIRECTIONS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def _validate(grid: Sequence[Sequence], allowed: tuple) -> tuple[int, int]:
    """Return (rows, columns), or raise ValueError for a malformed grid."""
    if not grid or not grid[0]:
        raise ValueError("grid must have at least one row and one column")
    cols = len(grid[0])
    for row in grid:
        if len(row) != cols:
            raise ValueError("grid rows must all have the same length")
        for value in row:
            if value not in allowed:
                raise ValueError(f"unexpected cell value: {value!r}")
    return len(grid), cols


def _adjacent(cell: Cell, rows: int, cols: int) -> Iterator[Cell]:
    """Yield the in-bounds cells that share a side with cell."""
    row, col = cell
    for d_row, d_col in _DIRECTIONS:
        r, c = row + d_row, col + d_col
        if 0 <= r < rows and 0 <= c < cols:
            yield r, c


def _find_cells(grid: Sequence[Sequence], symbol: object) -> list[Cell]:
    """Return the position of every cell that holds symbol."""
    rows, cols = len(grid), len(grid[0])
    return [(r, c) for c in range(cols) for r in range(rows) if grid[r][c] == symbol]


def _search(
    grid: Sequence[Sequence[str]], sources: Iterable[Cell]
) -> dict[Cell, tuple[int, Cell]]:
    """Run one BFS from all sources together.

    Return a dict from each reachable cell to (distance, nearest source).
    When two sources are equally near, the one listed first is kept.
    """
    rows, cols = len(grid), len(grid[0])
    reached = {cell: (0, cell) for cell in sources}
    queue = list(reached)
    while queue:
        cell = queue.pop(0)
        steps, source = reached[cell]
        for neighbor in _adjacent(cell, rows, cols):
            r, c = neighbor
            if grid[r][c] != BLOCKED and neighbor not in reached:
                reached[neighbor] = (steps + 1, source)
                queue.append(neighbor)
    return reached


def total_delivery_distance(grid: Sequence[Sequence[str]]) -> int:
    """Return the sum of the distances from each 'D' to its nearest 'W'.

    Return -1 if some 'D' cannot reach any 'W', and 0 if there is no 'D'.
    Raise ValueError for a malformed grid. Runs in O(rows * cols) time.
    """
    _validate(grid, MAP_SYMBOLS)
    reached = _search(grid, _find_cells(grid, WAREHOUSE))
    total = 0
    for cell in _find_cells(grid, DROP_OFF):
        if cell not in reached:
            return -1
        total += reached[cell][0]
    return total


def min_steps(grid: Sequence[Sequence[str]], start: Cell, target: Cell) -> int:
    """Return the fewest steps from start to target, both (row, column).

    Return -1 if no route exists or if either cell is blocked. Raise ValueError
    for a malformed grid or for a position outside the grid.
    """
    rows, cols = _validate(grid, MAP_SYMBOLS)
    for r, c in (start, target):
        if not (0 <= r < rows and 0 <= c < cols):
            raise ValueError(f"position outside the grid: {(r, c)}")
    start, target = tuple(start), tuple(target)
    if grid[start[0]][start[1]] == BLOCKED or grid[target[0]][target[1]] == BLOCKED:
        return -1
    reached = _search(grid, [start])
    return reached[target][0] if target in reached else -1


def minutes_to_rot(grid: Sequence[Sequence[int]]) -> int:
    """Return the number of minutes until no fresh orange is left.

    Return -1 if some orange stays fresh forever. Raise ValueError for a
    malformed grid. The input is not changed.
    """
    rows, cols = _validate(grid, ORANGE_STATES)
    fresh = set(_find_cells(grid, FRESH))
    frontier = _find_cells(grid, ROTTEN)

    minutes = 0
    while frontier:
        next_frontier = []
        for cell in frontier:
            for neighbor in _adjacent(cell, rows, cols):
                if neighbor in fresh:
                    fresh.remove(neighbor)
                    next_frontier.append(neighbor)
        frontier = next_frontier
        minutes += 1
    return -1 if fresh else minutes


def nearest_warehouse_by_drop_off(
    grid: Sequence[Sequence[str]],
) -> dict[Cell, Optional[tuple[int, Cell]]]:
    """Return a dict from each 'D' cell to (distance, warehouse cell).

    The value is None for a drop-off that cannot reach any warehouse. Ties go
    to the warehouse with the smallest row and then the smallest column. Raise
    ValueError for a malformed grid.
    """
    _validate(grid, MAP_SYMBOLS)
    reached = _search(grid, _find_cells(grid, WAREHOUSE))
    return {cell: reached.get(cell) for cell in _find_cells(grid, DROP_OFF)}
