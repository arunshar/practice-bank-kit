"""g053: Minimum new connections for a hop-limited network.

Machines are labeled 1..n. Existing links are undirected. A message may use
at most ttl hops. We return the fewest new links that let every pair of
machines reach each other within ttl hops.

Public API:
    UnionFind                          disjoint-set union with path compression and union by rank
    normalize_edges(n, connections)    distinct undirected edges, self-loops dropped
    min_links_unlimited(n, connections)    variant with no hop limit: components - 1
    min_links_ttl_one(n, connections)      variant with ttl = 1: missing edges of the complete graph
    min_new_links(n, connections, ttl)     dispatcher for the base problem
    hub_upper_bound(n, connections)        a valid (not always optimal) plan for any ttl >= 2
    min_new_links_exact(n, connections, ttl)  exact exponential search for small n and any ttl
"""

from __future__ import annotations

from collections import deque
from itertools import combinations
from typing import Iterable, List, Optional, Sequence, Set, Tuple

Edge = Tuple[int, int]


class UnionFind:
    """Disjoint-set union over labels 1..n."""

    def __init__(self, n: int) -> None:
        # Index 0 is unused so that labels map directly to indices.
        self.parent: List[int] = list(range(n + 1))
        self.rank: List[int] = [0] * (n + 1)
        self.components: int = n

    def find(self, x: int) -> int:
        # Iterative find with full path compression (no recursion limit issues).
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a: int, b: int) -> bool:
        """Merge the sets of a and b. Return True if they were separate."""
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        self.components -= 1
        return True


def _validate(n: int, connections: Iterable[Sequence[int]]) -> None:
    if n < 0:
        raise ValueError("n must be non-negative")
    for edge in connections:
        if len(edge) != 2:
            raise ValueError(f"connection {edge!r} must have two endpoints")
        u, v = edge
        if not (1 <= u <= n and 1 <= v <= n):
            raise ValueError(f"connection {edge!r} uses a label outside 1..{n}")


def normalize_edges(n: int, connections: Iterable[Sequence[int]]) -> Set[Edge]:
    """Return distinct undirected edges as (small, large) pairs.

    Self-loops are dropped, and (u, v) and (v, u) count once.
    """
    conns = list(connections)
    _validate(n, conns)
    return {(min(u, v), max(u, v)) for u, v in conns if u != v}


def min_links_unlimited(n: int, connections: Iterable[Sequence[int]]) -> int:
    """Variant with no hop limit: number of connected components minus 1."""
    edges = normalize_edges(n, connections)
    if n <= 1:
        return 0
    uf = UnionFind(n)
    for u, v in edges:
        uf.union(u, v)
    return uf.components - 1


def min_links_ttl_one(n: int, connections: Iterable[Sequence[int]]) -> int:
    """Variant with ttl = 1: every pair needs a direct link."""
    edges = normalize_edges(n, connections)
    return n * (n - 1) // 2 - len(edges)


def min_new_links(
    n: int, connections: Iterable[Sequence[int]], ttl: Optional[int] = None
) -> int:
    """Base problem dispatcher.

    ttl=None means no hop limit. ttl=1 uses the closed form. ttl >= n-1 also
    reduces to components - 1, because any connected graph on n nodes has
    diameter at most n-1. The range 2 <= ttl <= n-2 is the minimum diameter
    augmentation problem, which is NP-hard in general, so it falls back to the
    exact exponential search and is only practical for small n.
    """
    conns = list(connections)
    _validate(n, conns)
    if n <= 1:
        return 0
    if ttl is None or ttl >= n - 1:
        return min_links_unlimited(n, conns)
    if ttl < 1:
        raise ValueError("ttl must be at least 1 when there are two or more machines")
    if ttl == 1:
        return min_links_ttl_one(n, conns)
    return min_new_links_exact(n, conns, ttl)


def _diameter_ok(n: int, adj: List[Set[int]], ttl: int) -> bool:
    """Return True if every pair is within ttl hops (BFS from every node)."""
    for s in range(1, n + 1):
        dist = [-1] * (n + 1)
        dist[s] = 0
        q = deque([s])
        seen = 1
        while q:
            u = q.popleft()
            if dist[u] == ttl:
                continue
            for w in adj[u]:
                if dist[w] < 0:
                    dist[w] = dist[u] + 1
                    seen += 1
                    q.append(w)
        if seen < n:
            return False
    return True


def hub_upper_bound(n: int, connections: Iterable[Sequence[int]]) -> List[Edge]:
    """A valid plan for any ttl >= 2: link the highest-degree machine to all
    machines it does not already touch. The result has diameter at most 2.
    It is an upper bound and is not always optimal.
    """
    edges = normalize_edges(n, connections)
    if n <= 1:
        return []
    deg = [0] * (n + 1)
    nbrs: List[Set[int]] = [set() for _ in range(n + 1)]
    for u, v in edges:
        deg[u] += 1
        deg[v] += 1
        nbrs[u].add(v)
        nbrs[v].add(u)
    hub = max(range(1, n + 1), key=lambda x: (deg[x], -x))
    return [
        (min(hub, x), max(hub, x))
        for x in range(1, n + 1)
        if x != hub and x not in nbrs[hub]
    ]


def min_new_links_exact(
    n: int, connections: Iterable[Sequence[int]], ttl: int
) -> int:
    """Exact answer for any ttl >= 1 by trying k = 0, 1, 2, ... added edges.

    Exponential time. The hub plan caps k, so the search always ends.
    Intended for n up to about 7 or 8.
    """
    edges = normalize_edges(n, connections)
    if n <= 1:
        return 0
    if ttl < 1:
        raise ValueError("ttl must be at least 1 when there are two or more machines")
    adj: List[Set[int]] = [set() for _ in range(n + 1)]
    for u, v in edges:
        adj[u].add(v)
        adj[v].add(u)
    missing = [
        (u, v) for u, v in combinations(range(1, n + 1), 2) if (u, v) not in edges
    ]
    cap = len(missing) if ttl == 1 else len(hub_upper_bound(n, list(edges)))
    for k in range(cap + 1):
        for extra in combinations(missing, k):
            for u, v in extra:
                adj[u].add(v)
                adj[v].add(u)
            ok = _diameter_ok(n, adj, ttl)
            for u, v in extra:
                adj[u].discard(v)
                adj[v].discard(u)
            if ok:
                return k
    return cap  # Unreachable: the cap plan is always valid.
