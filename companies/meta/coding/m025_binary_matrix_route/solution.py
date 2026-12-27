"""m025: Shortest route through a binary matrix, with the route printed.

A grid is a list of equal-length rows of 0 (open) and 1 (blocked).
A cell is a (row, column) pair counted from 0.
"""
from __future__ import annotations

from collections import deque
from typing import Iterator, Optional, Sequence

Cell = tuple[int, int]
Grid = Sequence[Sequence[int]]

_STRAIGHT = ((-1, 0), (1, 0), (0, -1), (0, 1))
_DIAGONAL = ((-1, -1), (-1, 1), (1, -1), (1, 1))
_MOVES = {4: _STRAIGHT, 8: _STRAIGHT + _DIAGONAL}


# ---------------------------------------------------------------- helpers

def _check(grid: Grid, directions: int) -> tuple[int, int]:
    """Validate the input and return (rows, columns)."""
    if directions not in (4, 8):  # a tuple also handles unhashable values
        raise ValueError("directions must be 4 or 8")
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    for row in grid:
        if len(row) != cols:
            raise ValueError("every row must have the same length")
        for value in row:
            if value not in (0, 1):
                raise ValueError(f"entries must be 0 or 1, got {value!r}")
    return rows, cols


def _ends_open(grid: Grid, rows: int, cols: int) -> bool:
    """Tell whether both corners exist and are open."""
    return rows > 0 and cols > 0 and grid[0][0] == 0 and grid[rows - 1][cols - 1] == 0


def _open_neighbors(
    grid: Grid, cell: Cell, rows: int, cols: int, directions: int
) -> Iterator[Cell]:
    row, col = cell
    for d_row, d_col in _MOVES[directions]:
        r, c = row + d_row, col + d_col
        # The lower bounds matter: grid[-1] is a legal index in Python.
        if 0 <= r < rows and 0 <= c < cols and grid[r][c] == 0:
            yield r, c


def _walk_back(parent: dict[Cell, Optional[Cell]], goal: Cell) -> list[Cell]:
    """Follow the parents from the goal to the start, then reverse."""
    route = []
    cell: Optional[Cell] = goal
    while cell is not None:
        route.append(cell)
        cell = parent[cell]
    route.reverse()
    return route


# ---------------------------------------------------------------- base problem

def shortest_path_length(grid: Grid, directions: int = 8, count: str = "cells") -> int:
    """Return the length of a shortest route from the top-left to the bottom-right cell.

    count="cells" counts the cells on the route, both ends included.
    count="moves" counts the moves between them. Return -1 when no route exists.
    Raise ValueError for a malformed grid, direction count or counting mode.
    """
    if count not in ("cells", "moves"):
        raise ValueError('count must be "cells" or "moves"')
    rows, cols = _check(grid, directions)
    if not _ends_open(grid, rows, cols):
        return -1
    start, goal = (0, 0), (rows - 1, cols - 1)
    length = 1 if count == "cells" else 0
    seen = {start}
    queue = deque([start])
    while queue:
        # Everything in the queue at this point is equally far from the start.
        for _ in range(len(queue)):
            cell = queue.popleft()
            if cell == goal:
                return length
            for neighbor in _open_neighbors(grid, cell, rows, cols, directions):
                if neighbor not in seen:
                    seen.add(neighbor)  # Mark when queued, so no cell is queued twice.
                    queue.append(neighbor)
        length += 1
    return -1


def shortest_route(grid: Grid, directions: int = 8) -> Optional[list[Cell]]:
    """Return the cells of one shortest route in order, both ends included.

    Return None when no route exists. Raise ValueError for a malformed grid
    or direction count.
    """
    rows, cols = _check(grid, directions)
    if not _ends_open(grid, rows, cols):
        return None
    start, goal = (0, 0), (rows - 1, cols - 1)
    # The parent map is also the visited set. The queue holds single cells.
    parent: dict[Cell, Optional[Cell]] = {start: None}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cell == goal:
            return _walk_back(parent, goal)
        for neighbor in _open_neighbors(grid, cell, rows, cols, directions):
            if neighbor not in parent:
                parent[neighbor] = cell
                queue.append(neighbor)
    return None


def format_route(route: Optional[Sequence[Cell]]) -> str:
    """Return the text to print, such as "(0,0) -> (1,1)", or "no route" for None.

    Raise ValueError for an empty route or a negative coordinate.
    """
    if route is None:
        return "no route"
    if not route:
        raise ValueError("a route has at least one cell")
    if any(row < 0 or col < 0 for row, col in route):
        raise ValueError("coordinates must be at least 0")
    return " -> ".join(f"({row},{col})" for row, col in route)


# ---------------------------------------------------------------- variants

def any_route(grid: Grid, directions: int = 8) -> Optional[list[Cell]]:
    """Return the cells of some route without a repeated cell, both ends included.

    The route does not have to be shortest. Return None when no route exists.
    Raise ValueError for a malformed grid or direction count.
    """
    rows, cols = _check(grid, directions)
    if not _ends_open(grid, rows, cols):
        return None
    start, goal = (0, 0), (rows - 1, cols - 1)
    parent: dict[Cell, Optional[Cell]] = {}
    # An explicit stack avoids the recursion limit. A cell is visited when it is
    # popped, which gives a true depth-first order.
    stack: list[tuple[Cell, Optional[Cell]]] = [(start, None)]
    while stack:
        cell, came_from = stack.pop()
        if cell in parent:
            continue
        parent[cell] = came_from
        if cell == goal:
            return _walk_back(parent, goal)
        for neighbor in _open_neighbors(grid, cell, rows, cols, directions):
            if neighbor not in parent:
                stack.append((neighbor, cell))
    return None


def shortest_route_low_memory(grid: Grid, directions: int = 8) -> Optional[list[Cell]]:
    """Return the cells of one shortest route in order, both ends included.

    The contract is the same as for shortest_route, with a tight limit on
    extra memory. The grid is not changed.
    """
    rows, cols = _check(grid, directions)
    if not _ends_open(grid, rows, cols):
        return None
    moves = _MOVES[directions]
    goal = rows * cols - 1
    # One byte per cell: 0 means not reached, k + 1 means reached by moves[k].
    # The start gets a code that no move uses.
    arrived_by = bytearray(rows * cols)
    arrived_by[0] = len(moves) + 1
    frontier = [0]  # A cell is stored as row * cols + col.
    while frontier and not arrived_by[goal]:
        next_frontier = []
        for index in frontier:
            row, col = divmod(index, cols)
            for code, (d_row, d_col) in enumerate(moves, start=1):
                r, c = row + d_row, col + d_col
                if 0 <= r < rows and 0 <= c < cols and grid[r][c] == 0:
                    neighbor = r * cols + c
                    if not arrived_by[neighbor]:
                        arrived_by[neighbor] = code
                        next_frontier.append(neighbor)
        frontier = next_frontier
    if not arrived_by[goal]:
        return None
    row, col = rows - 1, cols - 1
    route = [(row, col)]
    while (row, col) != (0, 0):
        d_row, d_col = moves[arrived_by[row * cols + col] - 1]
        row, col = row - d_row, col - d_col  # Undo the move that reached this cell.
        route.append((row, col))
    route.reverse()
    return route


if __name__ == "__main__":
    demo = [[0, 0, 0], [1, 1, 0], [0, 0, 0]]
    print(shortest_path_length(demo))
    print(format_route(shortest_route(demo)))
