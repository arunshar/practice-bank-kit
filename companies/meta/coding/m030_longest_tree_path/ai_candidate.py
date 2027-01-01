"""Longest path in a tree: binary form, edge-list form, path recovery and weighted form.

Each function runs in O(n) time and O(n) space for a tree of n nodes.
"""
from __future__ import annotations

from collections import deque
from typing import Optional, Sequence


class TreeNode:
    """A binary tree node with a value and two optional children."""

    def __init__(self, val: int, left: Optional[TreeNode] = None,
                 right: Optional[TreeNode] = None) -> None:
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        return f"TreeNode({self.val})"


def longest_path_binary(root: Optional[TreeNode]) -> int:
    """Return the length in edges of the longest path that joins two nodes.

    An empty tree and a single node both give 0.
    """
    if root is None:
        return 0

    # Parents come before their children, so the reversed list is bottom-up.
    order = [root]
    for node in order:
        for child in (node.left, node.right):
            if child is not None:
                order.append(child)

    height: dict[int, int] = {}  # number of nodes on the longest downward chain
    best = 0
    for node in reversed(order):
        left = height[node.left.val] if node.left else 0
        right = height[node.right.val] if node.right else 0
        best = max(best, left + right)
        height[node.val] = 1 + max(left, right)
    return best


def _is_int(value: object) -> bool:
    """Return True for a real integer. Booleans do not count."""
    return isinstance(value, int) and not isinstance(value, bool)


def _build_neighbors(edges: Sequence[Sequence[int]]) -> list[list[int]]:
    """Validate the edges and return the adjacency lists.

    Raise ValueError for a malformed edge, a bad label, a self-loop or a
    repeated edge.
    """
    n = len(edges) + 1
    neighbors: list[list[int]] = [[] for _ in range(n)]
    seen: set[tuple[int, int]] = set()
    for edge in edges:
        if len(edge) != 2:
            raise ValueError(f"expected an edge with two labels, got {edge!r}")
        u, v = edge
        for label in (u, v):
            if not _is_int(label) or not 0 <= label < n:
                raise ValueError(f"label {label!r} is not an integer in 0..{n - 1}")
        if u == v:
            raise ValueError(f"self-loop at node {u}")
        key = (min(u, v), max(u, v))
        if key in seen:
            raise ValueError(f"repeated edge {key}")
        seen.add(key)
        neighbors[u].append(v)
        neighbors[v].append(u)
    return neighbors


def _breadth_first(neighbors: list[list[int]], start: int) -> tuple[list[int], list[int]]:
    """Return the visit order from start and the parent of each node.

    The start node is its own parent. The last node in the order is one of the
    nodes farthest from start.
    """
    parent = [-1] * len(neighbors)
    parent[start] = start
    order: list[int] = []
    queue = deque([start])
    while queue:
        node = queue.popleft()
        order.append(node)
        for other in neighbors[node]:
            if parent[other] == -1:
                parent[other] = node
                queue.append(other)
    return order, parent


def longest_path_edges(edges: Sequence[Sequence[int]]) -> int:
    """Return the length in edges of the longest path of an undirected tree.

    The tree has len(edges) + 1 nodes, labeled from 0. Raise ValueError if the
    input is not a valid tree.
    """
    neighbors = _build_neighbors(edges)
    order, parent = _breadth_first(neighbors, 0)
    down = [0] * len(neighbors)  # edges on the longest chain below each node
    best = 0
    for node in reversed(order[1:]):
        above = parent[node]
        chain = down[node] + 1
        best = max(best, down[above] + chain)
        down[above] = max(down[above], chain)
    return best


def longest_path_nodes(edges: Sequence[Sequence[int]]) -> list[int]:
    """Return the labels along one longest path, from one end to the other.

    The first search finds one end of a longest path, and the second search
    finds the other end. Raise ValueError if the input is not a valid tree.
    """
    neighbors = _build_neighbors(edges)
    first_order, _ = _breadth_first(neighbors, 0)
    start = first_order[-1]
    second_order, parent = _breadth_first(neighbors, start)
    path = [second_order[-1]]
    while path[-1] != start:
        path.append(parent[path[-1]])
    return path


def longest_weighted_path(edges: Sequence[Sequence[int]]) -> int:
    """Return the largest sum of edge weights over all paths of a tree.

    Each edge is (u, v, weight), and a weight may be negative. A path may stay
    at one node, so the result is at least 0. Raise ValueError for a weight
    that is not an integer or for an input that is not a valid tree.
    """
    for edge in edges:
        if len(edge) != 3:
            raise ValueError(f"expected two labels and a weight, got {edge!r}")
        if not _is_int(edge[2]):
            raise ValueError(f"weight {edge[2]!r} is not an integer")

    neighbors = _build_neighbors([(u, v) for u, v, _ in edges])
    order, parent = _breadth_first(neighbors, 0)

    children: list[list[tuple[int, int]]] = [[] for _ in neighbors]
    for u, v, weight in edges:
        if parent[v] == u:
            children[u].append((v, weight))
        else:
            children[v].append((u, weight))

    best = 0

    def best_chain(node: int) -> int:
        """Return the best sum of a chain that starts at node and goes down."""
        nonlocal best
        first = second = 0
        for child, weight in children[node]:
            chain = best_chain(child) + weight
            if chain > first:
                first, second = chain, first
            elif chain > second:
                second = chain
        best = max(best, first + second)
        return first

    best_chain(order[0])
    return best


class NaryNode:
    """A tree node with a value and a list of any number of children."""

    def __init__(self, val: int, children: Optional[Sequence[NaryNode]] = None) -> None:
        self.val = val
        self.children = list(children) if children is not None else []

    def __repr__(self) -> str:
        return f"NaryNode({self.val})"


def longest_path_nary(root: Optional[NaryNode]) -> int:
    """Return the length in edges of the longest path of a tree with child lists.

    An empty tree and a single node both give 0.
    """
    if root is None:
        return 0
    order = [root]
    for node in order:
        order.extend(node.children)
    height: dict[int, int] = {}
    best = 0
    for node in reversed(order):
        first = second = 0
        for child in node.children:
            chain = height[id(child)]
            if chain > first:
                first, second = chain, first
            elif chain > second:
                second = chain
        best = max(best, first + second)
        height[id(node)] = 1 + first
    return best


def longest_sorted_path_bst(root: Optional[TreeNode]) -> int:
    """Return the edges on the longest path of a search tree whose values are sorted.

    Every path that qualifies goes down through left children on one side of its
    top node and through right children on the other side.
    """
    if root is None:
        return 0
    order = [root]
    for node in order:
        for child in (node.left, node.right):
            if child is not None:
                order.append(child)
    runs: dict[int, tuple[int, int]] = {}  # steps down by left links, by right links
    best = 0
    for node in reversed(order):
        left_run = 1 + runs[id(node.left)][0] if node.left else 0
        right_run = 1 + runs[id(node.right)][1] if node.right else 0
        best = max(best, left_run + right_run)
        runs[id(node)] = (left_run, right_run)
    return best
