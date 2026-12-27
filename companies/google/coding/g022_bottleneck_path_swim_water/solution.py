"""g022: bottleneck paths (Swim in Rising Water family).

Every function here uses one idea. A path is scored by its worst element
(the largest height, the largest edge value, or the smallest distance to a
cat). That score never improves as the path grows, so Dijkstra with a heap
keyed on the running worst value settles each node at its optimal score.

APIs:
    min_max_path(grid, start, end) -> int
    min_max_path_with_route(grid, start, end) -> (int, list of cells)
    min_max_path_binary_search(grid, start, end) -> int
    min_safety_path(n, edges, source, target, threshold, strict=True) -> int
    mouse_can_reach(grid) -> bool
    mouse_max_min_cat_distance(grid) -> int
    network_delay_time(times, n, k) -> int
"""

from __future__ import annotations

import heapq
from collections import deque
from typing import Dict, List, Optional, Sequence, Tuple

Cell = Tuple[int, int]
DIRS: Tuple[Cell, ...] = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _check_cell(grid: Sequence[Sequence[int]], cell: Cell) -> None:
    r, c = cell
    if not (0 <= r < len(grid) and 0 <= c < len(grid[0])):
        raise ValueError(f"cell {cell} is outside the grid")


# ---------------------------------------------------------------------------
# Base problem: grid path that minimizes the largest cell value.
# ---------------------------------------------------------------------------
def min_max_path_with_route(
    grid: Sequence[Sequence[int]], start: Cell, end: Cell
) -> Tuple[int, List[Cell]]:
    """Return (best cost, one optimal path) for the min-max grid path.

    The cost of a path is the largest value on it, start and end included.
    Returns (-1, []) for an empty grid.
    """
    if not grid or not grid[0]:
        return -1, []
    _check_cell(grid, start)
    _check_cell(grid, end)
    rows, cols = len(grid), len(grid[0])
    INF = float("inf")
    best = [[INF] * cols for _ in range(rows)]
    parent: Dict[Cell, Optional[Cell]] = {start: None}
    sr, sc = start
    best[sr][sc] = grid[sr][sc]
    heap: List[Tuple[int, int, int]] = [(grid[sr][sc], sr, sc)]
    while heap:
        cost, r, c = heapq.heappop(heap)
        if cost > best[r][c]:
            continue  # stale heap entry
        if (r, c) == end:
            break  # the first pop of the target is optimal
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols:
                new_cost = max(cost, grid[nr][nc])
                if new_cost < best[nr][nc]:
                    best[nr][nc] = new_cost
                    parent[(nr, nc)] = (r, c)
                    heapq.heappush(heap, (new_cost, nr, nc))
    er, ec = end
    route: List[Cell] = []
    node: Optional[Cell] = end
    while node is not None:
        route.append(node)
        node = parent[node]
    route.reverse()
    return int(best[er][ec]), route


def min_max_path(grid: Sequence[Sequence[int]], start: Cell, end: Cell) -> int:
    """Smallest possible largest-cell value over 4-directional start-end paths."""
    return min_max_path_with_route(grid, start, end)[0]


def min_max_path_binary_search(
    grid: Sequence[Sequence[int]], start: Cell, end: Cell
) -> int:
    """Alternative: binary search over sorted distinct values plus BFS.

    Time O(RC log(RC)). Useful to show the interviewer a second approach.
    """
    if not grid or not grid[0]:
        return -1
    _check_cell(grid, start)
    _check_cell(grid, end)
    rows, cols = len(grid), len(grid[0])
    values = sorted({v for row in grid for v in row})

    def reachable(limit: int) -> bool:
        sr, sc = start
        if grid[sr][sc] > limit:
            return False
        seen = [[False] * cols for _ in range(rows)]
        seen[sr][sc] = True
        queue = deque([start])
        while queue:
            r, c = queue.popleft()
            if (r, c) == end:
                return True
            for dr, dc in DIRS:
                nr, nc = r + dr, c + dc
                if (
                    0 <= nr < rows
                    and 0 <= nc < cols
                    and not seen[nr][nc]
                    and grid[nr][nc] <= limit
                ):
                    seen[nr][nc] = True
                    queue.append((nr, nc))
        return False

    lo, hi = 0, len(values) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if reachable(values[mid]):
            hi = mid
        else:
            lo = mid + 1
    return values[lo]


# ---------------------------------------------------------------------------
# Variant 1: weighted graph with safety values and a threshold.
# ---------------------------------------------------------------------------
def min_safety_path(
    n: int,
    edges: Sequence[Tuple[int, int, int]],
    source: int,
    target: int,
    threshold: int,
    strict: bool = True,
) -> int:
    """Minimize the largest edge safety value on a source-target path.

    Only edges with value < threshold (or <= threshold when strict=False) are
    usable. Edges are undirected (u, v, value) with nodes 0..n-1. Returns -1
    when no admissible path exists, and 0 when source == target.
    """
    if not (0 <= source < n and 0 <= target < n):
        raise ValueError("source or target out of range")
    if source == target:
        return 0
    adj: List[List[Tuple[int, int]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        ok = w < threshold if strict else w <= threshold
        if ok:  # admissibility filter applied once, while building the graph
            adj[u].append((v, w))
            adj[v].append((u, w))
    INF = float("inf")
    best = [INF] * n
    best[source] = float("-inf")  # an empty path has no edge yet
    heap: List[Tuple[float, int]] = [(float("-inf"), source)]
    while heap:
        cost, u = heapq.heappop(heap)
        if cost > best[u]:
            continue
        if u == target:
            return int(cost)
        for v, w in adj[u]:
            new_cost = max(cost, w)
            if new_cost < best[v]:
                best[v] = new_cost
                heapq.heappush(heap, (new_cost, v))
    return -1


# ---------------------------------------------------------------------------
# Variant 2: mouse and cat on a character grid.
#   'S' mouse start, 'T' cheese, 'C' cat, '#' water, '.' land.
# ---------------------------------------------------------------------------
def _find(grid: Sequence[str], ch: str) -> Optional[Cell]:
    for r, row in enumerate(grid):
        c = row.find(ch)
        if c != -1:
            return (r, c)
    return None


def mouse_can_reach(grid: Sequence[str]) -> bool:
    """Warm-up: is there a 4-directional land path from S to T?"""
    start, goal = _find(grid, "S"), _find(grid, "T")
    if start is None or goal is None:
        return False
    rows, cols = len(grid), len(grid[0])
    seen = {start}
    queue = deque([start])
    while queue:
        r, c = queue.popleft()
        if (r, c) == goal:
            return True
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if (
                0 <= nr < rows
                and 0 <= nc < cols
                and grid[nr][nc] != "#"
                and (nr, nc) not in seen
            ):
                seen.add((nr, nc))
                queue.append((nr, nc))
    return False


def mouse_max_min_cat_distance(grid: Sequence[str]) -> int:
    """Max over S-T land paths of the min Manhattan distance to the cat.

    Every cell on the path counts, S and T included. The cat cell is land
    with score 0. Returns -1 if T is unreachable. A grid with no cat raises
    ValueError, because the objective is undefined without one.
    """
    start, goal, cat = _find(grid, "S"), _find(grid, "T"), _find(grid, "C")
    if start is None or goal is None:
        return -1
    if cat is None:
        raise ValueError("grid has no cat")
    rows, cols = len(grid), len(grid[0])

    def score(r: int, c: int) -> int:
        return abs(r - cat[0]) + abs(c - cat[1])

    # Max-heap on the running minimum, stored negated for heapq.
    best = [[-1] * cols for _ in range(rows)]
    sr, sc = start
    best[sr][sc] = score(sr, sc)
    heap: List[Tuple[int, int, int]] = [(-best[sr][sc], sr, sc)]
    while heap:
        neg, r, c = heapq.heappop(heap)
        cur = -neg
        if cur < best[r][c]:
            continue
        if (r, c) == goal:
            return cur
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#":
                new_val = min(cur, score(nr, nc))
                if new_val > best[nr][nc]:
                    best[nr][nc] = new_val
                    heapq.heappush(heap, (-new_val, nr, nc))
    return -1


# ---------------------------------------------------------------------------
# Follow-up: Network Delay Time (classic additive Dijkstra).
# ---------------------------------------------------------------------------
def network_delay_time(times: Sequence[Tuple[int, int, int]], n: int, k: int) -> int:
    """Nodes are 1..n. Directed edges (u, v, w) with w >= 0. Source is k.

    Returns the time for a signal from k to reach every node, which is the
    largest shortest-path distance, or -1 if some node is unreachable.
    """
    adj: List[List[Tuple[int, int]]] = [[] for _ in range(n + 1)]
    for u, v, w in times:
        adj[u].append((v, w))
    INF = float("inf")
    dist = [INF] * (n + 1)
    dist[k] = 0
    heap: List[Tuple[int, int]] = [(0, k)]
    while heap:
        d, u = heapq.heappop(heap)
        if d != dist[u]:
            continue  # stale entry
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
    answer = max(dist[1:])
    return -1 if answer == INF else int(answer)
