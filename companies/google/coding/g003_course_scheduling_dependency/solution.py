"""g003: Course scheduling and dependency variants (topological ordering family).

Every function here uses Python 3 standard library only.

Conventions (see question.md, Assumptions):
- Courses and graph nodes are labeled 0 .. n-1.
- A prerequisite pair (course, prereq) means prereq must come before course.
- A dependency edge (u, v) in the damaged-node variant means u feeds v,
  so v depends on u and a failure at u spreads to v.
"""

from __future__ import annotations

from collections import deque
from heapq import heapify, heappop, heappush
from typing import Dict, Hashable, Iterable, List, Optional, Sequence, Set, Tuple

Pair = Tuple[int, int]


# ---------------------------------------------------------------------------
# Shared engine: Kahn's algorithm
# ---------------------------------------------------------------------------

def _build(n: int, edges: Iterable[Pair]) -> Tuple[List[List[int]], List[int]]:
    """Build adjacency lists and in-degrees for directed edges u -> v."""
    adj: List[List[int]] = [[] for _ in range(n)]
    indeg = [0] * n
    for u, v in edges:
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"edge ({u}, {v}) has a node outside 0..{n - 1}")
        adj[u].append(v)
        indeg[v] += 1
    return adj, indeg


def _check_nodes(n: int, nodes: Iterable[int]) -> None:
    """Raise ValueError for any label outside 0..n-1 (negative indexes would wrap)."""
    for x in nodes:
        if not (0 <= x < n):
            raise ValueError(f"node {x} is outside 0..{n - 1}")


def _prereq_edges(prerequisites: Iterable[Pair]) -> List[Pair]:
    """Turn (course, prereq) pairs into edges prereq -> course."""
    return [(p, c) for c, p in prerequisites]


# ---------------------------------------------------------------------------
# Base problem: one valid course order, or [] when a cycle exists
# ---------------------------------------------------------------------------

def find_order(n: int, prerequisites: Sequence[Pair]) -> List[int]:
    """Return one valid order of courses 0..n-1, or [] if no order exists.

    Isolated courses are included.
    """
    # Kahn's algorithm. Time and space are O(V + E). The queue is first in, first
    # out, so the same input gives the same order.
    adj, indeg = _build(n, _prereq_edges(prerequisites))
    queue = deque(i for i in range(n) if indeg[i] == 0)
    order: List[int] = []
    while queue:
        u = queue.popleft()
        order.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
    return order if len(order) == n else []


def can_finish(n: int, prerequisites: Sequence[Pair]) -> bool:
    """Return True when every course can be taken (the graph has no cycle)."""
    return len(find_order(n, prerequisites)) == n


def is_valid_order(n: int, prerequisites: Sequence[Pair], order: Sequence[int]) -> bool:
    """Independent checker: every course appears once and every prerequisite holds."""
    if sorted(order) != list(range(n)):
        return False
    pos = {c: i for i, c in enumerate(order)}
    return all(pos[p] < pos[c] for c, p in prerequisites)


# ---------------------------------------------------------------------------
# Follow-up 1: nested-list output grouped by semester (BFS layers)
# ---------------------------------------------------------------------------

def find_order_levels(n: int, prerequisites: Sequence[Pair]) -> List[List[int]]:
    """Group courses into semesters, taking every ready course as early as possible.

    Inner list k holds the courses whose longest prerequisite chain has length k.
    That gives the minimum number of semesters when there is no per-semester cap.
    Each inner list is sorted. Returns [] when a cycle exists or n == 0.
    """
    adj, indeg = _build(n, _prereq_edges(prerequisites))
    layer = sorted(i for i in range(n) if indeg[i] == 0)
    levels: List[List[int]] = []
    seen = 0
    while layer:
        levels.append(layer)
        seen += len(layer)
        nxt: List[int] = []
        for u in layer:
            for v in adj[u]:
                indeg[v] -= 1
                if indeg[v] == 0:
                    nxt.append(v)
        layer = sorted(nxt)
    return levels if seen == n else []


# ---------------------------------------------------------------------------
# Variant 2: damaged nodes and their downstream effects
# ---------------------------------------------------------------------------

def unusable_nodes(n: int, edges: Sequence[Pair], damaged: Iterable[int]) -> Set[int]:
    """Return damaged nodes plus every node reachable from them (downstream effects)."""
    adj, _ = _build(n, edges)
    damaged = list(damaged)
    _check_nodes(n, damaged)
    bad: Set[int] = set()
    queue = deque()
    for d in damaged:
        if d not in bad:
            bad.add(d)
            queue.append(d)
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if v not in bad:
                bad.add(v)
                queue.append(v)
    return bad


def usable_order(n: int, edges: Sequence[Pair], damaged: Iterable[int]) -> List[int]:
    """Return a valid processing order of the nodes that survive the damage.

    Returns [] when nothing survives or when the survivors form a cycle.
    """
    # Every out-neighbor of a removed node is also removed. So a surviving node
    # has only surviving in-neighbors, and its in-degree counts just those.
    bad = unusable_nodes(n, edges, damaged)
    keep = [i for i in range(n) if i not in bad]
    if not keep:
        return []
    kept = set(keep)
    adj: Dict[int, List[int]] = {i: [] for i in keep}
    indeg: Dict[int, int] = {i: 0 for i in keep}
    for u, v in edges:
        if u in kept and v in kept:
            adj[u].append(v)
            indeg[v] += 1
    queue = deque(i for i in keep if indeg[i] == 0)
    order: List[int] = []
    while queue:
        u = queue.popleft()
        order.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
    return order if len(order) == len(keep) else []


def path_avoiding_damage(
    n: int, edges: Sequence[Pair], damaged: Iterable[int], source: int, target: int
) -> Optional[List[int]]:
    """Return a shortest source-to-target path that uses only usable nodes.

    A node is usable when it is not damaged and not downstream of a damaged
    node. Returns None when no such path exists.
    """
    # BFS gives the fewest edges.
    _check_nodes(n, (source, target))
    bad = unusable_nodes(n, edges, damaged)
    if source in bad or target in bad:
        return None
    adj, _ = _build(n, edges)
    parent: Dict[int, int] = {source: source}
    queue = deque([source])
    while queue:
        u = queue.popleft()
        if u == target:
            break
        for v in adj[u]:
            if v not in bad and v not in parent:
                parent[v] = u
                queue.append(v)
    if target not in parent:
        return None
    path = [target]
    while path[-1] != source:
        path.append(parent[path[-1]])
    return path[::-1]


def min_damaged_path(
    n: int, edges: Sequence[Pair], damaged: Iterable[int], source: int, target: int
) -> Optional[Tuple[int, List[int]]]:
    """Follow-up 2: return (damaged nodes crossed, path) with the fewest crossed.

    Damage does not spread in this follow-up. The source and the target count when
    they are damaged. Returns None when target is unreachable.
    """
    # Entering a damaged node costs 1 and any other node costs 0, so 0-1 BFS
    # solves it in O(V + E + d) time for d listed damaged ids.
    _check_nodes(n, (source, target))
    bad = set(damaged)
    _check_nodes(n, bad)
    adj, _ = _build(n, edges)
    INF = float("inf")
    dist = [INF] * n
    parent = [-1] * n
    dist[source] = 1 if source in bad else 0
    dq = deque([source])
    done = [False] * n
    while dq:
        u = dq.popleft()
        if done[u]:
            continue
        done[u] = True
        for v in adj[u]:
            w = 1 if v in bad else 0
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                parent[v] = u
                if w == 0:
                    dq.appendleft(v)
                else:
                    dq.append(v)
    if dist[target] == INF:
        return None
    path = [target]
    while path[-1] != source:
        path.append(parent[path[-1]])
    return int(dist[target]), path[::-1]


# ---------------------------------------------------------------------------
# Variant 3: merge ordered sequences that act as precedence rules
# ---------------------------------------------------------------------------

def _merge_graph(
    sequences: Sequence[Sequence[Hashable]],
) -> Tuple[List[Hashable], List[List[int]], List[int]]:
    """List the distinct values, then the links and in-degrees between them.

    Each distinct value is one node, and each adjacent pair inside a sequence is
    one edge. A value next to itself becomes a self-loop, which is a cycle.
    """
    ids: Dict[Hashable, int] = {}
    for seq in sequences:
        for x in seq:
            ids.setdefault(x, len(ids))
    # A dict drops repeated pairs and keeps the order in which they first appear.
    edges = dict.fromkeys(
        (ids[x], ids[y]) for seq in sequences for x, y in zip(seq, seq[1:])
    )
    adj, indeg = _build(len(ids), edges)
    return list(ids), adj, indeg


def merge_order(*sequences: Sequence[Hashable]) -> Optional[List[Hashable]]:
    """Return one sequence that keeps the relative order of every input, or None.

    A value repeated inside one sequence means that the rules conflict.
    """
    # Time and space are O(total length). The queue makes the result repeatable.
    values, adj, indeg = _merge_graph(sequences)
    ready = deque(i for i, d in enumerate(indeg) if d == 0)
    merged: List[Hashable] = []
    while ready:
        u = ready.popleft()
        merged.append(values[u])
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                ready.append(v)
    return merged if len(merged) == len(values) else None


def can_merge(a: Sequence[Hashable], b: Sequence[Hashable]) -> bool:
    """Return True when a and b can merge into one order that respects both."""
    return merge_order(a, b) is not None


def has_unique_merge(*sequences: Sequence[Hashable]) -> bool:
    """Return True when exactly one merged sequence keeps the order of every input."""
    # The loop header is the only line that differs from the loop in merge_order.
    values, adj, indeg = _merge_graph(sequences)
    ready = deque(i for i, d in enumerate(indeg) if d == 0)
    merged: List[Hashable] = []
    while len(ready) == 1:  # two ready values mean that either one could come next
        u = ready.popleft()
        merged.append(values[u])
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                ready.append(v)
    return len(merged) == len(values)


def smallest_merge(*sequences: Sequence[int]) -> Optional[List[int]]:
    """Return the valid merged sequence that comes first in list order, or None."""
    # A min-heap replaces the queue. O(L + D log D) time for total length L and
    # D distinct values.
    values, adj, indeg = _merge_graph(sequences)
    ready = [(values[i], i) for i, d in enumerate(indeg) if d == 0]
    heapify(ready)
    merged: List[int] = []
    while ready:
        value, u = heappop(ready)
        merged.append(value)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                heappush(ready, (values[v], v))
    return merged if len(merged) == len(values) else None
