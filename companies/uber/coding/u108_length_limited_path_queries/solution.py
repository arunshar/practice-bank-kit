"""u108: path queries that allow only edges below a length limit."""

from __future__ import annotations

import math
from collections.abc import Iterator, Sequence
from typing import Optional


def _check_int(name: str, value: object, low: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise ValueError(f"{name} must be an integer of at least {low}, got {value!r}")


def _check_node(node: object, n: int) -> None:
    _check_int("a node number", node, 0)
    if node >= n:  # type: ignore[operator]
        raise ValueError(f"unknown node number {node}")


def _check_row(row: object, size: int, n: int) -> None:
    """Check size - 1 node numbers followed by one length or limit."""
    if not isinstance(row, (list, tuple)) or len(row) != size:
        raise ValueError(f"expected {size} integers, got {row!r}")
    for node in row[:-1]:
        _check_node(node, n)
    _check_int("a length or limit", row[-1], 1)


def _sorted_edges(n: int, edge_list: Sequence[Sequence[int]]) -> list[Sequence[int]]:
    _check_int("n", n, 1)
    for edge in edge_list:
        _check_row(edge, 3, n)
    return sorted(edge_list, key=lambda edge: edge[2])


class _Groups:
    """Union-find over the nodes 0 to n - 1, with the size of each group."""

    def __init__(self, n: int) -> None:
        self._parent = list(range(n))
        self._size = [1] * n

    def find(self, node: int) -> int:
        parent = self._parent
        while parent[node] != node:
            parent[node] = parent[parent[node]]  # halve the path as we climb
            node = parent[node]
        return node

    def union(self, a: int, b: int) -> None:
        a, b = self.find(a), self.find(b)
        if a == b:
            return
        if self._size[a] < self._size[b]:
            a, b = b, a
        self._parent[b] = a
        self._size[a] += self._size[b]

    def size_of(self, node: int) -> int:
        return self._size[self.find(node)]


def _groups_below(
    n: int, edges: Sequence[Sequence[int]], limits: Sequence[int]
) -> Iterator[tuple[int, _Groups]]:
    """Yield (index, groups) for each limit, from the smallest limit to the largest.

    The groups are joined by exactly the edges that are shorter than limits[index].
    The edges must be sorted by length.
    """
    groups = _Groups(n)
    used = 0  # edges[:used] are already in the groups
    for index in sorted(range(len(limits)), key=limits.__getitem__):
        while used < len(edges) and edges[used][2] < limits[index]:
            groups.union(edges[used][0], edges[used][1])
            used += 1
        yield index, groups


def limited_paths_exist(
    n: int,
    edge_list: Sequence[Sequence[int]],
    queries: Sequence[Sequence[int]],
) -> list[bool]:
    """Return, for each query [p, q, limit], whether q can be reached from p.

    Only edges with a length strictly below limit may be used. The answers are in
    the order of the queries. Raise ValueError for invalid input.
    """
    edges = _sorted_edges(n, edge_list)
    for query in queries:
        _check_row(query, 3, n)
    answers = [False] * len(queries)
    for index, groups in _groups_below(n, edges, [query[2] for query in queries]):
        p, q, _ = queries[index]
        answers[index] = groups.find(p) == groups.find(q)
    return answers


def reachable_counts(
    n: int,
    edge_list: Sequence[Sequence[int]],
    queries: Sequence[Sequence[int]],
) -> list[int]:
    """Return, for each query (p, limit), how many nodes p can reach.

    Only edges with a length strictly below limit may be used, and p itself
    counts. The answers are in the order of the queries. Raise ValueError for
    invalid input.
    """
    edges = _sorted_edges(n, edge_list)
    for query in queries:
        _check_row(query, 2, n)
    answers = [0] * len(queries)
    for index, groups in _groups_below(n, edges, [query[1] for query in queries]):
        answers[index] = groups.size_of(queries[index][0])
    return answers


class LimitedPathService:
    """Answer path queries about a fixed graph, one query at a time."""

    def __init__(self, n: int, edge_list: Sequence[Sequence[int]]) -> None:
        """Raise ValueError for an invalid graph."""
        edges = _sorted_edges(n, edge_list)
        self._n = n
        # A union-find tree without path shortening. link[x] is the length of the
        # edge that hung x below its parent, and it is infinite for a root. Edges
        # come in sorted order, so links never get shorter on the way up.
        self._parent = list(range(n))
        self._link: list[float] = [math.inf] * n
        size = [1] * n
        for u, v, length in edges:
            a, b = self._root(u), self._root(v)
            if a == b:
                continue
            if size[a] < size[b]:
                a, b = b, a
            self._parent[b] = a
            self._link[b] = length
            size[a] += size[b]

    def _root(self, node: int) -> int:
        while self._parent[node] != node:
            node = self._parent[node]
        return node

    def path_exists(self, p: int, q: int, limit: int) -> bool:
        """Return whether q can be reached from p along edges shorter than limit.

        Raise ValueError for an unknown node or a limit below 1.
        """
        _check_row((p, q, limit), 3, self._n)
        needed = self.longest_edge_needed(p, q)
        return needed is not None and needed < limit

    def longest_edge_needed(self, p: int, q: int) -> Optional[int]:
        """Return the smallest possible longest edge on a path from p to q.

        Return 0 when p equals q, and None when no path exists. Raise ValueError
        for an unknown node.
        """
        _check_node(p, self._n)
        _check_node(q, self._n)
        needed = 0
        while p != q:
            if self._link[p] > self._link[q]:
                p, q = q, p
            if self._link[p] == math.inf:
                return None  # two different roots
            # Climbing the shorter link first visits the links in sorted order.
            needed = self._link[p]
            p = self._parent[p]
        return needed
