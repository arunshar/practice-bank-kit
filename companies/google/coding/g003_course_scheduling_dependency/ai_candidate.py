"""Course scheduling and dependency variants, solved with topological ordering.

Every variant reduces to Kahn's algorithm on a directed graph:

- Part 1: one valid course order, plus a semester-by-semester grouping.
- Part 2: drop damaged nodes and everything downstream, then return a
  processing order or a shortest clean path. The follow-up allows damaged
  nodes on the path and minimizes how many are crossed (0-1 BFS).
- Part 3: merge ordered sequences that act as precedence rules, test whether
  the merge is unique, and find the smallest merge in list order.

Every function runs in O(V + E) time and space, apart from the sort inside each
semester and the heap in the smallest merge.
"""

from __future__ import annotations

from collections import deque
from heapq import heapify, heappop, heappush
from typing import Dict, Hashable, Iterable, List, Optional, Sequence, Set, Tuple

Pair = Tuple[int, int]


def _build(n: int, edges: Iterable[Pair]) -> Tuple[List[List[int]], List[int]]:
    """Return adjacency lists and in-degrees for directed edges u -> v."""
    adj: List[List[int]] = [[] for _ in range(n)]
    indeg = [0] * n
    for u, v in edges:
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"edge ({u}, {v}) has a node outside 0..{n - 1}")
        adj[u].append(v)
        indeg[v] += 1
    return adj, indeg


def _check_nodes(n: int, nodes: Iterable[int]) -> None:
    """Raise ValueError for any label outside 0..n-1."""
    for x in nodes:
        if not (0 <= x < n):
            raise ValueError(f"node {x} is outside 0..{n - 1}")


def _prereq_edges(pairs: Iterable[Pair]) -> List[Pair]:
    """Turn (course, prereq) pairs into edges prereq -> course."""
    return [(p, c) for c, p in pairs]


def _kahn(adj: List[List[int]], indeg: List[int]) -> List[int]:
    """Run Kahn's algorithm in place and return the nodes in the order they finish."""
    queue = deque(i for i, d in enumerate(indeg) if d == 0)
    order: List[int] = []
    while queue:
        u = queue.popleft()
        order.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
    return order


# Part 1: course ordering

def find_order(n: int, prerequisites: Sequence[Pair]) -> List[int]:
    """Return one valid order of courses 0..n-1, or [] when a cycle blocks it."""
    adj, indeg = _build(n, _prereq_edges(prerequisites))
    order = _kahn(adj, indeg)
    return order if len(order) == n else []


def can_finish(n: int, prerequisites: Sequence[Pair]) -> bool:
    """Return True when every course can be taken."""
    return len(find_order(n, prerequisites)) == n


def is_valid_order(n: int, prerequisites: Sequence[Pair], order: Sequence[int]) -> bool:
    """Independent checker: every course appears once and every prerequisite holds."""
    if sorted(order) != list(range(n)):
        return False
    pos = {c: i for i, c in enumerate(order)}
    return all(pos[p] < pos[c] for c, p in prerequisites)


def find_order_levels(n: int, prerequisites: Sequence[Pair]) -> List[List[int]]:
    """Group courses into semesters, taking each course as early as possible.

    Inner list k holds the courses whose longest prerequisite chain has length k,
    which gives the fewest semesters when there is no per-semester cap. Each inner
    list is sorted. Returns [] when n == 0 or when a cycle exists.
    """
    adj, indeg = _build(n, _prereq_edges(prerequisites))
    levels: List[List[int]] = []
    layer = [i for i in range(n) if indeg[i] == 0]
    while layer:
        levels.append(sorted(layer))
        nxt: List[int] = []
        for u in layer:
            for v in adj[u]:
                indeg[v] -= 1
                if indeg[v] == 0:
                    nxt.append(v)
        layer = nxt
    return levels


# Part 2: damaged nodes and their downstream effects

def unusable_nodes(n: int, edges: Sequence[Pair], damaged: Iterable[int]) -> Set[int]:
    """Return the damaged nodes plus every node that depends on one of them."""
    damaged = list(damaged)
    _check_nodes(n, damaged)
    adj, _ = _build(n, _prereq_edges(edges))
    bad: Set[int] = set(damaged)
    queue = deque(bad)
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if v not in bad:
                bad.add(v)
                queue.append(v)
    return bad


def usable_order(n: int, edges: Sequence[Pair], damaged: Iterable[int]) -> List[int]:
    """Return a topological order of the nodes that survive the damage.

    Returns [] when nothing survives or when the survivors contain a cycle.
    """
    bad = unusable_nodes(n, edges, damaged)
    survivors = [i for i in range(n) if i not in bad]
    if not survivors:
        return []
    index = {node: k for k, node in enumerate(survivors)}
    sub_edges = [
        (index[u], index[v]) for u, v in edges if u in survivors and v in survivors
    ]
    adj, indeg = _build(len(survivors), sub_edges)
    order = _kahn(adj, indeg)
    if len(order) != len(survivors):
        return []
    return [survivors[k] for k in order]


def path_avoiding_damage(
    n: int, edges: Sequence[Pair], damaged: Iterable[int], source: int, target: int
) -> Optional[List[int]]:
    """Return a fewest-edge path from source to target through usable nodes only.

    Returns None when no clean path exists.
    """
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
    """Return (cost, path) for the path that crosses the fewest damaged nodes.

    Damage does not spread here. Entering a damaged node costs 1 and any other
    node costs 0, so a 0-1 BFS with a deque finds the minimum. The source counts
    when it is damaged. Returns None when target is unreachable.
    """
    _check_nodes(n, (source, target))
    bad = set(damaged)
    _check_nodes(n, bad)
    adj, _ = _build(n, edges)
    inf = float("inf")
    dist = [inf] * n
    parent = [-1] * n
    dist[source] = 1 if source in bad else 0
    done = [False] * n
    dq = deque([source])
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
    if dist[target] == inf:
        return None
    path = [target]
    while path[-1] != source:
        path.append(parent[path[-1]])
    return int(dist[target]), path[::-1]


# Part 3: merging ordered sequences

def _merge_graph(
    sequences: Sequence[Sequence[Hashable]],
) -> Tuple[List[Hashable], List[List[int]], List[int]]:
    """Return the distinct values, their adjacency lists and their in-degrees.

    Each distinct value is a node and each adjacent pair inside a sequence is an
    edge. A set of edges keeps a repeated pair from counting twice.
    """
    ids: Dict[Hashable, int] = {}
    for seq in sequences:
        for x in seq:
            ids.setdefault(x, len(ids))
    edges: Set[Pair] = set()
    for seq in sequences:
        for x, y in zip(seq, seq[1:]):
            edges.add((ids[x], ids[y]))
    adj, indeg = _build(len(ids), edges)
    return list(ids), adj, indeg


def merge_order(*sequences: Sequence[Hashable]) -> Optional[List[Hashable]]:
    """Return one sequence that keeps the relative order of every input, or None.

    A cycle, including a value repeated inside one sequence, means the rules
    conflict.
    """
    values, adj, indeg = _merge_graph(sequences)
    order = _kahn(adj, indeg)
    if len(order) != len(values):
        return None
    return [values[i] for i in order]


def can_merge(a: Sequence[Hashable], b: Sequence[Hashable]) -> bool:
    """Return True when a and b merge into one order that respects both."""
    return merge_order(a, b) is not None


def has_unique_merge(*sequences: Sequence[Hashable]) -> bool:
    """Return True when exactly one merged sequence respects every input.

    The choice is forced at a step only when one single value is ready.
    """
    values, adj, indeg = _merge_graph(sequences)
    queue = deque(i for i, d in enumerate(indeg) if d == 0)
    placed = 0
    while len(queue) == 1:
        u = queue.popleft()
        placed += 1
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                queue.append(v)
    return placed == len(values)


def smallest_merge(*sequences: Sequence[int]) -> Optional[List[int]]:
    """Return the valid merge that comes first in list order, or None.

    A min-heap always gives the smallest value that is ready.
    """
    values, adj, indeg = _merge_graph(sequences)
    heap = [(values[i], i) for i, d in enumerate(indeg) if d == 0]
    heapify(heap)
    out: List[int] = []
    while heap:
        value, u = heappop(heap)
        out.append(value)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                heappush(heap, (values[v], v))
    return out if len(out) == len(values) else None
