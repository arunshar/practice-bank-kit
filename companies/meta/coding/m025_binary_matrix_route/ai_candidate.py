"""Shortest route through a binary matrix.

Breadth-first search gives the length and the route of a shortest path. An
iterative depth-first search finds any route, and a compact breadth-first
search stores one byte per cell for large matrices.
"""
from __future__ import annotations

from collections import deque
from typing import Iterator, Optional, Sequence

Cell = tuple[int, int]
Grid = Sequence[Sequence[int]]

_ORTHOGONAL = ((-1, 0), (1, 0), (0, -1), (0, 1))
_DIAGONAL = ((-1, -1), (-1, 1), (1, -1), (1, 1))
_STEPS = {4: _ORTHOGONAL, 8: _ORTHOGONAL + _DIAGONAL}


def _validate(grid: Grid, directions: int) -> tuple[int, int]:
    """Check the arguments and return (rows, columns)."""
    if directions not in (4, 8):
        raise ValueError("directions must be 4 or 8")
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for row in grid:
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        if any(value not in (0, 1) for value in row):
            raise ValueError("every entry must be 0 or 1")
    return rows, cols


def _has_open_ends(grid: Grid, rows: int, cols: int) -> bool:
    """Return True when the start and the goal both exist and are open."""
    if rows == 0 or cols == 0:
        return False
    return grid[0][0] == 0 and grid[rows - 1][cols - 1] == 0


def _neighbors(
    grid: Grid, cell: Cell, rows: int, cols: int, directions: int
) -> Iterator[Cell]:
    """Yield the open cells that one move can reach."""
    row, col = cell
    for d_row, d_col in _STEPS[directions]:
        r, c = row + d_row, col + d_col
        if 0 <= r < rows and 0 <= c < cols and grid[r][c] == 0:
            yield r, c


def _rebuild(parent: dict[Cell, Optional[Cell]], goal: Cell) -> list[Cell]:
    """Follow parent links from the goal and return the route from the start."""
    route: list[Cell] = []
    cell: Optional[Cell] = goal
    while cell is not None:
        route.append(cell)
        cell = parent[cell]
    return route[::-1]


def _cells_on_shortest_route(grid: Grid, rows: int, cols: int, directions: int) -> int:
    """Return the number of cells on a shortest route, or -1 if there is none."""
    if not _has_open_ends(grid, rows, cols):
        return -1
    goal = (rows - 1, cols - 1)
    seen = {(0, 0)}
    queue = deque([((0, 0), 1)])
    while queue:
        cell, cells = queue.popleft()
        if cell == goal:
            return cells
        for neighbor in _neighbors(grid, cell, rows, cols, directions):
            if neighbor not in seen:
                seen.add(neighbor)
                queue.append((neighbor, cells + 1))
    return -1


def shortest_path_length(grid: Grid, directions: int = 8, count: str = "cells") -> int:
    """Return the length of a shortest route between the two corners.

    count="cells" counts the cells on the route and count="moves" counts the
    moves between them. Return -1 when no route exists.
    """
    if count not in ("cells", "moves"):
        raise ValueError('count must be "cells" or "moves"')
    rows, cols = _validate(grid, directions)
    cells = _cells_on_shortest_route(grid, rows, cols, directions)
    return cells if count == "cells" else cells - 1


def shortest_route(grid: Grid, directions: int = 8) -> Optional[list[Cell]]:
    """Return the cells of one shortest route in order, or None."""
    rows, cols = _validate(grid, directions)
    if not _has_open_ends(grid, rows, cols):
        return None
    start, goal = (0, 0), (rows - 1, cols - 1)
    parent: dict[Cell, Optional[Cell]] = {start: None}
    visited: set[Cell] = set()
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cell == goal:
            return _rebuild(parent, goal)
        if cell in visited:
            continue
        visited.add(cell)
        for neighbor in _neighbors(grid, cell, rows, cols, directions):
            if neighbor not in visited:
                parent[neighbor] = cell
                queue.append(neighbor)
    return None


def format_route(route: Optional[Sequence[Cell]]) -> str:
    """Return the route as text such as "(0,0) -> (1,1)", or "no route" for None.

    Raise ValueError for an empty route or a negative coordinate.
    """
    if route is None:
        return "no route"
    if not route:
        raise ValueError("a route needs at least one cell")
    if min(route) < (0, 0):
        raise ValueError("coordinates must not be negative")
    return " -> ".join(f"({row},{col})" for row, col in route)


def any_route(grid: Grid, directions: int = 8) -> Optional[list[Cell]]:
    """Return some route without a repeated cell, or None.

    The search is depth first and uses an explicit stack, so long corridors do
    not reach the recursion limit.
    """
    rows, cols = _validate(grid, directions)
    if not _has_open_ends(grid, rows, cols):
        return None
    goal = (rows - 1, cols - 1)
    parent: dict[Cell, Optional[Cell]] = {}
    stack: list[tuple[Cell, Optional[Cell]]] = [((0, 0), None)]
    while stack:
        cell, previous = stack.pop()
        if cell in parent:
            continue
        parent[cell] = previous
        if cell == goal:
            return _rebuild(parent, goal)
        for neighbor in _neighbors(grid, cell, rows, cols, directions):
            if neighbor not in parent:
                stack.append((neighbor, cell))
    return None


def shortest_route_low_memory(grid: Grid, directions: int = 8) -> Optional[list[Cell]]:
    """Return the cells of one shortest route in order, or None.

    Each cell uses one byte, which records the step that first reached it. The
    route is rebuilt by undoing those steps from the goal.
    """
    rows, cols = _validate(grid, directions)
    if not _has_open_ends(grid, rows, cols):
        return None
    steps = _STEPS[directions]
    goal = rows * cols - 1
    step_into = bytearray(rows * cols)
    step_into[0] = len(steps) + 1
    frontier = [0]
    while frontier and not step_into[goal]:
        following: list[int] = []
        for index in frontier:
            row, col = divmod(index, cols)
            for code, (d_row, d_col) in enumerate(steps, start=1):
                r, c = row + d_row, col + d_col
                if 0 <= r < rows and 0 <= c < cols and grid[r][c] == 0:
                    target = r * cols + c
                    if not step_into[target]:
                        step_into[target] = code
                        following.append(target)
        frontier = following
    if not step_into[goal]:
        return None
    row, col = rows - 1, cols - 1
    route = [(row, col)]
    while (row, col) != (0, 0):
        d_row, d_col = steps[step_into[row * cols + col] - 1]
        row, col = row - d_row, col - d_col
        route.append((row, col))
    route.reverse()
    return route
