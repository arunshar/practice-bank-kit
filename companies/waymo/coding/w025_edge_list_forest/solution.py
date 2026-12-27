"""w025: decide whether (parent, child) edges form a forest."""

from __future__ import annotations

from typing import Iterable, Optional, Sequence

Edge = Sequence[str]


def _check_label(label: object) -> str:
    """Return the label, or raise ValueError when it is not a non-empty string."""
    if not isinstance(label, str) or not label:
        raise ValueError(f"label must be a non-empty string, got {label!r}")
    return label


def _checked_edges(edges: Iterable[Edge]) -> list[tuple[str, str]]:
    """Validate every edge before any work starts, and return clean pairs."""
    pairs: list[tuple[str, str]] = []
    for edge in edges:
        # The type check matters: the string "ab" would unpack into two labels.
        if not isinstance(edge, (tuple, list)) or len(edge) != 2:
            raise ValueError(f"edge must be a (parent, child) pair, got {edge!r}")
        pairs.append((_check_label(edge[0]), _check_label(edge[1])))
    return pairs


class _DisjointSets:
    """Union-find with union by size and path halving. It uses no recursion."""

    def __init__(self) -> None:
        self._up: dict[str, str] = {}
        self._size: dict[str, int] = {}

    def find(self, node: str) -> str:
        """Return the representative of the node's group, adding a new node."""
        up = self._up
        if node not in up:
            up[node] = node
            self._size[node] = 1
        while up[node] != node:
            up[node] = up[up[node]]  # Skip one level on the way up.
            node = up[node]
        return node

    def union(self, first: str, second: str) -> bool:
        """Join two groups. Return False when they are already one group."""
        a, b = self.find(first), self.find(second)
        if a == b:
            return False
        if self._size[a] < self._size[b]:
            a, b = b, a
        self._up[b] = a
        self._size[a] += self._size[b]
        return True


def is_forest(edges: Iterable[Edge]) -> bool:
    """Return True when the (parent, child) edges form a forest.

    An empty input returns True. Raise ValueError for a malformed edge.
    """
    return first_bad_edge(edges) is None


def is_forest_second_method(edges: Iterable[Edge]) -> bool:
    """Return the same answer as is_forest, computed by a different method.

    An empty input returns True. Raise ValueError for a malformed edge.
    """
    parent_of: dict[str, str] = {}
    for parent, child in _checked_edges(edges):
        if child in parent_of:
            return False
        parent_of[child] = parent

    # Each node now has at most one parent, so a walk upward never branches.
    # A node is unseen, on the current walk, or finished (known to be safe).
    finished: set[str] = set()
    for start in parent_of:
        walk: set[str] = set()
        node: Optional[str] = start
        while node is not None and node not in finished:
            if node in walk:
                return False  # The walk came back to itself.
            walk.add(node)
            node = parent_of.get(node)  # A root has no parent and ends the walk.
        finished |= walk
    return True


def count_trees(edges: Iterable[Edge], nodes: Iterable[str] = ()) -> Optional[int]:
    """Return the number of trees, or None when the edges are not a forest.

    Every label in nodes is part of the graph even when no edge uses it, and
    such a label is a tree of its own. Raise ValueError for a malformed edge
    or label.
    """
    pairs = _checked_edges(edges)
    all_nodes = {_check_label(label) for label in nodes}
    if first_bad_edge(pairs) is not None:
        return None
    for pair in pairs:
        all_nodes.update(pair)
    # In a forest every node except a root is the child of exactly one edge.
    return len(all_nodes) - len(pairs)


def first_bad_edge(edges: Iterable[Edge]) -> Optional[int]:
    """Return the zero-based index of the first edge that breaks the forest.

    The edges before that index form a forest, and adding the edge at that
    index gives a graph that is not a forest. Return None when all of the
    edges together form a forest. Raise ValueError for a malformed edge.
    """
    has_parent: set[str] = set()
    groups = _DisjointSets()
    for index, (parent, child) in enumerate(_checked_edges(edges)):
        if child in has_parent:
            return index  # Second parent, or the same edge again.
        if not groups.union(parent, child):
            return index  # The two ends were already connected: a cycle.
        has_parent.add(child)
    return None
