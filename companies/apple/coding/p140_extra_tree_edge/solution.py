"""p140: find the one extra edge that stops a graph from being a tree."""

from __future__ import annotations

from collections import deque
from typing import Hashable, Sequence

Edge = Sequence[int]


def _read_edges(edges: Sequence[Edge]) -> list[tuple[int, int]]:
    """Return the edges as tuples, or raise ValueError for a bad label or shape."""
    n = len(edges)
    clean: list[tuple[int, int]] = []
    for edge in edges:
        if not isinstance(edge, (list, tuple)) or len(edge) != 2:
            raise ValueError(f"expected an edge of two labels, got {edge!r}")
        for label in edge:
            if isinstance(label, bool) or not isinstance(label, int) or not 1 <= label <= n:
                raise ValueError(f"a label must be an integer from 1 to {n}, got {label!r}")
        if edge[0] == edge[1]:
            raise ValueError(f"an edge must join two different nodes, got {edge!r}")
        clean.append((edge[0], edge[1]))
    return clean


def _find(parent: list[int], node: int) -> int:
    """Return the root of node, and shorten the path on the way (path halving)."""
    while parent[node] != node:
        parent[node] = parent[parent[node]]
        node = parent[node]
    return node


def _closing_edges(n: int, edges: Sequence[tuple[int, int]], skip: int = -1) -> list[int]:
    """Return the index of each edge whose ends were already connected.

    Edges are added in input order, and the edge at index skip is left out.
    """
    parent = list(range(n + 1))
    size = [1] * (n + 1)
    closing: list[int] = []
    for index, (a, b) in enumerate(edges):
        if index == skip:
            continue
        big, small = _find(parent, a), _find(parent, b)
        if big == small:
            closing.append(index)
            continue
        if size[big] < size[small]:
            big, small = small, big
        parent[small] = big
        size[big] += size[small]
    return closing


def _closing_index(edges: Sequence[tuple[int, int]]) -> int:
    """Return the index of the only closing edge, or raise ValueError."""
    if len({(min(edge), max(edge)) for edge in edges}) != len(edges):
        raise ValueError("the same pair of nodes appears twice")
    closing = _closing_edges(len(edges), edges)
    # n edges on n nodes with exactly one closing edge make n - 1 joins,
    # so everything is connected and there is exactly one cycle.
    if len(closing) != 1:
        raise ValueError("the graph is not a tree plus one edge")
    return closing[0]


# ---------------------------------------------------------------- base problem
def find_extra_edge(edges: Sequence[Edge]) -> list[int]:
    """Return the last edge of the input whose removal leaves a tree.

    The result is a new list with the two labels as the input gives them.
    Raise ValueError if the input is not a tree on the labels 1 to len(edges)
    plus one edge between two nodes that had no edge.
    """
    clean = _read_edges(edges)
    return list(clean[_closing_index(clean)])


# ------------------------------------------------------ variant A: every answer
def find_removable_edges(edges: Sequence[Edge]) -> list[list[int]]:
    """Return every edge whose removal alone leaves a tree, in input order.

    Raise ValueError in the same cases as find_extra_edge.
    """
    clean = _read_edges(edges)
    _closing_index(clean)  # only for its check of the promise
    n = len(clean)
    neighbors: list[list[int]] = [[] for _ in range(n + 1)]
    for a, b in clean:
        neighbors[a].append(b)
        neighbors[b].append(a)
    degree = [len(near) for near in neighbors]
    leaves = deque(node for node in range(1, n + 1) if degree[node] == 1)
    while leaves:
        node = leaves.popleft()
        degree[node] = 0  # the node is gone
        for other in neighbors[node]:
            if degree[other] > 0:
                degree[other] -= 1
                if degree[other] == 1:
                    leaves.append(other)
    # Only the cycle is left. It has no chord, because that would be a second cycle.
    return [[a, b] for a, b in clean if degree[a] > 0 and degree[b] > 0]


# ------------------------------------------- variant B: edges arrive over time
class LinkMonitor:
    """Links between named machines arrive one at a time."""

    def __init__(self) -> None:
        """Start with no machine and no link."""
        self._parent: dict[Hashable, Hashable] = {}
        self._size: dict[Hashable, int] = {}
        self._extra: list[tuple[Hashable, Hashable]] = []

    def add(self, first: Hashable, second: Hashable) -> bool:
        """Return True if the link joins two machines that had no route, else False."""
        for name in (first, second):
            if name not in self._parent:
                self._parent[name] = name
                self._size[name] = 1
        big, small = self._root(first), self._root(second)
        if big == small:
            self._extra.append((first, second))
            return False
        if self._size[big] < self._size[small]:
            big, small = small, big
        self._parent[small] = big
        self._size[big] += self._size[small]
        return True

    def extra_links(self) -> list[tuple[Hashable, Hashable]]:
        """Return a new list of the links for which add returned False, oldest first."""
        return list(self._extra)

    def _root(self, name: Hashable) -> Hashable:
        while self._parent[name] != name:
            self._parent[name] = self._parent[self._parent[name]]
            name = self._parent[name]
        return name


# ------------------------------------------------- variant C: directed edges
def _is_rooted_tree_without(edges: Sequence[tuple[int, int]], skip: int) -> bool:
    """Return whether the other edges form a tree that points away from one root."""
    has_parent = [False] * (len(edges) + 1)
    for index, (_, child) in enumerate(edges):
        if index == skip:
            continue
        if has_parent[child]:
            return False
        has_parent[child] = True
    # n - 1 edges without a closing edge connect all n nodes.
    return not _closing_edges(len(edges), edges, skip)


def find_extra_directed_edge(edges: Sequence[Edge]) -> list[int]:
    """Return the last edge whose removal leaves a tree that points away from one root.

    An edge [a, b] points from a to b. Raise ValueError if no edge qualifies or
    if the same directed edge appears twice.
    """
    clean = _read_edges(edges)
    if len(set(clean)) != len(clean):
        raise ValueError("the same directed edge appears twice")
    into: list[int] = [-1] * (len(clean) + 1)
    candidates: list[int] = []
    for index, (_, child) in enumerate(clean):
        if into[child] >= 0:
            # Only one of the two edges into this node can be the extra one.
            candidates = [index, into[child]]
            break
        into[child] = index
    if not candidates:
        # Every node has a parent, so the extra edge points at the old root.
        candidates = _closing_edges(len(clean), clean)[:1]
    for index in candidates:
        if _is_rooted_tree_without(clean, index):
            return list(clean[index])
    raise ValueError("no single edge can be removed to leave a rooted tree")
