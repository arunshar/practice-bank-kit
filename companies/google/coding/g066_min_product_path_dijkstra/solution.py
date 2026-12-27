"""g066: minimum product path in a directed graph (Dijkstra variant).

Every function takes n vertices numbered 0..n-1, a list of edges (u, v, w),
a source s and a target t. Costs combine by multiplication instead of addition.
"""

from __future__ import annotations

import heapq
import math
from collections import deque
from typing import Iterable, List, Optional, Sequence, Tuple

Edge = Tuple[int, int, float]


def _adjacency(n: int, edges: Iterable[Sequence], undirected: bool = False) -> List[List[Tuple[int, float]]]:
    """Build an adjacency list. Undirected graphs get both directions."""
    adj: List[List[Tuple[int, float]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
        if undirected:
            adj[v].append((u, w))
    return adj


def min_product_path_with_route(
    n: int, edges: Iterable[Sequence], s: int, t: int, undirected: bool = False
) -> Tuple[int, List[int]]:
    """Return (smallest product, one optimal vertex path), or (-1, []) if t is unreachable.

    Requires every weight to be an integer of at least 1. Products are exact
    Python integers, so values like 10**199 are fine.
    """
    adj = _adjacency(n, edges, undirected)
    best: List[Optional[int]] = [None] * n
    parent: List[int] = [-1] * n
    best[s] = 1  # the empty path has product 1
    heap: List[Tuple[int, int]] = [(1, s)]
    done = [False] * n
    while heap:
        cost, u = heapq.heappop(heap)
        if done[u]:
            continue  # stale heap entry
        done[u] = True
        if u == t:
            break  # first pop of t is final because products never shrink
        for v, w in adj[u]:
            cand = cost * w
            if best[v] is None or cand < best[v]:
                best[v] = cand
                parent[v] = u
                heapq.heappush(heap, (cand, v))
    if best[t] is None:
        return -1, []
    path = [t]
    while path[-1] != s:
        path.append(parent[path[-1]])
    path.reverse()
    return best[t], path


def min_product_path(n: int, edges: Iterable[Sequence], s: int, t: int) -> int:
    """Base problem: smallest product of weights over directed s -> t paths, or -1."""
    return min_product_path_with_route(n, edges, s, t)[0]


def min_product_path_undirected(n: int, edges: Iterable[Sequence], s: int, t: int) -> int:
    """Variant 1: every edge may be used in both directions."""
    return min_product_path_with_route(n, edges, s, t, undirected=True)[0]


def min_product_path_log(n: int, edges: Iterable[Sequence], s: int, t: int) -> float:
    """Variant 3: real weights >= 1. Runs additive Dijkstra on log(w).

    Returns the approximate product exp(min sum of logs), math.inf if the product
    overflows a float, or -1.0 if t is unreachable.
    """
    adj = _adjacency(n, edges)
    dist = [math.inf] * n
    dist[s] = 0.0
    heap: List[Tuple[float, int]] = [(0.0, s)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            if w < 1:
                raise ValueError("log transform needs weights >= 1")
            nd = d + math.log(w)
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
    if dist[t] == math.inf:
        return -1.0
    try:
        return math.exp(dist[t])
    except OverflowError:
        return math.inf


def _reachable(adj: List[List[Tuple[int, float]]], start: int) -> List[bool]:
    """Breadth-first search from start."""
    seen = [False] * len(adj)
    seen[start] = True
    q = deque([start])
    while q:
        u = q.popleft()
        for v, _ in adj[u]:
            if not seen[v]:
                seen[v] = True
                q.append(v)
    return seen


def min_product_path_with_zeros(n: int, edges: Iterable[Sequence], s: int, t: int) -> int:
    """Variant 4: integer weights >= 0.

    If some zero edge (u, v) has u reachable from s and t reachable from v, the
    answer is 0. Otherwise zero edges are useless and the base algorithm runs on
    the positive edges only.
    """
    edges = list(edges)
    adj = _adjacency(n, edges)
    radj: List[List[Tuple[int, float]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        radj[v].append((u, w))
    from_s = _reachable(adj, s)
    to_t = _reachable(radj, t)
    # When s == t, a closed walk through a zero edge still beats the empty path's 1.
    for u, v, w in edges:
        if w == 0 and from_s[u] and to_t[v]:
            return 0
    return min_product_path(n, [e for e in edges if e[2] > 0], s, t)


MOD = 10**9 + 7


def min_product_path_mod(n: int, edges: Iterable[Sequence], s: int, t: int, mod: int = MOD) -> int:
    """Variant 5: choose the true minimum, then reduce it modulo mod. Returns -1 if unreachable.

    In a fixed-width language you would compare by log sums (with an exact
    tie-break) and carry the residue alongside. Python compares exactly.
    """
    best = min_product_path(n, edges, s, t)
    return -1 if best == -1 else best % mod


def solve(text: str) -> str:
    """Parse the practice input format and return the answer as a string."""
    data = text.split()
    if not data:
        return ""
    n, m, s, t = (int(x) for x in data[:4])
    nums = list(map(int, data[4 : 4 + 3 * m]))
    edges = [(nums[3 * i], nums[3 * i + 1], nums[3 * i + 2]) for i in range(m)]
    return str(min_product_path(n, edges, s, t))


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
