"""g124: shortest directed cycle through a given node, plus the variants in question.md."""

from __future__ import annotations

import heapq
from collections import deque
from collections.abc import Hashable, Iterable

Node = Hashable
Edge = tuple[Node, Node]


def _successors(edges: Iterable[Edge]) -> dict[Node, list[Node]]:
    """Map each node with an outgoing edge to the nodes its edges point at."""
    out: dict[Node, list[Node]] = {}
    for source, target in edges:
        out.setdefault(source, []).append(target)
    return out


def shortest_cycle_through(edges: Iterable[Edge], v: Node) -> int:
    """Return the number of edges on the shortest directed cycle that contains v.

    Return -1 when no cycle contains v.
    """
    out = _successors(edges)
    distance = {v: 0}
    queue = deque([v])
    while queue:
        node = queue.popleft()
        for target in out.get(node, ()):
            # Test for v before the visited test. v is in `distance` from the
            # start, so the other order would skip the edge that closes the cycle.
            if target == v:
                return distance[node] + 1
            if target not in distance:
                distance[target] = distance[node] + 1
                queue.append(target)
    return -1


def shortest_cycle_nodes(edges: Iterable[Edge], v: Node) -> list[Node]:
    """Return the nodes of one shortest directed cycle through v, in travel order.

    The list starts with v and names it once. Return [] when no cycle
    contains v.
    """
    out = _successors(edges)
    parent: dict[Node, Node | None] = {v: None}
    queue = deque([v])
    while queue:
        node = queue.popleft()
        for target in out.get(node, ()):
            if target == v:
                path = [node]
                while path[-1] != v:
                    path.append(parent[path[-1]])
                return path[::-1]
            if target not in parent:
                parent[target] = node
                queue.append(target)
    return []


def lightest_cycle_through(
    edges: Iterable[tuple[Node, Node, int]], v: Node
) -> int:
    """Return the smallest total weight of a directed cycle that contains v.

    Return -1 when no cycle contains v. Raise ValueError for a weight that is
    not an integer of at least 0.
    """
    out: dict[Node, list[tuple[Node, int]]] = {}
    for source, target, weight in edges:
        if isinstance(weight, bool) or not isinstance(weight, int) or weight < 0:
            raise ValueError(f"weight must be an integer of at least 0: {weight!r}")
        out.setdefault(source, []).append((target, weight))

    best: dict[Node, int] = {}  # smallest known weight of a trip from v, v included
    # The counter breaks ties, so the heap never compares two node labels.
    counter = 0
    heap = []
    for target, weight in out.get(v, ()):
        if target not in best or weight < best[target]:
            best[target] = weight
            counter += 1
            heapq.heappush(heap, (weight, counter, target))
    while heap:
        total, _, node = heapq.heappop(heap)
        if node == v:
            return total
        if total > best[node]:
            continue  # an old entry; a lighter one was handled before
        for target, weight in out.get(node, ()):
            candidate = total + weight
            if target not in best or candidate < best[target]:
                best[target] = candidate
                counter += 1
                heapq.heappush(heap, (candidate, counter, target))
    return -1


def shortest_undirected_cycle_through(edges: Iterable[Edge], v: Node) -> int:
    """Return the length of the shortest cycle through v when edges go both ways.

    A cycle has at least three different nodes here. Repeated edges count
    once, and an edge from a node to itself is ignored. Return -1 when no
    cycle contains v.
    """
    near: dict[Node, set[Node]] = {}
    for a, b in edges:
        if a != b:
            near.setdefault(a, set()).add(b)
            near.setdefault(b, set()).add(a)

    distance = {v: 0}
    branch: dict[Node, Node] = {}  # the first node after v on the path to a node
    queue = deque()
    for first in near.get(v, ()):
        distance[first] = 1
        branch[first] = first
        queue.append(first)
    best = -1
    while queue:
        node = queue.popleft()
        for other in near[node]:
            if other == v:
                continue
            if other not in distance:
                distance[other] = distance[node] + 1
                branch[other] = branch[node]
                queue.append(other)
            elif branch[other] != branch[node]:
                # Two paths that leave v through different nodes meet here.
                length = distance[node] + distance[other] + 1
                if best == -1 or length < best:
                    best = length
    return best
