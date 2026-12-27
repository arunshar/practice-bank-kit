"""Distances from the nodes of an undirected graph to its cycle."""

from __future__ import annotations

from collections import deque
from typing import Sequence

Edge = tuple[int, int]


def distances_to_cycle(n: int, edges: Sequence[Edge]) -> list[int]:
    """Return a list whose entry i is the distance in edges from node i to the cycle.

    Nodes are 0 to n - 1. The graph must be connected, with exactly one cycle.
    Raise ValueError for a bad label, a self loop, a repeated edge, or a graph
    that breaks either condition.
    """
    neighbors = _build_neighbors(n, edges)
    _require_one_cycle(neighbors, len(edges), connected=True)
    return _distances(neighbors)


def distances_or_unreachable(n: int, edges: Sequence[Edge]) -> list[int]:
    """Return the distances to the cycle, with -1 for nodes that cannot reach it.

    The graph must have exactly one cycle, but it may be disconnected. Raise
    ValueError for a bad label, a self loop, a repeated edge, or a cycle count
    other than one.
    """
    neighbors = _build_neighbors(n, edges)
    _require_one_cycle(neighbors, len(edges), connected=False)
    return _distances(neighbors)


def closest_cycle_nodes(n: int, edges: Sequence[Edge]) -> list[int]:
    """Return a list whose entry i is the label of the cycle node closest to node i.

    A cycle node returns its own label. The input rules and the errors are those
    of distances_to_cycle.
    """
    neighbors = _build_neighbors(n, edges)
    _require_one_cycle(neighbors, len(edges), connected=True)
    order, parent = _peel(neighbors)
    closest = list(range(n))
    for node in reversed(order):
        closest[node] = closest[parent[node]]
    return closest


def distances_to_any_cycle(n: int, edges: Sequence[Edge]) -> list[int]:
    """Return the distance from each node to the closest node that is on a cycle.

    The graph may have any number of cycles and may be disconnected. The entry is
    -1 when no cycle can be reached. Raise ValueError for a bad label, a self
    loop or a repeated edge.
    """
    neighbors = _build_neighbors(n, edges)
    distance = [-1] * n
    queue: deque[int] = deque()
    for node, on_cycle in enumerate(_on_some_cycle(neighbors)):
        if on_cycle:
            distance[node] = 0
            queue.append(node)
    # All cycle nodes start together, so the first visit to a node is the shortest.
    while queue:
        node = queue.popleft()
        for other in neighbors[node]:
            if distance[other] == -1:
                distance[other] = distance[node] + 1
                queue.append(other)
    return distance


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _build_neighbors(n: int, edges: Sequence[Edge]) -> list[list[int]]:
    """Check the input and return the neighbor list of every node."""
    if not _is_int(n) or n < 1:
        raise ValueError("n must be an integer of at least 1")
    neighbors: list[list[int]] = [[] for _ in range(n)]
    seen: set[Edge] = set()
    for a, b in edges:
        for label in (a, b):
            if not _is_int(label) or not 0 <= label < n:
                raise ValueError(f"bad node label: {label!r}")
        if a == b:
            raise ValueError(f"self loop at node {a}")
        key = (a, b) if a < b else (b, a)
        if key in seen:
            raise ValueError(f"repeated edge: {key}")
        seen.add(key)
        neighbors[a].append(b)
        neighbors[b].append(a)
    return neighbors


def _require_one_cycle(
    neighbors: list[list[int]], edge_count: int, connected: bool
) -> None:
    """Raise ValueError unless there is one cycle (and one component, if asked)."""
    n = len(neighbors)
    seen = [False] * n
    components = 0
    for start in range(n):
        if seen[start]:
            continue
        components += 1
        seen[start] = True
        stack = [start]
        while stack:
            for other in neighbors[stack.pop()]:
                if not seen[other]:
                    seen[other] = True
                    stack.append(other)
    if connected and components != 1:
        raise ValueError("the graph must be connected")
    # A forest has n - components edges, and exactly one extra edge means one cycle.
    if edge_count != n - components + 1:
        raise ValueError("the graph must have exactly one cycle")


def _peel(neighbors: list[list[int]]) -> tuple[list[int], list[int]]:
    """Remove nodes of degree 0 or 1 until none is left.

    Return the removal order and, for each removed node, the one neighbor that
    was still present at that moment (-1 if there was none).
    """
    degree = [len(adjacent) for adjacent in neighbors]
    parent = [-1] * len(neighbors)
    removed = [False] * len(neighbors)
    # This list is also the queue: the loop below reads entries as they arrive.
    order = [node for node, d in enumerate(degree) if d <= 1]
    for node in order:
        removed[node] = True
        for other in neighbors[node]:
            if not removed[other]:
                parent[node] = other
                degree[other] -= 1
                if degree[other] == 1:
                    order.append(other)
    return order, parent


def _distances(neighbors: list[list[int]]) -> list[int]:
    """Return the distances to the only cycle, with -1 where it is unreachable."""
    order, parent = _peel(neighbors)
    distance = [0] * len(neighbors)  # nodes that were never removed keep 0
    # A parent is removed later than its child, so the reverse order meets it first.
    for node in reversed(order):
        up = parent[node]
        distance[node] = -1 if up == -1 or distance[up] == -1 else distance[up] + 1
    return distance


def _on_some_cycle(neighbors: list[list[int]]) -> list[bool]:
    """Mark the nodes that touch at least one edge that is not a bridge."""
    n = len(neighbors)
    entered = [-1] * n  # order of the first visit
    low = [0] * n  # earliest visit reachable with one back edge from the subtree
    parent = [-1] * n
    marked = [False] * n
    next_index = [0] * n
    clock = 0
    for root in range(n):
        if entered[root] != -1:
            continue
        entered[root] = low[root] = clock
        clock += 1
        stack = [root]
        while stack:
            node = stack[-1]
            if next_index[node] < len(neighbors[node]):
                other = neighbors[node][next_index[node]]
                next_index[node] += 1
                if entered[other] == -1:
                    parent[other] = node
                    entered[other] = low[other] = clock
                    clock += 1
                    stack.append(other)
                elif other != parent[node]:
                    low[node] = min(low[node], entered[other])
                    marked[node] = marked[other] = True  # a back edge closes a cycle
            else:
                stack.pop()
                up = parent[node]
                if up != -1:
                    low[up] = min(low[up], low[node])
                    if low[node] <= entered[up]:  # the edge (up, node) is no bridge
                        marked[up] = marked[node] = True
    return marked
