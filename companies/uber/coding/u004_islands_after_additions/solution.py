"""u004: count the islands on a map after each cell of land is added."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

LAND = "1"
WATER = "0"
EMPTY, FRESH, ROTTEN = 0, 1, 2

_STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _is_int(value: object) -> bool:
    """True for a real integer. bool is a subclass of int, so it is excluded."""
    return isinstance(value, int) and not isinstance(value, bool)


class _Groups:
    """Disjoint groups of integer ids, held in dictionaries so only added ids cost memory."""

    def __init__(self) -> None:
        self._parent: dict[int, int] = {}
        self._size: dict[int, int] = {}  # correct only for the root of a group

    def __contains__(self, item: int) -> bool:
        return item in self._parent

    def add(self, item: int) -> None:
        self._parent[item] = item
        self._size[item] = 1

    def find(self, item: int) -> int:
        parent = self._parent
        while parent[item] != item:
            parent[item] = parent[parent[item]]  # path halving, with no recursion
            item = parent[item]
        return item

    def union(self, a: int, b: int) -> bool:
        """Join two groups. Return False when a and b were already together."""
        a, b = self.find(a), self.find(b)
        if a == b:
            return False
        if self._size[a] < self._size[b]:
            a, b = b, a
        self._parent[b] = a
        # The smaller root is never read again, so its size can go.
        self._size[a] += self._size.pop(b)
        return True

    def size(self, item: int) -> int:
        return self._size[self.find(item)]


def _pairs(positions: Iterable[Sequence[int]]) -> Iterable[tuple[int, int]]:
    for position in positions:
        try:
            r, c = position
        except (TypeError, ValueError):
            raise ValueError("each position must hold a row and a column") from None
        yield r, c


def num_islands2(m: int, n: int, positions: Iterable[Sequence[int]]) -> list[int]:
    """Return the number of islands after each position [r, c] becomes land, in order.

    Cells connect up, down, left and right. A repeated position still gets an entry.
    Raise ValueError when m or n is not an integer >= 1, or when a position is not
    two integers inside the map.
    """
    island_map = IslandMap(m, n)
    return [island_map.add_land(r, c) for r, c in _pairs(positions)]


def largest_island_sizes(m: int, n: int, positions: Iterable[Sequence[int]]) -> list[int]:
    """Return the size of the largest island after each position becomes land, in order.

    The size is a number of cells. The input rules are the same as for num_islands2.
    """
    island_map = IslandMap(m, n)
    sizes = []
    for r, c in _pairs(positions):
        island_map.add_land(r, c)
        sizes.append(island_map.largest())
    return sizes


def solve_text(text: str) -> str:
    """Return the counts for an input given as text, separated by single spaces.

    The numbers are m, n, k and then k pairs of r and c. Any whitespace may separate
    them, so "m n k" on one line and "m n" above "k" are both accepted. Raise
    ValueError for anything but ASCII digits, for a wrong amount of numbers, and for
    every input that num_islands2 rejects.
    """
    tokens = text.split()
    for token in tokens:
        if any(ch not in "0123456789" for ch in token):
            raise ValueError(f"bad number {token!r}")
    numbers = [int(token) for token in tokens]
    if len(numbers) < 3 or len(numbers) != 3 + 2 * numbers[2]:
        raise ValueError("expected m, n, k and then k pairs")
    m, n = numbers[0], numbers[1]
    return " ".join(map(str, num_islands2(m, n, list(zip(numbers[3::2], numbers[4::2])))))


class IslandMap:
    """An m by n map that starts as all water and gains land one cell at a time.

    The stored state may grow with the number of land cells, but not with m * n.
    """

    def __init__(self, m: int, n: int) -> None:
        """Start with no land. Raise ValueError unless m and n are integers >= 1."""
        if not _is_int(m) or not _is_int(n) or m < 1 or n < 1:
            raise ValueError("m and n must be integers of at least 1")
        self._m = m
        self._n = n
        self._groups = _Groups()
        self._count = 0
        self._largest = 0

    def add_land(self, r: int, c: int) -> int:
        """Turn cell (r, c) into land and return the number of islands afterwards.

        A cell that is already land changes nothing. Raise ValueError, and change
        nothing, when r or c is not an integer or the cell is outside the map.
        """
        if not _is_int(r) or not _is_int(c):
            raise ValueError("r and c must be integers")
        if not (0 <= r < self._m and 0 <= c < self._n):
            raise ValueError(f"cell ({r}, {c}) is outside the map")
        cell = r * self._n + c
        if cell in self._groups:
            return self._count

        self._groups.add(cell)
        self._count += 1  # the new cell is an island of its own at first
        for dr, dc in _STEPS:
            nr, nc = r + dr, c + dc
            # Check the bounds before flattening. Otherwise the last cell of one row
            # and the first cell of the next row would look like neighbors.
            if 0 <= nr < self._m and 0 <= nc < self._n:
                other = nr * self._n + nc
                if other in self._groups and self._groups.union(cell, other):
                    self._count -= 1  # two different islands became one
        # Only the island of the new cell grew, so no other island needs a look.
        self._largest = max(self._largest, self._groups.size(cell))
        return self._count

    def count(self) -> int:
        """Return the number of islands now."""
        return self._count

    def largest(self) -> int:
        """Return the number of cells in the largest island now, or 0 with no land."""
        return self._largest


def num_islands(grid: Sequence[Sequence[str]]) -> int:
    """Return the number of islands in a finished grid of "1" (land) and "0" (water).

    The grid is not modified, and a grid with no rows has 0 islands. Raise ValueError
    for one bare string, an empty row, rows of different lengths, or any other cell.
    """
    if isinstance(grid, str):
        raise ValueError("grid must be a list of rows, not one string")
    if not grid:
        return 0
    cols = len(grid[0])
    island_map = IslandMap(len(grid), cols)  # rejects an empty first row
    for r, row in enumerate(grid):
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for c, cell in enumerate(row):
            if cell == LAND:
                island_map.add_land(r, c)
            elif cell != WATER:
                raise ValueError(f"unknown cell {cell!r}")
    return island_map.count()


def minutes_until_all_rotten(grid: Sequence[Sequence[int]]) -> int:
    """Return how many minutes pass until no orange is fresh, or -1 if some stay fresh.

    In each minute, every FRESH cell that has a ROTTEN cell directly above, below, left
    or right of it becomes ROTTEN. EMPTY cells never change. The grid is not modified.
    The answer is 0 when no cell is FRESH at the start. Raise ValueError for rows of
    different lengths or for a value that is not the integer EMPTY, FRESH or ROTTEN.
    """
    fresh: set[tuple[int, int]] = set()
    frontier: list[tuple[int, int]] = []
    for r, row in enumerate(grid):
        if len(row) != len(grid[0]):
            raise ValueError("all rows must have the same length")
        for c, cell in enumerate(row):
            if not _is_int(cell) or cell not in (EMPTY, FRESH, ROTTEN):
                raise ValueError(f"unknown cell {cell!r}")
            if cell == FRESH:
                fresh.add((r, c))
            elif cell == ROTTEN:
                frontier.append((r, c))
    minutes = 0
    while fresh and frontier:
        # One pass of this loop is one breadth-first layer, which is one minute.
        reached = []
        for r, c in frontier:
            for dr, dc in _STEPS:
                cell = (r + dr, c + dc)
                if cell in fresh:
                    fresh.remove(cell)
                    reached.append(cell)
        frontier = reached
        minutes += 1  # a minute that changes nothing leaves fresh cells, so the result is -1
    return -1 if fresh else minutes
