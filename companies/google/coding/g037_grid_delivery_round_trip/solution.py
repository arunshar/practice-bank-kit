"""g037: Grid delivery round trip visiting every delivery point.

Base problem: start at S, visit every D at least once, return to S, using
4-directional unit moves that avoid '#'. Return the fewest moves or -1.

Plan: run one BFS from S and from each D to get the pairwise distance matrix,
then solve a small traveling salesperson problem with bitmask DP (Held-Karp).
"""

from __future__ import annotations

import heapq
from collections import deque
from typing import Callable, Dict, List, Optional, Sequence, Tuple

Cell = Tuple[int, int]
INF = float("inf")
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


# ---------------------------------------------------------------------------
# Parsing and grid helpers
# ---------------------------------------------------------------------------

def parse_input(text: str) -> List[str]:
    """Parse the practice format: first line 'R C', then R rows of the grid."""
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    if not lines:
        return []
    r, c = map(int, lines[0].split())
    rows = lines[1 : 1 + r]
    if len(rows) != r or any(len(row) != c for row in rows):
        raise ValueError("grid does not match the declared size")
    return rows


def find_points(grid: Sequence[str]) -> Tuple[Cell, List[Cell]]:
    """Return the S cell and the list of D cells in row-major order."""
    start: Optional[Cell] = None
    deliveries: List[Cell] = []
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == "S":
                if start is not None:
                    raise ValueError("more than one S")
                start = (r, c)
            elif ch == "D":
                deliveries.append((r, c))
    if start is None:
        raise ValueError("grid has no S")
    return start, deliveries


def bfs_from(grid: Sequence[str], src: Cell) -> List[List[int]]:
    """Unit-cost BFS from src. Unreached cells hold -1."""
    rows, cols = len(grid), len(grid[0])
    dist = [[-1] * cols for _ in range(rows)]
    dist[src[0]][src[1]] = 0
    q: deque[Cell] = deque([src])
    while q:
        r, c = q.popleft()
        nd = dist[r][c] + 1
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#" and dist[nr][nc] == -1:
                dist[nr][nc] = nd
                q.append((nr, nc))
    return dist


def astar_distance(grid: Sequence[str], src: Cell, dst: Cell) -> int:
    """Point-to-point shortest path with A* and the Manhattan heuristic.

    Manhattan distance never overestimates a 4-directional unit-cost path, so
    the result is exact. Returns -1 when dst is unreachable. This is the
    large-grid follow-up: it explores only cells that look promising.
    """
    if src == dst:
        return 0
    rows, cols = len(grid), len(grid[0])

    def h(cell: Cell) -> int:
        return abs(cell[0] - dst[0]) + abs(cell[1] - dst[1])

    g: Dict[Cell, int] = {src: 0}
    heap: List[Tuple[int, int, Cell]] = [(h(src), 0, src)]
    while heap:
        f, gc, cell = heapq.heappop(heap)
        if cell == dst:
            return gc
        if gc > g.get(cell, INF):  # stale heap entry
            continue
        r, c = cell
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#":
                ng = gc + 1
                if ng < g.get((nr, nc), INF):
                    g[(nr, nc)] = ng
                    heapq.heappush(heap, (ng + h((nr, nc)), ng, (nr, nc)))
    return -1


# ---------------------------------------------------------------------------
# Distance matrix over points of interest
# ---------------------------------------------------------------------------

def distance_matrix(grid: Sequence[str], points: Sequence[Cell], use_astar: bool = False) -> List[List[float]]:
    """Pairwise shortest distances between points (INF when unreachable).

    Default: one BFS per point, O(k * R * C). With use_astar=True, run one A*
    per unordered pair instead, which wins when points are close together on
    a huge grid.
    """
    k = len(points)
    mat: List[List[float]] = [[INF] * k for _ in range(k)]
    if use_astar:
        for i in range(k):
            mat[i][i] = 0
            for j in range(i + 1, k):
                d = astar_distance(grid, points[i], points[j])
                if d >= 0:
                    mat[i][j] = mat[j][i] = d
        return mat
    for i, p in enumerate(points):
        dist = bfs_from(grid, p)
        for j, q in enumerate(points):
            d = dist[q[0]][q[1]]
            if d >= 0:
                mat[i][j] = d
    return mat


# ---------------------------------------------------------------------------
# Held-Karp core
# ---------------------------------------------------------------------------

def _held_karp(mat: List[List[float]], return_to_start: bool) -> float:
    """Bitmask DP over deliveries 1..k-1 with node 0 as the start.

    dp[mask][j] = shortest walk that leaves node 0, covers exactly the
    deliveries in mask, and stands on delivery j (j in mask).
    """
    m = len(mat) - 1  # number of deliveries
    if m == 0:
        return 0
    full = (1 << m) - 1
    dp = [[INF] * m for _ in range(1 << m)]
    for j in range(m):
        dp[1 << j][j] = mat[0][j + 1]
    for mask in range(1, 1 << m):
        row = dp[mask]
        for j in range(m):
            cur = row[j]
            if cur == INF or not (mask >> j) & 1:
                continue
            dj = mat[j + 1]
            rest = full & ~mask
            while rest:
                low = rest & -rest
                nxt = low.bit_length() - 1
                cand = cur + dj[nxt + 1]
                nm = mask | low
                if cand < dp[nm][nxt]:
                    dp[nm][nxt] = cand
                rest ^= low
    if return_to_start:
        return min(dp[full][j] + mat[j + 1][0] for j in range(m))
    return min(dp[full])


def _solve(grid: Sequence[str], return_to_start: bool, use_astar: bool) -> int:
    if not grid or not grid[0]:
        raise ValueError("empty grid")
    start, deliveries = find_points(grid)
    mat = distance_matrix(grid, [start] + deliveries, use_astar=use_astar)
    best = _held_karp(mat, return_to_start)
    return -1 if best == INF else int(best)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def min_round_trip(grid: Sequence[str], use_astar: bool = False) -> int:
    """Base problem: fewest moves from S through every D and back to S, or -1."""
    return _solve(grid, return_to_start=True, use_astar=use_astar)


def min_one_way(grid: Sequence[str]) -> int:
    """Variant: visit every D starting from S, ending anywhere (no return)."""
    return _solve(grid, return_to_start=False, use_astar=False)


def min_round_trip_with_order(grid: Sequence[str]) -> Tuple[int, List[Cell]]:
    """Variant: also return one optimal visiting order of the D cells.

    Returns (-1, []) when impossible. Ties break toward the lowest index.
    """
    start, deliveries = find_points(grid)
    mat = distance_matrix(grid, [start] + deliveries)
    m = len(deliveries)
    if m == 0:
        return 0, []
    full = (1 << m) - 1
    dp = [[INF] * m for _ in range(1 << m)]
    parent = [[-1] * m for _ in range(1 << m)]
    for j in range(m):
        dp[1 << j][j] = mat[0][j + 1]
    for mask in range(1, 1 << m):
        for j in range(m):
            if dp[mask][j] == INF or not (mask >> j) & 1:
                continue
            for nxt in range(m):
                if (mask >> nxt) & 1:
                    continue
                nm = mask | (1 << nxt)
                cand = dp[mask][j] + mat[j + 1][nxt + 1]
                if cand < dp[nm][nxt]:
                    dp[nm][nxt] = cand
                    parent[nm][nxt] = j
    best, last = INF, -1
    for j in range(m):
        total = dp[full][j] + mat[j + 1][0]
        if total < best:
            best, last = total, j
    if best == INF:
        return -1, []
    order: List[int] = []
    mask = full
    while last != -1:
        order.append(last)
        prev = parent[mask][last]
        mask ^= 1 << last
        last = prev
    order.reverse()
    return int(best), [deliveries[i] for i in order]


def min_round_trip_weighted(grid: Sequence[str], cost: Callable[[str], int]) -> int:
    """Variant: entering a cell costs cost(ch) >= 1 instead of 1.

    Uses Dijkstra from each point of interest, then the same Held-Karp step.
    """
    start, deliveries = find_points(grid)
    points = [start] + deliveries
    rows, cols = len(grid), len(grid[0])
    k = len(points)
    mat: List[List[float]] = [[INF] * k for _ in range(k)]
    for i, p in enumerate(points):
        dist = [[INF] * cols for _ in range(rows)]
        dist[p[0]][p[1]] = 0
        heap: List[Tuple[float, int, int]] = [(0, p[0], p[1])]
        while heap:
            d, r, c = heapq.heappop(heap)
            if d > dist[r][c]:
                continue
            for dr, dc in DIRS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#":
                    nd = d + cost(grid[nr][nc])
                    if nd < dist[nr][nc]:
                        dist[nr][nc] = nd
                        heapq.heappush(heap, (nd, nr, nc))
        for j, q in enumerate(points):
            mat[i][j] = dist[q[0]][q[1]]
    best = _held_karp(mat, return_to_start=True)
    return -1 if best == INF else int(best)


def solve_text(text: str) -> int:
    """Practice-page entry point: 'R C' plus R rows in, answer out."""
    return min_round_trip(parse_input(text))


if __name__ == "__main__":
    import sys

    print(solve_text(sys.stdin.read()))
