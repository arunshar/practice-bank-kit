"""Online island counting with union-find.

Land cells are stored sparsely by their flattened id, so memory grows with the
number of additions and never with m * n. Each addition costs near-constant
amortized time. The module also covers the largest-island, text-input,
finished-grid and virus-spread variants.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

LAND = "1"
WATER = "0"
EMPTY, HEALTHY, INFECTED = 0, 1, 2

DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _is_int(value: object) -> bool:
    """Return True for integers, excluding bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def _pairs(positions: Iterable[Sequence[int]]) -> Iterable[tuple[int, int]]:
    """Yield each position as an (r, c) pair."""
    for position in positions:
        try:
            r, c = position
        except (TypeError, ValueError):
            raise ValueError("each position must hold a row and a column") from None
        yield r, c


class IslandMap:
    """An m by n map of water that gains land one cell at a time."""

    def __init__(self, m: int, n: int) -> None:
        if not _is_int(m) or not _is_int(n) or m < 1 or n < 1:
            raise ValueError("m and n must be integers of at least 1")
        self._rows = m
        self._cols = n
        self._parent: dict[int, int] = {}
        self._size: dict[int, int] = {}
        self._count = 0

    def _find(self, cell: int) -> int:
        """Return the root of a land cell, halving the path on the way up."""
        parent = self._parent
        while parent[cell] != cell:
            parent[cell] = parent[parent[cell]]
            cell = parent[cell]
        return cell

    def _union(self, a: int, b: int) -> bool:
        """Merge two islands by size. Return True if they were separate."""
        root_a, root_b = self._find(a), self._find(b)
        if root_a == root_b:
            return False
        if self._size[root_a] < self._size[root_b]:
            root_a, root_b = root_b, root_a
        self._parent[root_b] = root_a
        self._size[root_a] += self._size.pop(root_b)
        return True

    def add_land(self, r: int, c: int) -> int:
        """Turn cell (r, c) into land and return the current number of islands."""
        if not _is_int(r) or not _is_int(c):
            raise ValueError("r and c must be integers")
        if not (0 <= r < self._rows and 0 <= c < self._cols):
            raise ValueError(f"cell ({r}, {c}) is outside the map")

        cell = r * self._cols + c
        if cell in self._parent:
            return self._count

        self._parent[cell] = cell
        self._size[cell] = 1
        self._count += 1
        for dr, dc in DIRECTIONS:
            neighbor = (r + dr) * self._cols + (c + dc)
            if neighbor in self._parent and self._union(cell, neighbor):
                self._count -= 1
        return self._count

    def count(self) -> int:
        """Return the current number of islands."""
        return self._count

    def largest(self) -> int:
        """Return the size of the largest island, or 0 when there is no land."""
        return max(self._size.values(), default=0)


def num_islands2(m: int, n: int, positions: Iterable[Sequence[int]]) -> list[int]:
    """Return the number of islands after each position becomes land."""
    island_map = IslandMap(m, n)
    return [island_map.add_land(r, c) for r, c in _pairs(positions)]


def largest_island_sizes(m: int, n: int, positions: Iterable[Sequence[int]]) -> list[int]:
    """Return the size of the largest island after each position becomes land."""
    island_map = IslandMap(m, n)
    sizes: list[int] = []
    for r, c in _pairs(positions):
        island_map.add_land(r, c)
        sizes.append(island_map.largest())
    return sizes


def solve_text(text: str) -> str:
    """Parse "m n k" and k pairs "r c", and return the counts joined by spaces."""
    tokens = text.split()
    if not all(token.isascii() and token.isdigit() for token in tokens):
        raise ValueError("the input may only hold non-negative integers")
    numbers = [int(token) for token in tokens]
    if len(numbers) < 3:
        raise ValueError("expected m, n and k")
    m, n, k = numbers[:3]
    coords = numbers[3:]
    if len(coords) != 2 * k:
        raise ValueError(f"expected {k} positions")
    positions = list(zip(coords[::2], coords[1::2]))
    return " ".join(map(str, num_islands2(m, n, positions)))


def num_islands(grid: Sequence[Sequence[str]]) -> int:
    """Return the number of islands in a finished grid of "1" and "0" cells."""
    if isinstance(grid, str):
        raise ValueError("grid must be a list of rows")
    if not grid:
        return 0
    cols = len(grid[0])
    island_map = IslandMap(len(grid), cols)
    for r, row in enumerate(grid):
        if len(row) != cols:
            raise ValueError("all rows must have the same length")
        for c, cell in enumerate(row):
            if cell not in (LAND, WATER):
                raise ValueError(f"unknown cell {cell!r}")
            if cell == LAND:
                island_map.add_land(r, c)
    return island_map.count()


def rounds_to_infect(grid: Sequence[Sequence[int]]) -> int:
    """Return the rounds until no healthy cell is left, or -1 if that never happens.

    Runs a multi-source breadth-first search in which each layer is one round.
    """
    healthy: set[tuple[int, int]] = set()
    frontier: list[tuple[int, int]] = []
    for r, row in enumerate(grid):
        if len(row) != len(grid[0]):
            raise ValueError("all rows must have the same length")
        for c, cell in enumerate(row):
            if not _is_int(cell) or cell not in (EMPTY, HEALTHY, INFECTED):
                raise ValueError(f"unknown cell {cell!r}")
            if cell == HEALTHY:
                healthy.add((r, c))
            elif cell == INFECTED:
                frontier.append((r, c))

    rounds = -1
    while frontier:
        rounds += 1
        next_frontier: list[tuple[int, int]] = []
        for r, c in frontier:
            for dr, dc in DIRECTIONS:
                cell = (r + dr, c + dc)
                if cell in healthy:
                    healthy.remove(cell)
                    next_frontier.append(cell)
        frontier = next_frontier
    return -1 if healthy else rounds
