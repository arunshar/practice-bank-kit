"""Longest path between two nodes of a tree, for binary, general, edge-list, weighted and search trees."""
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


class NaryNode:
    """A tree node with a value and a list of any number of children."""

    def __init__(self, val: int, children: Optional[Sequence[NaryNode]] = None) -> None:
        self.val = val
        self.children = list(children) if children is not None else []

    def __repr__(self) -> str:
        return f"NaryNode({self.val})"


def longest_path_binary(root: Optional[TreeNode]) -> int:
    """Return the length in edges of the longest path that joins two nodes.

    Return 0 for a single node and for an empty tree (None).
    """
    if root is None:
        return 0

    # List every parent before its children. The list grows while we read it.
    order = [root]
    for node in order:
        if node.left is not None:
            order.append(node.left)
        if node.right is not None:
            order.append(node.right)

    # depth[id(node)] is the number of nodes on the longest downward chain that
    # starts at node. A missing child has depth 0, so the depth of a child is
    # also the number of edges from its parent to the bottom of that chain.
    depth: dict[int, int] = {}
    best = 0
    for node in reversed(order):
        left = depth[id(node.left)] if node.left is not None else 0
        right = depth[id(node.right)] if node.right is not None else 0
        best = max(best, left + right)  # the path that bends at this node
        depth[id(node)] = 1 + max(left, right)
    return best


def longest_path_nary(root: Optional[NaryNode]) -> int:
    """Return the length in edges of the longest path that joins two nodes.

    A node may have any number of children. Return 0 for a single node and for
    an empty tree (None).
    """
    if root is None:
        return 0
    order = [root]
    for node in order:
        order.extend(node.children)

    depth: dict[int, int] = {}  # nodes on the longest downward chain from a node
    best = 0
    for node in reversed(order):
        # Two variables are enough, so the child chains need no sorting.
        longest = second = 0
        for child in node.children:
            chain = depth[id(child)]
            if chain > longest:
                longest, second = chain, longest
            elif chain > second:
                second = chain
        best = max(best, longest + second)
        depth[id(node)] = 1 + longest
    return best


def longest_sorted_path_bst(root: Optional[TreeNode]) -> int:
    """Return the length in edges of the longest path whose values are sorted.

    The input is a binary search tree with distinct values. The path joins any
    two nodes, and its values must rise all the way from one end to the other.
    Return 0 for a single node and for an empty tree (None).
    """
    if root is None:
        return 0
    order = [root]
    for node in order:
        if node.left is not None:
            order.append(node.left)
        if node.right is not None:
            order.append(node.right)

    # falling[id(node)] counts the steps to ever smaller values below node, and
    # rising[id(node)] counts the steps to ever larger values. In a search tree
    # these are runs of left steps and runs of right steps.
    falling: dict[int, int] = {}
    rising: dict[int, int] = {}
    best = 0
    for node in reversed(order):
        down = 1 + falling[id(node.left)] if node.left is not None else 0
        up = 1 + rising[id(node.right)] if node.right is not None else 0
        # Values rise from the bottom of the left run, through node, to the
        # bottom of the right run.
        best = max(best, down + up)
        falling[id(node)] = down
        rising[id(node)] = up
    return best


def _is_int(value: object) -> bool:
    # bool is a subclass of int, so it needs its own test.
    return isinstance(value, int) and not isinstance(value, bool)


def _build_neighbors(edges: Sequence[Sequence[int]]) -> list[list[int]]:
    """Return adjacency lists after checking every label."""
    n = len(edges) + 1
    neighbors: list[list[int]] = [[] for _ in range(n)]
    for edge in edges:
        if len(edge) != 2:
            raise ValueError(f"an edge needs two labels, got {edge!r}")
        u, v = edge
        for label in (u, v):
            if not _is_int(label) or not 0 <= label < n:
                raise ValueError(f"label {label!r} is not an integer in 0..{n - 1}")
        neighbors[u].append(v)
        neighbors[v].append(u)
    return neighbors


def _breadth_first(neighbors: list[list[int]], start: int) -> tuple[list[int], list[int]]:
    """Return the visit order from start and the parent of each node.

    The last node in the order is a farthest node from start. The parent of
    start is start itself. Raise ValueError if some node is not reachable.
    A list of n - 1 edges that connects n nodes is a tree, so this one check
    also rejects self-loops, repeated edges and cycles.
    """
    unseen = -1
    parent = [unseen] * len(neighbors)
    parent[start] = start
    order: list[int] = []
    queue = deque([start])
    while queue:
        node = queue.popleft()
        order.append(node)
        for other in neighbors[node]:
            if parent[other] == unseen:
                parent[other] = node
                queue.append(other)
    if len(order) != len(neighbors):
        raise ValueError("the edges do not form one tree")
    return order, parent


def longest_path_edges(edges: Sequence[Sequence[int]]) -> int:
    """Return the length in edges of the longest path of an undirected tree.

    The tree has n = len(edges) + 1 nodes, labeled 0 to n - 1, and each edge is
    a pair of labels. An empty list is a single node and gives 0. Raise
    ValueError for a bad label or for edges that do not form one tree.
    """
    order, parent = _breadth_first(_build_neighbors(edges), 0)
    down = [0] * len(order)  # edges on the longest finished chain below a node
    best = 0
    for node in reversed(order[1:]):  # children come before their parents
        above = parent[node]
        chain = down[node] + 1
        # Join this chain to the best earlier chain of the same parent.
        best = max(best, down[above] + chain)
        down[above] = max(down[above], chain)
    return best


def longest_path_nodes(edges: Sequence[Sequence[int]]) -> list[int]:
    """Return the labels along one longest path, in order from end to end.

    The input rules are those of longest_path_edges. Any longest path is
    allowed, in either direction. An empty list of edges gives [0].
    """
    neighbors = _build_neighbors(edges)
    one_end = _breadth_first(neighbors, 0)[0][-1]
    order, parent = _breadth_first(neighbors, one_end)
    node = order[-1]
    path = [node]
    while node != one_end:
        node = parent[node]
        path.append(node)
    return path


def longest_weighted_path(edges: Sequence[Sequence[int]]) -> int:
    """Return the largest sum of edge weights over all paths of a tree.

    Each edge is (u, v, weight) with an integer weight of any sign. A path may
    be a single node, which has length 0, so the result is never negative. The
    label rules are those of longest_path_edges. Raise ValueError for a weight
    that is not an integer.
    """
    pairs: list[tuple[int, int]] = []
    for edge in edges:
        if len(edge) != 3:
            raise ValueError(f"an edge needs two labels and a weight, got {edge!r}")
        u, v, weight = edge
        if not _is_int(weight):
            raise ValueError(f"weight {weight!r} is not an integer")
        pairs.append((u, v))

    order, parent = _breadth_first(_build_neighbors(pairs), 0)

    # Store each weight at the child end of its edge.
    weight_up = [0] * len(order)
    for u, v, weight in edges:
        child = v if parent[v] == u else u
        weight_up[child] = weight

    down = [0] * len(order)  # 0 means that the chain stops at the node
    best = 0
    for node in reversed(order[1:]):
        above = parent[node]
        chain = down[node] + weight_up[node]
        best = max(best, down[above] + chain)
        down[above] = max(down[above], chain)
    return best
