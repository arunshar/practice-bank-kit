"""Island size queries on a binary grid, for a fixed grid and a growing one."""

from bisect import bisect_left
from collections import Counter
from typing import List, Sequence, Tuple

_FOUR = ((-1, 0), (1, 0), (0, -1), (0, 1))
_EIGHT = _FOUR + ((-1, -1), (-1, 1), (1, -1), (1, 1))


def _offsets(directions: int) -> Tuple[Tuple[int, int], ...]:
    """Return the (row, column) steps for the neighbor rule."""
    if directions == 4:
        return _FOUR
    if directions == 8:
        return _EIGHT
    raise ValueError("directions must be 4 or 8")


def _check_size(size: int) -> None:
    """Reject values such as 2.0 and True, which would match an int key."""
    if isinstance(size, bool) or not isinstance(size, int):
        raise TypeError("size must be an int")


def _component_sizes(grid: Sequence[Sequence[int]], directions: int) -> List[int]:
    """Return the final size of every island, one entry per island."""
    steps = _offsets(directions)
    rows = len(grid)
    cols = len(grid[0]) if rows else 0

    # Copy the land into a flat array. The copy doubles as the visited marker,
    # so the caller's grid stays unchanged.
    unvisited = bytearray(rows * cols)
    for r, row in enumerate(grid):
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for c, cell in enumerate(row):
            if cell == 1:
                unvisited[r * cols + c] = 1
            elif cell != 0:
                raise ValueError("every cell must be 0 or 1")

    sizes: List[int] = []
    for start in range(rows * cols):
        if not unvisited[start]:
            continue
        unvisited[start] = 0  # Mark on push, so no cell enters the stack twice.
        stack = [start]
        size = 0
        while stack:
            r, c = divmod(stack.pop(), cols)
            size += 1
            for dr, dc in steps:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols:
                    neighbor = nr * cols + nc
                    if unvisited[neighbor]:
                        unvisited[neighbor] = 0
                        stack.append(neighbor)
        sizes.append(size)  # The island is complete only at this point.
    return sizes


class IslandSizes:
    """Answer questions about the island sizes of one fixed binary grid.

    directions is 4 or 8 and sets which cells count as neighbors.
    Raise ValueError for a bad grid or a bad directions value.
    """

    def __init__(self, grid: Sequence[Sequence[int]], directions: int = 4) -> None:
        self._count = Counter(_component_sizes(grid, directions))
        self._distinct = sorted(self._count)

    def isSizeExist(self, size: int) -> bool:
        """Return True when some island has exactly size cells.

        Raise TypeError when size is not an int.
        """
        _check_size(size)
        return size in self._count

    def count_of_size(self, size: int) -> int:
        """Return the number of islands that have exactly size cells.

        Raise TypeError when size is not an int.
        """
        _check_size(size)
        return self._count[size]  # A Counter returns 0 and stores nothing here.

    def exists_between(self, low: int, high: int) -> bool:
        """Return True when some island size s satisfies low <= s <= high.

        Raise TypeError when an end is not an int.
        """
        _check_size(low)
        _check_size(high)
        # The smallest size that is at least low decides the answer.
        i = bisect_left(self._distinct, low)
        return i < len(self._distinct) and self._distinct[i] <= high


class GrowingIslands:
    """Answer island size questions while water cells turn into land.

    The grid has rows by cols cells and starts as all water.
    Raise ValueError for a negative dimension or a bad directions value.
    """

    def __init__(self, rows: int, cols: int, directions: int = 4) -> None:
        if rows < 0 or cols < 0:
            raise ValueError("rows and cols must not be negative")
        self._steps = _offsets(directions)
        self._rows = rows
        self._cols = cols
        self._parent = [-1] * (rows * cols)  # -1 means water.
        self._size = [0] * (rows * cols)  # This is valid at a root only.
        self._count: Counter = Counter()  # It maps a size to its islands.

    def _find(self, cell: int) -> int:
        """Return the root of a land cell and halve the path on the way."""
        parent = self._parent
        while parent[cell] != cell:
            parent[cell] = parent[parent[cell]]
            cell = parent[cell]
        return cell

    def _forget(self, size: int) -> None:
        """Remove one island of this size, and drop the key at zero."""
        self._count[size] -= 1
        if not self._count[size]:
            del self._count[size]

    def add_land(self, row: int, col: int) -> bool:
        """Turn one cell into land. Return True when it was water before.

        Raise ValueError when the cell is outside the grid.
        """
        if not (0 <= row < self._rows and 0 <= col < self._cols):
            raise ValueError("cell is outside the grid")
        cell = row * self._cols + col
        if self._parent[cell] != -1:
            return False

        self._parent[cell] = cell
        self._size[cell] = 1
        root = cell
        for dr, dc in self._steps:
            nr, nc = row + dr, col + dc
            if not (0 <= nr < self._rows and 0 <= nc < self._cols):
                continue
            neighbor = nr * self._cols + nc
            if self._parent[neighbor] == -1:
                continue
            other = self._find(neighbor)
            if other == root:
                continue  # Two neighbors can belong to the same island.
            self._forget(self._size[other])
            if self._size[other] > self._size[root]:
                root, other = other, root
            self._parent[other] = root
            self._size[root] += self._size[other]
        # Record only the final merged size.
        self._count[self._size[root]] += 1
        return True

    def isSizeExist(self, size: int) -> bool:
        """Return True when some current island has exactly size cells.

        Raise TypeError when size is not an int.
        """
        _check_size(size)
        return size in self._count
