"""q017: can the goal cell be reached on a grid with obstacles."""

from __future__ import annotations

from collections import deque
from collections.abc import Sequence

Grid = Sequence[Sequence[int]]
Cell = tuple[int, int]


def can_reach(grid: Grid, start: Cell, goal: Cell, diagonal: bool = False) -> bool:
    """Return True when moves over free cells lead from start to goal.

    The grid holds 0 for a free cell and 1 for an obstacle. A move goes up, down,
    left or right, and also to the four corner cells when diagonal is True.
    Return False when either end is blocked. A free cell reaches itself.
    Raise ValueError for a malformed grid or a cell outside it.
    """
    board = _Board(grid, diagonal)
    source, target = board.index(start), board.index(goal)
    blocked = board.blocked  # a private copy, so it can also mark visited cells
    if blocked[source] or blocked[target]:
        return False
    if source == target:
        return True

    # Depth-first search with an explicit stack, so a long route cannot exceed
    # the recursion limit.
    stack = [source]
    blocked[source] = 1
    while stack:
        cell = stack.pop()
        for offset in board.offsets:
            neighbor = cell + offset
            if blocked[neighbor]:
                continue
            if neighbor == target:
                return True
            blocked[neighbor] = 1  # mark on entry, so each cell enters once
            stack.append(neighbor)
    return False


def find_route(
    grid: Grid, start: Cell, goal: Cell, diagonal: bool = False
) -> list[Cell]:
    """Return the cells of a route with the fewest moves, both ends included.

    Return an empty list when no route exists or when either end is blocked.
    Any route with the fewest moves is accepted. The rules for the grid, the
    moves and ValueError are the same as for can_reach.
    """
    board = _Board(grid, diagonal)
    source, target = board.index(start), board.index(goal)
    if board.blocked[source] or board.blocked[target]:
        return []

    # Breadth-first search from the goal. Then came_from points toward the goal,
    # and the route reads forward from the start without a reversal.
    came_from = {target: target}
    queue = deque([target])
    while queue and source not in came_from:
        cell = queue.popleft()
        for offset in board.offsets:
            neighbor = cell + offset
            if not board.blocked[neighbor] and neighbor not in came_from:
                came_from[neighbor] = cell
                queue.append(neighbor)
    if source not in came_from:
        return []

    route = [source]
    while route[-1] != target:
        route.append(came_from[route[-1]])
    return [board.cell(index) for index in route]


class GridQueries:
    """Answers reachability queries on one grid whose obstacles may disappear."""

    def __init__(self, grid: Grid, diagonal: bool = False) -> None:
        """Store a private copy of the grid.

        Raise ValueError for a malformed grid.
        """
        self._board = _Board(grid, diagonal)
        # Union-find over the flat cell indices.
        self._parent = list(range(len(self._board.blocked)))
        self._size = [1] * len(self._parent)
        for index, is_blocked in enumerate(self._board.blocked):
            if not is_blocked:
                self._join_neighbors(index)

    def can_reach(self, start: Cell, goal: Cell) -> bool:
        """Return True when start and goal are connected on the current grid.

        Return False when either end is blocked.
        Raise ValueError for a cell outside the grid.
        """
        source, target = self._board.index(start), self._board.index(goal)
        if self._board.blocked[source] or self._board.blocked[target]:
            return False
        return self._find(source) == self._find(target)

    def open_cell(self, cell: Cell) -> bool:
        """Turn an obstacle into a free cell for good.

        Return True if the cell was blocked and False if it was already free.
        Raise ValueError for a cell outside the grid.
        """
        index = self._board.index(cell)
        if not self._board.blocked[index]:
            return False
        self._board.blocked[index] = 0
        self._join_neighbors(index)
        return True

    def _join_neighbors(self, index: int) -> None:
        for offset in self._board.offsets:
            if not self._board.blocked[index + offset]:
                self._union(index, index + offset)

    def _find(self, index: int) -> int:
        """Return the representative of a group and shorten the path to it."""
        parent = self._parent
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def _union(self, first: int, second: int) -> None:
        """Merge two groups by hanging the smaller one under the larger one."""
        first, second = self._find(first), self._find(second)
        if first == second:
            return
        if self._size[first] < self._size[second]:
            first, second = second, first
        self._parent[second] = first
        self._size[first] += self._size[second]


class _Board:
    """A validated flat copy of the grid with a blocked border around it.

    The border replaces the bounds checks, and a neighbor is one addition away.
    """

    def __init__(self, grid: Grid, diagonal: bool) -> None:
        if not isinstance(grid, (list, tuple)) or not grid:
            raise ValueError("the grid must be a non-empty list of rows")
        if not all(isinstance(row, (list, tuple)) for row in grid):
            raise ValueError("every row must be a list or a tuple")
        if len(grid[0]) == 0:
            raise ValueError("the grid needs at least one column")
        self.rows, self.columns = len(grid), len(grid[0])
        self._width = self.columns + 2
        self.blocked = bytearray(b"\x01" * self._width)
        for row in grid:
            if len(row) != self.columns:
                raise ValueError("all rows must have the same length")
            if any(type(value) is not int or value not in (0, 1) for value in row):
                raise ValueError("every cell must be the integer 0 or 1")
            self.blocked += b"\x01" + bytes(row) + b"\x01"
        self.blocked += b"\x01" * self._width
        self.offsets = [-self._width, self._width, -1, 1]
        if diagonal:
            self.offsets += [
                -self._width - 1, -self._width + 1,
                self._width - 1, self._width + 1,
            ]

    def index(self, cell: Cell) -> int:
        """Return the flat index of a (row, column) pair, or raise ValueError."""
        if (
            not isinstance(cell, (tuple, list))
            or len(cell) != 2
            or any(type(part) is not int for part in cell)
        ):
            raise ValueError("a cell is a pair of integers")
        row, column = cell
        if not (0 <= row < self.rows and 0 <= column < self.columns):
            raise ValueError(f"cell {cell} is outside the grid")
        return (row + 1) * self._width + column + 1

    def cell(self, index: int) -> Cell:
        """Return the (row, column) pair of a flat index."""
        row, column = divmod(index, self._width)
        return row - 1, column - 1
