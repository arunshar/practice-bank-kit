"""g002: Number of Islands family.

Every traversal here is iterative, so a 1000 by 1000 grid of land never hits
Python's recursion limit. No function modifies its input grid.
"""

from __future__ import annotations

from collections import deque
from typing import Hashable, Iterable, List, Optional, Sequence, Set, Tuple

Grid = Sequence[Sequence[Hashable]]
Cell = Tuple[int, int]

FOUR_DIRS: Tuple[Cell, ...] = ((1, 0), (-1, 0), (0, 1), (0, -1))
EIGHT_DIRS: Tuple[Cell, ...] = FOUR_DIRS + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def _dims(grid: Grid) -> Tuple[int, int]:
    """Return (rows, cols), treating an empty grid or empty rows as 0 by 0."""
    if not grid or not grid[0]:
        return 0, 0
    return len(grid), len(grid[0])


def _bfs(grid: Grid, start: Cell, target: Hashable, dirs: Sequence[Cell],
         seen: List[List[bool]]) -> List[Cell]:
    """Visit every cell equal to `target` connected to `start`. Marks `seen`."""
    rows, cols = len(grid), len(grid[0])
    sr, sc = start
    seen[sr][sc] = True
    queue = deque([start])
    region: List[Cell] = []
    while queue:
        r, c = queue.popleft()
        region.append((r, c))
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            if (0 <= nr < rows and 0 <= nc < cols and not seen[nr][nc]
                    and grid[nr][nc] == target):
                seen[nr][nc] = True  # mark on enqueue so no cell is queued twice
                queue.append((nr, nc))
    return region


# ---------------------------------------------------------------------------
# Base problem and diagonal variant: BFS. O(R*C) time, O(R*C) space.
# ---------------------------------------------------------------------------
def num_islands(grid: Grid, land: Hashable = 1, diagonal: bool = False) -> int:
    """Count connected land regions. `diagonal=True` uses 8-way connectivity."""
    rows, cols = _dims(grid)
    if rows == 0:
        return 0
    dirs = EIGHT_DIRS if diagonal else FOUR_DIRS
    seen = [[False] * cols for _ in range(rows)]
    count = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == land and not seen[r][c]:
                count += 1
                _bfs(grid, (r, c), land, dirs, seen)
    return count


# ---------------------------------------------------------------------------
# Union-Find (disjoint set union) with path halving and union by size.
# ---------------------------------------------------------------------------
class UnionFind:
    """Disjoint sets over ids 0..n-1 that also tracks the number of sets."""

    def __init__(self, n: int) -> None:
        self.parent: List[int] = list(range(n))
        self.size: List[int] = [1] * n
        self.sets: int = n

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]  # path halving
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> bool:
        """Merge the sets of a and b. Return True when they were separate."""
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
    """Union-Find rewrite of the static count. O(R*C * alpha(R*C)) time."""
    rows, cols = _dims(grid)
    if rows == 0:
        return 0
    uf = UnionFind(rows * cols)
    land_cells = 0
    # Only look "backward" (already scanned neighbors), so each edge is seen once.
    back = ((-1, 0), (0, -1), (-1, -1), (-1, 1)) if diagonal else ((-1, 0), (0, -1))
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != land:
                continue
            land_cells += 1
            for dr, dc in back:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == land:
                    uf.union(r * cols + c, nr * cols + nc)
    # Water cells are singleton sets that were never merged, so subtract them.
    water = rows * cols - land_cells
    return uf.sets - water


# ---------------------------------------------------------------------------
# Follow-up 1: streaming add-land. Each add is O(alpha(m*n)) amortized.
# ---------------------------------------------------------------------------
class IslandCounter:
    """Online island count for an m by n grid that starts as all water."""

    def __init__(self, m: int, n: int, diagonal: bool = False) -> None:
        if m < 0 or n < 0:
            raise ValueError("grid dimensions must be non-negative")
        self.m, self.n = m, n
        self.dirs = EIGHT_DIRS if diagonal else FOUR_DIRS
        self.uf = UnionFind(m * n)
        self.is_land = [False] * (m * n)
        self.count = 0

    def add_land(self, r: int, c: int) -> int:
        """Turn (r, c) into land and return the island count afterwards."""
        if not (0 <= r < self.m and 0 <= c < self.n):
            raise ValueError(f"position {(r, c)} is outside the grid")
        idx = r * self.n + c
        if self.is_land[idx]:
            return self.count  # duplicate add changes nothing
        self.is_land[idx] = True
        self.count += 1  # the new cell starts as its own island
        for dr, dc in self.dirs:
            nr, nc = r + dr, c + dc
            if 0 <= nr < self.m and 0 <= nc < self.n:
                nidx = nr * self.n + nc
                if self.is_land[nidx] and self.uf.union(idx, nidx):
                    self.count -= 1  # each successful merge removes one island
        return self.count


def num_islands_streaming(m: int, n: int, positions: Iterable[Sequence[int]],
                          diagonal: bool = False) -> List[int]:
    """Return the island count after each position in `positions` becomes land."""
    counter = IslandCounter(m, n, diagonal)
    return [counter.add_land(p[0], p[1]) for p in positions]


# ---------------------------------------------------------------------------
# Follow-up 2: lakes. Water regions that never touch the border.
# ---------------------------------------------------------------------------
def count_lakes(grid: Grid, water: Hashable = 0, diagonal_water: bool = False) -> int:
    """Count enclosed water regions. Border-touching water is open sea."""
    rows, cols = _dims(grid)
    if rows == 0:
        return 0
    dirs = EIGHT_DIRS if diagonal_water else FOUR_DIRS
    seen = [[False] * cols for _ in range(rows)]
    lakes = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == water and not seen[r][c]:
                region = _bfs(grid, (r, c), water, dirs, seen)
                touches_border = any(
                    rr == 0 or cc == 0 or rr == rows - 1 or cc == cols - 1
                    for rr, cc in region)
                if not touches_border:
                    lakes += 1
    return lakes


# ---------------------------------------------------------------------------
# Variant 3: satellite image with "X" land, "." water, and a query coordinate.
# ---------------------------------------------------------------------------
def region_at(grid: Grid, r: int, c: int, land: Hashable = "X",
              diagonal: bool = False) -> Set[Cell]:
    """Return the set of cells in the land region containing (r, c)."""
    rows, cols = _dims(grid)
    if not (0 <= r < rows and 0 <= c < cols):
        raise ValueError(f"coordinate {(r, c)} is outside the image")
    if grid[r][c] != land:
        return set()
    seen = [[False] * cols for _ in range(rows)]
    dirs = EIGHT_DIRS if diagonal else FOUR_DIRS
    return set(_bfs(grid, (r, c), land, dirs, seen))


def island_size_at(grid: Grid, r: int, c: int, land: Hashable = "X",
                   diagonal: bool = False) -> int:
    """Return the area of the land region containing (r, c), or 0 for water."""
    return len(region_at(grid, r, c, land, diagonal))


def parse_image(rows: Sequence[str]) -> List[List[str]]:
    """Turn a list of strings like 'XX..' into a grid of single characters."""
    return [list(row) for row in rows]


def largest_island(grid: Grid, land: Hashable = 1,
                   diagonal: bool = False) -> Optional[int]:
    """Return the largest island area, or None when there is no land."""
    rows, cols = _dims(grid)
    if rows == 0:
        return None
    dirs = EIGHT_DIRS if diagonal else FOUR_DIRS
    seen = [[False] * cols for _ in range(rows)]
    best: Optional[int] = None
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == land and not seen[r][c]:
                size = len(_bfs(grid, (r, c), land, dirs, seen))
                best = size if best is None else max(best, size)
    return best
