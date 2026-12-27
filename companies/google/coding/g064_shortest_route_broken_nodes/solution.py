"""g064: Shortest graph route that avoids broken nodes.

Every function counts path length in NODES, both ends included.
A path from a node to itself has length 1. Unreachable returns -1.
"""

from __future__ import annotations

import heapq
from collections import deque
from typing import Iterable, List, Optional, Sequence, Tuple

Edge = Tuple[int, int]


def build_adjacency(n: int, edges: Iterable[Edge]) -> List[List[int]]:
    """Build an undirected adjacency list. Parallel edges and self-loops are harmless."""
    adj: List[List[int]] = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        if u != v:
            adj[v].append(u)
    return adj


def shortest_route_avoiding(
    adj: Sequence[Sequence[int]],
    broken: Iterable[int],
    start: int,
    dest: int,
) -> int:
    """Base problem: BFS that never enters a broken node. O(n + m) time, O(n) space."""
    n = len(adj)
    bad = [False] * n
    for b in broken:
        bad[b] = True
    if bad[start] or bad[dest]:
        return -1
    if start == dest:
        return 1
    dist = [0] * n  # 0 means unvisited, otherwise node count from start
    dist[start] = 1
    queue = deque([start])
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if dist[v] or bad[v]:
                continue
            dist[v] = dist[u] + 1
            if v == dest:  # early exit: first time we see dest is the shortest
                return dist[v]
            queue.append(v)
    return -1


def shortest_route_path(
    adj: Sequence[Sequence[int]],
    broken: Iterable[int],
    start: int,
    dest: int,
) -> Optional[List[int]]:
    """Variant: return one shortest valid path as a node list, or None."""
    n = len(adj)
    bad = [False] * n
    for b in broken:
        bad[b] = True
    if bad[start] or bad[dest]:
        return None
    parent = [-2] * n  # -2 unvisited, -1 root
    parent[start] = -1
    queue = deque([start])
    while queue:
        u = queue.popleft()
        if u == dest:
            break
        for v in adj[u]:
            if parent[v] == -2 and not bad[v]:
                parent[v] = u
                queue.append(v)
    if parent[dest] == -2:
        return None
    path: List[int] = []
    cur = dest
    while cur != -1:
        path.append(cur)
        cur = parent[cur]
    path.reverse()
    return path


def shortest_route_ignoring_broken(
    adj: Sequence[Sequence[int]], start: int, dest: int
) -> int:
    """Follow-up reading A: broken nodes are allowed with no limit, so plain BFS."""
    return shortest_route_avoiding(adj, (), start, dest)


def fewest_broken_then_shortest(
    adj: Sequence[Sequence[int]],
    broken: Iterable[int],
    start: int,
    dest: int,
) -> Tuple[int, int]:
    """Follow-up reading B: minimize broken nodes used, then path length.

    Returns (broken_count, node_count), or (-1, -1) if dest is unreachable.
    Endpoints count toward broken_count when they are broken.
    Dijkstra on the lexicographic cost (broken, length). O((n + m) log n).
    """
    n = len(adj)
    bad = [False] * n
    for b in broken:
        bad[b] = True
    inf = (float("inf"), float("inf"))
    best: List[Tuple[float, float]] = [inf] * n
    best[start] = (int(bad[start]), 1)
    heap: List[Tuple[int, int, int]] = [(int(bad[start]), 1, start)]
    while heap:
        k, d, u = heapq.heappop(heap)
        if (k, d) != best[u]:
            continue  # stale heap entry
        if u == dest:
            return k, d
        for v in adj[u]:
            cand = (k + int(bad[v]), d + 1)
            if cand < best[v]:
                best[v] = cand
                heapq.heappush(heap, (cand[0], cand[1], v))
    return -1, -1


def shortest_route_with_budget(
    adj: Sequence[Sequence[int]],
    broken: Iterable[int],
    start: int,
    dest: int,
    k: int,
) -> int:
    """Follow-up reading C: shortest path that uses at most k broken nodes.

    BFS over states (node, broken_used). O(k * (n + m)) time, O(k * n) space.
    With k = 0 this equals the base problem.
    """
    n = len(adj)
    bad = [False] * n
    for b in broken:
        bad[b] = True
    used0 = int(bad[start])
    if used0 > k:
        return -1
    if start == dest:
        return 1
    # seen[v] = smallest broken count with which v was reached so far.
    # BFS order means the first visit has the fewest nodes, so a later visit
    # only helps if it used strictly fewer broken nodes.
    seen = [k + 1] * n
    seen[start] = used0
    queue = deque([(start, used0, 1)])
    while queue:
        u, used, d = queue.popleft()
        for v in adj[u]:
            nu = used + int(bad[v])
            if nu > k or nu >= seen[v]:
                continue
            if v == dest:
                return d + 1
            seen[v] = nu
            queue.append((v, nu, d + 1))
    return -1


def solve_from_text(text: str) -> int:
    """Parse the practice-page format and run the base solver.

    Format: "n m", m lines "u v", b, a line of b ids (may be empty), "start dest".
    Tokens are read in order, so an empty broken line is handled naturally.
    """
    tokens = text.split()
    pos = 0

    def nxt() -> int:
        nonlocal pos
        val = int(tokens[pos])
        pos += 1
        return val

    n, m = nxt(), nxt()
    edges = [(nxt(), nxt()) for _ in range(m)]
    b = nxt()
    broken = [nxt() for _ in range(b)]
    start, dest = nxt(), nxt()
    return shortest_route_avoiding(build_adjacency(n, edges), broken, start, dest)
