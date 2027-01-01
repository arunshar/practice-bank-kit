"""p142: fewest water cells to flip to join two islands."""

from __future__ import annotations

import heapq
from collections import deque
from typing import Optional, Sequence

Grid = Sequence[Sequence[int]]
Cell = tuple[int, int]

_SIDES = ((-1, 0), (0, -1), (0, 1), (1, 0))
_CORNERS = ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _shape(grid: Grid) -> tuple[int, int]:
    """Return (rows, columns), or raise ValueError for a bad shape or value."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for line in grid:
        if len(line) != cols:
            raise ValueError("every row must have the same length")
        for value in line:
            if isinstance(value, bool) or not isinstance(value, int) or value not in (0, 1):
                raise ValueError(f"a cell must be 0 or 1, got {value!r}")
    return rows, cols


def _islands(grid: Grid, moves: Sequence[Cell]) -> list[list[Cell]]:
    """Return the cells of each island, in the order of their first cells."""
    rows, cols = _shape(grid)
    seen = [[False] * cols for _ in range(rows)]
    islands: list[list[Cell]] = []
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 0 or seen[r][c]:
                continue
            seen[r][c] = True
            island = [(r, c)]
            for row, col in island:  # the list grows while the loop reads it
                for dr, dc in moves:
                    a, b = row + dr, col + dc
                    if 0 <= a < rows and 0 <= b < cols and grid[a][b] and not seen[a][b]:
                        seen[a][b] = True
                        island.append((a, b))
            islands.append(island)
    return islands


def _two_islands(grid: Grid, moves: Sequence[Cell]) -> tuple[list[Cell], list[Cell]]:
    islands = _islands(grid, moves)
    if len(islands) != 2:
        raise ValueError(f"the grid must hold exactly two islands, found {len(islands)}")
    return islands[0], islands[1]


# ------------------------------------------ base problem, and variant A
def fewest_flips(grid: Grid, diagonal: bool = False) -> int:
    """Return the smallest number of 0 cells to flip so that the two islands join.

    Cells connect through their sides. With diagonal=True they also connect
    through their corners. Raise ValueError for rows of different lengths, for a
    cell other than 0 or 1, and when the grid does not hold exactly two islands.
    """
    moves = _SIDES + _CORNERS if diagonal else _SIDES
    first, _ = _two_islands(grid, moves)
    rows, cols = len(grid), len(grid[0])
    # steps[r][c] is the number of moves from the first island, or -1.
    steps = [[-1] * cols for _ in range(rows)]
    for r, c in first:
        steps[r][c] = 0
    queue = deque(first)
    while queue:
        r, c = queue.popleft()
        for dr, dc in moves:
            a, b = r + dr, c + dc
            if 0 <= a < rows and 0 <= b < cols and steps[a][b] < 0:
                if grid[a][b]:
                    # This land is not in the first island. The cells between
                    # the islands are the ones on the way to (r, c), included.
                    return steps[r][c]
                steps[a][b] = steps[r][c] + 1
                queue.append((a, b))
    raise AssertionError("two islands in one grid always have a path between them")


# --------------------------------------------- variants B and C: real bridges
def cheapest_bridge(
    grid: Grid, costs: Optional[Sequence[Sequence[Optional[int]]]] = None
) -> Optional[tuple[int, list[Cell]]]:
    """Return (total cost, cells to flip) for a cheapest way to join the islands.

    costs[r][c] is the price to flip the water cell (r, c), an integer of at
    least 0, or None for a cell that must stay water. Without costs, every flip
    has the price 1. The cells form a path that starts next to one island and
    ends next to the other. If several cheapest sets exist, any of them may come
    back. Return None when the islands cannot be joined.

    Raise ValueError in the same cases as fewest_flips, and for costs with
    another shape or with a bad price on a water cell.
    """
    first, second = _two_islands(grid, _SIDES)
    rows, cols = len(grid), len(grid[0])
    price: list[list[Optional[int]]] = [[1] * cols for _ in range(rows)]
    if costs is not None:
        if len(costs) != rows or any(len(line) != cols for line in costs):
            raise ValueError("costs must have the same shape as grid")
        for r in range(rows):
            for c in range(cols):
                if grid[r][c] == 0:
                    price[r][c] = _check_price(costs[r][c])
    goal = set(second)
    came_from: dict[Cell, Optional[Cell]] = {cell: None for cell in first}
    heap = [(0, cell) for cell in first]
    heapq.heapify(heap)
    while heap:
        total, cell = heapq.heappop(heap)
        if cell in goal:
            path = []
            step = came_from[cell]
            while step is not None and grid[step[0]][step[1]] == 0:
                path.append(step)
                step = came_from[step]
            path.reverse()
            return total, path
        r, c = cell
        for dr, dc in _SIDES:
            a, b = r + dr, c + dc
            if not (0 <= a < rows and 0 <= b < cols) or (a, b) in came_from:
                continue
            extra = 0 if grid[a][b] else price[a][b]
            if extra is not None:
                # The price of (a, b) is the same from every side, so the first
                # cell that reaches it is also the cheapest way to reach it.
                came_from[(a, b)] = cell
                heapq.heappush(heap, (total + extra, (a, b)))
    return None


def _check_price(value: object) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"a price must be None or an integer >= 0, got {value!r}")
    return value


# ------------------------------------------------- variant D: many islands
def closest_islands(grid: Grid) -> int:
    """Return the smallest number of flips that joins some two of the islands.

    Raise ValueError for a bad shape or value, and for fewer than two islands.
    """
    islands = _islands(grid, _SIDES)
    if len(islands) < 2:
        raise ValueError("the grid must hold at least two islands")
    rows, cols = len(grid), len(grid[0])
    owner = [[-1] * cols for _ in range(rows)]
    steps = [[0] * cols for _ in range(rows)]
    queue: deque[Cell] = deque()
    for number, island in enumerate(islands):
        for r, c in island:
            owner[r][c] = number
            queue.append((r, c))
    best = rows + cols  # more than any real answer
    while queue:
        r, c = queue.popleft()
        for dr, dc in _SIDES:
            a, b = r + dr, c + dc
            if not (0 <= a < rows and 0 <= b < cols):
                continue
            if owner[a][b] < 0:
                owner[a][b] = owner[r][c]
                steps[a][b] = steps[r][c] + 1
                queue.append((a, b))
            elif owner[a][b] != owner[r][c]:
                # Two growing islands meet between these two cells.
                best = min(best, steps[r][c] + steps[a][b])
    return best
