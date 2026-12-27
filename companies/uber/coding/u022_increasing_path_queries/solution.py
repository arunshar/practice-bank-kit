"""Shortest strictly increasing grid paths for many target lookups."""

from __future__ import annotations

from collections import deque
from typing import Iterator, Optional

Grid = list[list[int]]


def _shape(grid: Grid) -> tuple[int, int]:
    """Return (rows, cols) and reject a ragged grid."""
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    if any(len(row) != cols for row in grid):
        raise ValueError("every row must have the same length")
    return rows, cols


def _neighbors(cell: int, rows: int, cols: int) -> Iterator[int]:
    """Yield the flat ids (row * cols + col) of the side neighbors."""
    row, col = divmod(cell, cols)
    if row > 0:
        yield cell - cols
    if row + 1 < rows:
        yield cell + cols
    if col > 0:
        yield cell - 1
    if col + 1 < cols:
        yield cell + 1


class IncreasingPathFinder:
    """Answer many path lookups on one grid.

    A path starts at the top-left cell, moves up, down, left or right, and
    each step lands on a strictly larger value. Raise ValueError when the
    rows have different lengths.
    """

    def __init__(self, grid: Grid) -> None:
        self._rows, self._cols = _shape(grid)
        # The flat copy protects the answers from later edits by the caller.
        self._values = [value for row in grid for value in row]
        # _parent maps each reached cell to the cell before it (-1 at start).
        self._parent: dict[int, int] = {}
        # _nearest maps a value to its first reached, so nearest, cell.
        self._nearest: dict[int, int] = {}
        if self._values:
            self._search()

    def _search(self) -> None:
        """Run one breadth-first search from the top-left cell."""
        values = self._values
        self._parent[0] = -1
        self._nearest[values[0]] = 0
        queue = deque([0])
        while queue:
            cell = queue.popleft()
            for nxt in _neighbors(cell, self._rows, self._cols):
                if nxt in self._parent or values[nxt] <= values[cell]:
                    continue
                self._parent[nxt] = cell
                # Cells arrive in order of distance, so keep the first one.
                self._nearest.setdefault(values[nxt], nxt)
                queue.append(nxt)

    def _trace(self, cell: int) -> list[int]:
        """Walk the parents back to the start and reverse the values."""
        path = []
        while cell != -1:
            path.append(self._values[cell])
            cell = self._parent[cell]
        path.reverse()
        return path

    def find(self, target: int) -> list[int]:
        """Return the values on a shortest path to any cell holding target.

        The list includes the start value and the target. Return [] when no
        legal path reaches the target.
        """
        cell = self._nearest.get(target)
        return [] if cell is None else self._trace(cell)

    def path_to_cell(self, row: int, col: int) -> list[int]:
        """Return the values on a shortest path to the cell (row, col).

        Return [] when no legal path reaches the cell. Raise ValueError when
        the cell is outside the grid, which includes negative indices.
        """
        if not (0 <= row < self._rows and 0 <= col < self._cols):
            raise ValueError("cell is outside the grid")
        cell = row * self._cols + col
        return self._trace(cell) if cell in self._parent else []


class ReadyPathFinder:
    """Answer the same lookups with one full path stored per reachable cell.

    Raise ValueError when the rows have different lengths.
    """

    def __init__(self, grid: Grid) -> None:
        rows, cols = _shape(grid)
        values = [value for row in grid for value in row]
        self._paths: dict[int, tuple[int, ...]] = {}
        self._nearest: dict[int, int] = {}
        if not values:
            return
        self._paths[0] = (values[0],)
        self._nearest[values[0]] = 0
        queue = deque([0])
        while queue:
            cell = queue.popleft()
            for nxt in _neighbors(cell, rows, cols):
                if nxt in self._paths or values[nxt] <= values[cell]:
                    continue
                # This line copies the whole prefix, which costs the memory.
                self._paths[nxt] = self._paths[cell] + (values[nxt],)
                self._nearest.setdefault(values[nxt], nxt)
                queue.append(nxt)

    def find(self, target: int) -> list[int]:
        """Return the values on a shortest path to any cell holding target.

        The list includes the start value and the target. Return [] when no
        legal path reaches the target.
        """
        cell = self._nearest.get(target)
        return [] if cell is None else list(self._paths[cell])

    def stored_values(self) -> int:
        """Return the summed length of the stored paths, one per reachable cell."""
        return sum(len(path) for path in self._paths.values())


def fewest_moves(grid: Grid) -> list[list[Optional[int]]]:
    """Return the fewest legal moves from the top-left cell to every cell.

    The result has the shape of the grid. The start cell holds 0, and a cell
    that no legal path reaches holds None. Raise ValueError when the rows
    have different lengths.
    """
    rows, cols = _shape(grid)
    if not cols:
        return [[] for _ in range(rows)]
    values = [value for row in grid for value in row]
    dist: list[Optional[int]] = [None] * len(values)
    dist[0] = 0
    # Every legal move goes to a larger value. When a cell comes up in value
    # order, all cells that can step into it are already final.
    for cell in sorted(range(len(values)), key=values.__getitem__):
        here = dist[cell]
        if here is None:
            continue
        for nxt in _neighbors(cell, rows, cols):
            if values[nxt] > values[cell]:
                known = dist[nxt]
                if known is None or here + 1 < known:
                    dist[nxt] = here + 1
    return [dist[r * cols:(r + 1) * cols] for r in range(rows)]
