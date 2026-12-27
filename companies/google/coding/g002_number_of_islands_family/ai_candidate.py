"""Number of Islands: static count, Union-Find, streaming add-land, lakes, and
the satellite-image query.

All traversals are iterative BFS, so large grids are safe from Python's
recursion limit. Input grids are never modified.
"""

from __future__ import annotations

from collections import deque
from typing import Hashable, Iterable, List, Optional, Sequence, Set, Tuple

Grid = Sequence[Sequence[Hashable]]
Cell = Tuple[int, int]

FOUR_DIRS: Tuple[Cell, ...] = ((1, 0), (-1, 0), (0, 1), (0, -1))
EIGHT_DIRS: Tuple[Cell, ...] = FOUR_DIRS + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def _shape(grid: Grid) -> Tuple[int, int]:
    """Return (rows, cols) for the grid, or (0, 0) when it is empty."""
    if not grid or not grid[0]:
        return 0, 0
    return len(grid), len(grid[0])


def _flood(grid: Grid, start: Cell, target: Hashable, dirs: Sequence[Cell],
           visited: List[List[bool]]) -> List[Cell]:
    """BFS from `start` over cells equal to `target` and return the region."""
    rows, cols = len(grid), len(grid[0])
    queue = deque([start])
    visited[start[0]][start[1]] = True
    region: List[Cell] = []
    while queue:
        r, c = queue.popleft()
        region.append((r, c))
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols:
                if not visited[nr][nc] and grid[nr][nc] == target:
                    visited[nr][nc] = True
                    queue.append((nr, nc))
    return region


def num_islands(grid: Grid, land: Hashable = 1, diagonal: bool = False) -> int:
    """Count islands with BFS. Set `diagonal=True` for 8-way connectivity."""
    rows, cols = _shape(grid)
    if rows == 0:
        return 0
    dirs = EIGHT_DIRS if diagonal else FOUR_DIRS
    visited = [[False] * cols for _ in range(rows)]
    islands = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == land and not visited[r][c]:
                _flood(grid, (r, c), land, dirs, visited)
                islands += 1
    return islands


class UnionFind:
    """Disjoint-set union with path halving and union by size."""

    def __init__(self, n: int) -> None:
        self.parent: List[int] = list(range(n))
        self.size: List[int] = [1] * n
        self.sets: int = n

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> bool:
        """Merge the sets holding a and b. Return True if a merge happened."""
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        self.sets -= 1
        return True


def num_islands_uf(grid: Grid, land: Hashable = 1, diagonal: bool = False) -> int:
    """Count islands with Union-Find in O(R*C * alpha(R*C)) time."""
    rows, cols = _shape(grid)
    if rows == 0:
        return 0
    uf = UnionFind(rows * cols)
    neighbors = [(-1, 0), (0, -1)]
    if diagonal:
        neighbors.append((-1, -1))
    water = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != land:
                water += 1
                continue
            for dr, dc in neighbors:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == land:
                    uf.union(r * cols + c, nr * cols + nc)
    return uf.sets - water


class IslandCounter:
    """Online island counter for an m x n grid that starts as all water."""

    def __init__(self, m: int, n: int, diagonal: bool = False) -> None:
        if m < 0 or n < 0:
            raise ValueError("grid dimensions must be non-negative")
        self.m, self.n = m, n
        self.dirs = EIGHT_DIRS if diagonal else FOUR_DIRS
        self.uf = UnionFind(m * n)
        self.is_land = [False] * (m * n)
        self.count = 0

    def add_land(self, r: int, c: int) -> int:
        """Mark (r, c) as land and return the current number of islands."""
        if not (0 <= r < self.m and 0 <= c < self.n):
            raise ValueError(f"position {(r, c)} is outside the grid")
        idx = r * self.n + c
        self.is_land[idx] = True
        self.count += 1
        for dr, dc in self.dirs:
            nr, nc = r + dr, c + dc
            if 0 <= nr < self.m and 0 <= nc < self.n:
                nidx = nr * self.n + nc
                if self.is_land[nidx] and self.uf.union(idx, nidx):
                    self.count -= 1
        return self.count


def num_islands_streaming(m: int, n: int, positions: Iterable[Sequence[int]],
                          diagonal: bool = False) -> List[int]:
    """Return the island count after each position is turned into land."""
    counter = IslandCounter(m, n, diagonal)
    return [counter.add_land(p[0], p[1]) for p in positions]


def count_lakes(grid: Grid, water: Hashable = 0, diagonal_water: bool = False) -> int:
    """Count water regions that do not touch the border of the grid."""
    rows, cols = _shape(grid)
    if rows == 0:
        return 0
    dirs = EIGHT_DIRS if diagonal_water else FOUR_DIRS
    visited = [[False] * cols for _ in range(rows)]
    lakes = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != water or visited[r][c]:
                continue
            region = _flood(grid, (r, c), water, dirs, visited)
            on_border = any(
                rr in (0, rows - 1) or cc in (0, cols - 1) for rr, cc in region)
            if not on_border:
                lakes += 1
    return lakes


def region_at(grid: Grid, r: int, c: int, land: Hashable = "X",
              diagonal: bool = False) -> Set[Cell]:
    """Return every cell of the land region that contains (r, c)."""
    rows, cols = _shape(grid)
    if r >= rows or c >= cols:
        raise ValueError(f"coordinate {(r, c)} is outside the image")
    if grid[r][c] != land:
        return set()
    visited = [[False] * cols for _ in range(rows)]
    dirs = EIGHT_DIRS if diagonal else FOUR_DIRS
    return set(_flood(grid, (r, c), land, dirs, visited))


def island_size_at(grid: Grid, r: int, c: int, land: Hashable = "X",
                   diagonal: bool = False) -> int:
    """Return the area of the land region at (r, c), or 0 if it is water."""
    return len(region_at(grid, r, c, land, diagonal))


def parse_image(rows: Sequence[str]) -> List[List[str]]:
    """Turn a list of strings like 'XX..' into a grid of single characters."""
    return [list(row) for row in rows]


def largest_island(grid: Grid, land: Hashable = 1,
                   diagonal: bool = False) -> Optional[int]:
    """Return the area of the largest island, or None if there is no land."""
    rows, cols = _shape(grid)
    if rows == 0:
        return None
    dirs = EIGHT_DIRS if diagonal else FOUR_DIRS
    visited = [[False] * cols for _ in range(rows)]
    best: Optional[int] = None
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == land and not visited[r][c]:
                size = len(_flood(grid, (r, c), land, dirs, visited))
                best = size if best is None else max(best, size)
    return best
