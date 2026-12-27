"""g065: Shortest path nodes and escaping a pursuer (Alice and Bob).

All functions take an undirected, unweighted graph as ``n`` (node count,
labels 0..n-1) and ``edges`` (pairs of nodes). Every walker moves one edge
per unit of time, and Bob may also wait in place.
"""
from __future__ import annotations

from collections import deque
from typing import Iterable, List, Optional, Sequence, Set, Tuple

INF = float("inf")
Edge = Tuple[int, int]


def build_adjacency(n: int, edges: Iterable[Edge]) -> List[List[int]]:
    """Return adjacency lists for an undirected graph."""
    adj: List[List[int]] = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        if u != v:
            adj[v].append(u)
    return adj


def bfs_distances(adj: Sequence[Sequence[int]], source: int) -> List[float]:
    """Return BFS hop counts from source. Unreachable nodes get INF."""
    dist: List[float] = [INF] * len(adj)
    dist[source] = 0
    queue = deque([source])
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if dist[v] == INF:
                dist[v] = dist[u] + 1
                queue.append(v)
    return dist


# ---------------------------------------------------------------------------
# Base problem: shortest path length.
# ---------------------------------------------------------------------------
def shortest_path_length(n: int, edges: Iterable[Edge], start: int, target: int) -> int:
    """Return the hop count of a shortest start->target path, or -1."""
    dist = bfs_distances(build_adjacency(n, edges), start)
    return -1 if dist[target] == INF else int(dist[target])


# ---------------------------------------------------------------------------
# Follow-up 1: nodes on at least one shortest path.
# ---------------------------------------------------------------------------
def nodes_on_shortest_paths(n: int, edges: Iterable[Edge], start: int, target: int) -> Set[int]:
    """Return every node v with distA[v] + distT[v] == distA[target].

    Two BFS runs, one from each end, give O(V + E) time.
    """
    adj = build_adjacency(n, edges)
    dist_a = bfs_distances(adj, start)
    if dist_a[target] == INF:
        return set()
    dist_t = bfs_distances(adj, target)
    best = dist_a[target]
    return {v for v in range(n) if dist_a[v] + dist_t[v] == best}


def count_shortest_paths(n: int, edges: Iterable[Edge], start: int, target: int) -> int:
    """Count distinct shortest start->target paths (probe follow-up)."""
    adj = build_adjacency(n, edges)
    dist: List[float] = [INF] * n
    ways = [0] * n
    dist[start], ways[start] = 0, 1
    queue = deque([start])
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if dist[v] == INF:
                dist[v] = dist[u] + 1
                queue.append(v)
            if dist[v] == dist[u] + 1:
                ways[v] += ways[u]
    return ways[target]


# ---------------------------------------------------------------------------
# Follow-up 2 and its variants: escaping Bob.
# ---------------------------------------------------------------------------
def _is_safe(v: int, dist_a: float, dist_b: float, target: int,
             ties_safe: bool, target_safe: bool) -> bool:
    """Alice reaches v at time dist_a. Bob can be at v from time dist_b on.

    Bob strictly earlier always catches her (he waits). A tie catches her
    unless ties_safe, or unless v is the target and target_safe.
    """
    if dist_b < dist_a:
        return False
    if dist_b == dist_a:
        return ties_safe or (target_safe and v == target)
    return True


def escape_route(n: int, edges: Iterable[Edge], start: int, target: int, bob: int,
                 *, ties_safe: bool = False, target_safe: bool = False) -> Optional[List[int]]:
    """Return one shortest path on which Bob cannot catch Alice, or None.

    Alice walks only along shortest-path DAG edges (distA rises by one), and
    she may enter a node only when it is safe. BFS over that restricted DAG
    finds a safe route in O(V + E). Meeting Bob mid-edge needs no extra check:
    it forces Bob to reach Alice's next node strictly before her.
    """
    adj = build_adjacency(n, edges)
    dist_a = bfs_distances(adj, start)
    if dist_a[target] == INF:
        return None
    dist_b = bfs_distances(adj, bob)
    if not _is_safe(start, 0, dist_b[start], target, ties_safe, target_safe):
        return None
    parent = {start: -1}
    queue = deque([start])
    while queue:
        u = queue.popleft()
        if u == target:
            break
        for v in adj[u]:
            if v in parent or dist_a[v] != dist_a[u] + 1:
                continue
            if _is_safe(v, dist_a[v], dist_b[v], target, ties_safe, target_safe):
                parent[v] = u
                queue.append(v)
    if target not in parent:
        return None
    path = [target]
    while parent[path[-1]] != -1:
        path.append(parent[path[-1]])
    return path[::-1]


def can_escape(n: int, edges: Iterable[Edge], start: int, target: int, bob: int,
               *, ties_safe: bool = False, target_safe: bool = False) -> bool:
    """Decide whether some shortest path lets Alice reach the target uncaught."""
    return escape_route(n, edges, start, target, bob,
                        ties_safe=ties_safe, target_safe=target_safe) is not None


def can_escape_fast(n: int, edges: Iterable[Edge], start: int, target: int, bob: int) -> bool:
    """Base rules (ties catch Alice everywhere): one comparison is enough.

    If Bob can tie or beat Alice at any node v on a shortest path, he can
    walk on from v to the target and arrive no later than Alice. So Alice
    escapes exactly when distB[target] > distA[target].
    """
    adj = build_adjacency(n, edges)
    dist_a = bfs_distances(adj, start)
    if dist_a[target] == INF:
        return False
    dist_b = bfs_distances(adj, bob)
    return dist_b[target] > dist_a[target]


def can_escape_any_route(n: int, edges: Iterable[Edge], start: int, target: int, bob: int,
                         *, ties_safe: bool = False, target_safe: bool = False) -> bool:
    """Variant 1: Alice may take any walk (and may wait).

    Safety at a node only gets worse as time passes, so arriving as early as
    possible is always best. A BFS that enters v at time t only when v is
    safe at time t finds the earliest safe arrival at every node.
    """
    adj = build_adjacency(n, edges)
    dist_b = bfs_distances(adj, bob)
    if not _is_safe(start, 0, dist_b[start], target, ties_safe, target_safe):
        return False
    arrive: List[float] = [INF] * n
    arrive[start] = 0
    queue = deque([start])
    while queue:
        u = queue.popleft()
        if u == target:
            return True
        for v in adj[u]:
            t = arrive[u] + 1
            if arrive[v] == INF and _is_safe(v, t, dist_b[v], target, ties_safe, target_safe):
                arrive[v] = t
                queue.append(v)
    return False
