"""g064: Shortest graph route that avoids broken nodes.

The four server functions count HOPS (links), and a server is 0 hops from itself.
The minimum-node functions below them count NODES, so a route from a node to itself
has length 1. Both groups return -1 for an unreachable target unless a docstring
says otherwise.
"""

from __future__ import annotations

import heapq
from collections import deque
from typing import AbstractSet, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

Edge = Tuple[int, int]
Network = Mapping[int, Sequence[int]]  # server id -> ids of the directly linked servers


# ---------------------------------------------------------------------------
# Main problem: one search that grows through all four parts
# ---------------------------------------------------------------------------
def _search(
    connections: Network,
    sources: Iterable[int],
    down: AbstractSet[int] = frozenset(),
    goal: Optional[int] = None,
    limit: Optional[int] = None,
) -> Dict[int, int]:
    """Map each server reached to its hops from the nearest source.

    A source that is missing or down is dropped, so it never gets a distance.
    The search ends early once `goal` has a distance, or once every server within
    `limit` hops has one.
    """
    dist = {s: 0 for s in sources if s in connections and s not in down}
    if goal in dist:
        return dist
    queue = deque(dist)
    while queue:
        server = queue.popleft()
        if dist[server] == limit:
            break  # everything still in the queue is at least this far away
        for nxt in connections[server]:
            if nxt in dist or nxt in down or nxt not in connections:
                continue
            dist[nxt] = dist[server] + 1
            if nxt == goal:
                return dist
            queue.append(nxt)
    return dist


def shortest_distance(connections: Network, start: int, end: int) -> int:
    """Part 1: return the fewest hops from start to end, or -1 if there is no route."""
    if end not in connections:
        return -1  # skip a search that cannot succeed
    return _search(connections, [start], goal=end).get(end, -1)


def can_reach(connections: Network, start: int, end: int, broken: Iterable[int]) -> bool:
    """Part 2: return True if a message can get from start to end past the broken servers."""
    down = set(broken)
    if end not in connections or end in down:
        return False  # skip a search that cannot succeed
    return end in _search(connections, [start], down, goal=end)


def healthy_distances(connections: Network, start: int, broken: Iterable[int]) -> Dict[int, int]:
    """Part 3: return the hops from start to every healthy server that start can reach.

    The result is empty when start is missing or broken.
    """
    return _search(connections, [start], set(broken))


def distances_after_failures(
    connections: Network, start: int, failed: Iterable[int], radius: int
) -> Dict[int, int]:
    """Part 4: return the Part 3 result after each failed server takes down its radius.

    Raises ValueError when radius is negative.
    """
    if radius < 0:
        raise ValueError("radius must be zero or more")
    # No server is skipped here: the radius is measured on the original network.
    down = _search(connections, failed, limit=radius).keys()
    return _search(connections, [start], down)


# ---------------------------------------------------------------------------
# Reported variant: minimum-node route on nodes 0..n-1
# ---------------------------------------------------------------------------
def _broken_flags(n: int, broken: Iterable[int], start: int, dest: int) -> List[bool]:
    """Mark the broken nodes, and reject any label outside 0..n-1."""
    bad = [False] * n
    for x in (start, dest):
        if not 0 <= x < n:
            raise ValueError(f"node {x} is outside 0..{n - 1}")
    for b in broken:
        if not 0 <= b < n:  # a negative index would mark a node at the end of the list
            raise ValueError(f"broken node {b} is outside 0..{n - 1}")
        bad[b] = True
    return bad


def build_adjacency(n: int, edges: Iterable[Edge]) -> List[List[int]]:
    """Build an undirected adjacency list. Parallel edges and self-loops are harmless."""
    adj: List[List[int]] = [[] for _ in range(n)]
    for u, v in edges:
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"edge ({u}, {v}) has a node outside 0..{n - 1}")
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
    """Variant: return the fewest nodes on a route with no broken node, or -1."""
    # BFS that never enters a broken node. O(n + m + b) time for b listed broken ids,
    # and O(n) extra space.
    n = len(adj)
    bad = _broken_flags(n, broken, start, dest)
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
    bad = _broken_flags(n, broken, start, dest)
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
    """Follow-up reading A: return the fewest nodes when broken nodes may be used freely."""
    return shortest_route_avoiding(adj, (), start, dest)


def fewest_broken_then_shortest(
    adj: Sequence[Sequence[int]],
    broken: Iterable[int],
    start: int,
    dest: int,
) -> Tuple[int, int]:
    """Follow-up reading B: return (broken_count, node_count) for the best route.

    The best route uses the fewest broken nodes, and then the fewest nodes.
    Endpoints count toward broken_count when they are broken.
    The result is (-1, -1) if dest is unreachable.
    """
    # Dijkstra on the pair cost (broken, length). O(n + b + m log m) time.
    n = len(adj)
    bad = _broken_flags(n, broken, start, dest)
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
    """Follow-up reading C: return the fewest nodes with at most k broken ones, or -1.

    With k = 0 this equals shortest_route_avoiding.
    """
    # BFS over states (node, broken_used). A node re-enters the queue only with a
    # smaller broken count, so it enters at most k + 1 times. That gives
    # O((k + 1) * (n + m) + b) time and O((k + 1) * n) space.
    n = len(adj)
    bad = _broken_flags(n, broken, start, dest)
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
    """Return the minimum-node answer for one input in the practice-page format.

    Format: "n m", m lines "u v", b, a line of b ids (may be empty), "start dest".
    """
    # Tokens are read in order, so an empty broken line adds no token.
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
