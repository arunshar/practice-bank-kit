"""a072: Print the shortest path in a graph.

Nodes are labeled 0 to n - 1. An edge is a pair (a, b), or a triple
(a, b, weight) in the weighted variants.
"""

from __future__ import annotations

import heapq
from collections import deque
from typing import Iterable, Optional

Edge = tuple[int, int]
WeightedEdge = tuple[int, int, int]


def _is_int(value: object) -> bool:
    """True for a real integer. bool is a subclass of int, so exclude it."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_label(label: object, n: int) -> None:
    """Reject bad labels. Label -1 would silently read the end of a list."""
    if not _is_int(label) or not 0 <= label < n:  # type: ignore[operator]
        raise ValueError(f"node label {label!r} is not an integer in 0..{n - 1}")


def _check_query(n: int, source: int, target: int) -> None:
    if not _is_int(n) or n < 1:
        raise ValueError("n must be a positive integer")
    _check_label(source, n)
    _check_label(target, n)


def _adjacency(n: int, edges: Iterable[Edge], directed: bool) -> list[list[int]]:
    """Neighbor lists. Every edge is validated before it is stored."""
    neighbors: list[list[int]] = [[] for _ in range(n)]
    for a, b in edges:
        _check_label(a, n)
        _check_label(b, n)
        neighbors[a].append(b)
        if not directed:
            neighbors[b].append(a)
    return neighbors


def _walk_back(parent: list[int], target: int) -> list[int]:
    """Follow parent links from the target to the source, then reverse."""
    path = [target]
    while parent[path[-1]] != -1:
        path.append(parent[path[-1]])
    path.reverse()
    return path


# ---------------------------------------------------------------- base problem

def shortest_path(
    n: int, edges: Iterable[Edge], source: int, target: int, directed: bool = False
) -> list[int]:
    """Return the nodes on a path from source to target with the fewest edges.

    Both endpoints are included. Any path with the fewest edges is correct.
    Return [source] when source equals target, and [] when there is no path.
    Raise ValueError when n < 1 or a label is not an integer in 0..n-1.
    """
    _check_query(n, source, target)
    neighbors = _adjacency(n, edges, directed)
    if source == target:
        return [source]

    parent = [-1] * n          # the node from which each node was first reached
    seen = [False] * n
    seen[source] = True        # mark on push, so no node enters the queue twice
    queue = deque([source])
    while queue:
        node = queue.popleft()
        for nxt in neighbors[node]:
            if seen[nxt]:
                continue
            seen[nxt] = True
            parent[nxt] = node
            if nxt == target:  # the first time we reach it is already optimal
                return _walk_back(parent, target)
            queue.append(nxt)
    return []


def format_path(path: list[int]) -> str:
    """Return the nodes joined by ' -> ', or 'No path' for an empty list."""
    return " -> ".join(map(str, path)) if path else "No path"


def print_shortest_path(
    n: int, edges: Iterable[Edge], source: int, target: int, directed: bool = False
) -> None:
    """Print one line: the text of format_path for a shortest path."""
    print(format_path(shortest_path(n, edges, source, target, directed)))


# ---------------------------------------------------- variant 1: weights >= 0

def cheapest_path(
    n: int,
    weighted_edges: Iterable[WeightedEdge],
    source: int,
    target: int,
    directed: bool = False,
) -> Optional[tuple[int, list[int]]]:
    """Return (cost, path) with the smallest total weight, or None if no path.

    Weights are integers >= 0. The path never repeats a node. Any path with the
    smallest cost is correct. Return (0, [source]) when source equals target.
    Raise ValueError for a bad label, a non-integer weight or a negative weight.
    """
    _check_query(n, source, target)
    neighbors: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for a, b, weight in weighted_edges:
        _check_label(a, n)
        _check_label(b, n)
        if not _is_int(weight) or weight < 0:
            raise ValueError(f"weight {weight!r} is not an integer >= 0")
        neighbors[a].append((b, weight))
        if not directed:
            neighbors[b].append((a, weight))

    best: list[Optional[int]] = [None] * n   # smallest cost found so far
    best[source] = 0
    parent = [-1] * n
    done = [False] * n
    heap = [(0, source)]
    while heap:
        cost, node = heapq.heappop(heap)
        if done[node]:
            continue                         # an older, more expensive entry
        done[node] = True                    # this cost is now final
        if node == target:
            return cost, _walk_back(parent, target)
        for nxt, weight in neighbors[node]:
            new_cost = cost + weight
            old_cost = best[nxt]
            # The comparison is strict, so zero-weight cycles cannot loop.
            if old_cost is None or new_cost < old_cost:
                best[nxt] = new_cost
                parent[nxt] = node
                heapq.heappush(heap, (new_cost, nxt))
    return None


# ----------------------------------------------- variant 2: negative weights

def _reachable(neighbors: list[list[int]], start: int) -> list[bool]:
    seen = [False] * len(neighbors)
    seen[start] = True
    stack = [start]
    while stack:
        for nxt in neighbors[stack.pop()]:
            if not seen[nxt]:
                seen[nxt] = True
                stack.append(nxt)
    return seen


def cheapest_path_signed(
    n: int, weighted_edges: Iterable[WeightedEdge], source: int, target: int
) -> Optional[tuple[int, list[int]]]:
    """Return (cost, path) for directed edges whose weights may be negative.

    Return None when there is no path. The path never repeats a node. Any path
    with the smallest cost is correct. Without such a cycle (see below), return
    (0, [source]) when source equals target.
    Raise ValueError when a cycle of negative total weight lies on some route
    from source to target. A negative cycle elsewhere does not matter.
    Raise ValueError for a bad label or a non-integer weight.
    """
    _check_query(n, source, target)
    forward: list[list[int]] = [[] for _ in range(n)]
    backward: list[list[int]] = [[] for _ in range(n)]
    edges: list[WeightedEdge] = []
    for a, b, weight in weighted_edges:
        _check_label(a, n)
        _check_label(b, n)
        if not _is_int(weight):
            raise ValueError(f"weight {weight!r} is not an integer")
        forward[a].append(b)
        backward[b].append(a)
        edges.append((a, b, weight))

    # Keep only nodes that lie on some route from source to target.
    from_source = _reachable(forward, source)
    if not from_source[target]:
        return None
    to_target = _reachable(backward, target)
    useful = [x and y for x, y in zip(from_source, to_target)]
    edges = [e for e in edges if useful[e[0]] and useful[e[1]]]

    best: list[Optional[int]] = [None] * n
    best[source] = 0
    parent = [-1] * n
    # A path without repeated nodes has at most count - 1 edges, so round
    # number count can only improve something when a negative cycle exists.
    for _ in range(sum(useful)):
        changed = False
        for a, b, weight in edges:
            cost_a = best[a]
            if cost_a is None:
                continue
            cost_b = best[b]
            if cost_b is None or cost_a + weight < cost_b:
                best[b] = cost_a + weight
                parent[b] = a
                changed = True
        if not changed:
            final_cost = best[target]
            assert final_cost is not None    # target is reachable
            return final_cost, _walk_back(parent, target)
    raise ValueError("a negative cycle lies on a route from source to target")


# ------------------------------------------- variants 3 and 4: ties in order

def _closer_neighbors(
    n: int, edges: Iterable[Edge], source: int, target: int, directed: bool
) -> tuple[list[list[int]], list[int]]:
    """Return forward neighbor lists and each node's edge count to the target.

    The count is -1 for a node that cannot reach the target.
    """
    _check_query(n, source, target)
    forward = _adjacency(n, edges, directed)
    backward: list[list[int]] = [[] for _ in range(n)]
    for a in range(n):
        for b in forward[a]:
            backward[b].append(a)
    remaining = [-1] * n
    remaining[target] = 0
    queue = deque([target])
    while queue:
        node = queue.popleft()
        for prev in backward[node]:
            if remaining[prev] == -1:
                remaining[prev] = remaining[node] + 1
                queue.append(prev)
    return forward, remaining


def smallest_shortest_path(
    n: int, edges: Iterable[Edge], source: int, target: int, directed: bool = False
) -> list[int]:
    """Return the path with the fewest edges that comes first in list order.

    Python list comparison defines the order. Return [] when there is no path.
    Raise ValueError when n < 1 or a label is not an integer in 0..n-1.
    """
    forward, remaining = _closer_neighbors(n, edges, source, target, directed)
    if remaining[source] == -1:
        return []
    path = [source]
    while path[-1] != target:
        node = path[-1]
        path.append(min(x for x in forward[node] if remaining[x] == remaining[node] - 1))
    return path


def all_shortest_paths(
    n: int, edges: Iterable[Edge], source: int, target: int, directed: bool = False
) -> list[list[int]]:
    """Return every path with the fewest edges, sorted in list order.

    Each node list appears once, even when edges repeat. Return [] when there
    is no path, and [[source]] when source equals target.
    Raise ValueError when n < 1 or a label is not an integer in 0..n-1.
    """
    forward, remaining = _closer_neighbors(n, edges, source, target, directed)
    if remaining[source] == -1:
        return []

    def choices(node: int) -> list[int]:
        # The set removes repeated edges. Reverse order suits pop() below.
        closer = {x for x in forward[node] if remaining[x] == remaining[node] - 1}
        return sorted(closer, reverse=True)

    if source == target:
        return [[source]]
    results: list[list[int]] = []
    path = [source]
    pending = [choices(source)]              # untried next nodes, per position
    while path:
        if pending[-1]:
            nxt = pending[-1].pop()
            path.append(nxt)
            pending.append(choices(nxt))
            if nxt == target:
                results.append(path.copy())
        else:
            path.pop()
            pending.pop()
    return results
