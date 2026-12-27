"""Longest path of equal values in a tree, in binary and edge-list form."""
from __future__ import annotations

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


def _parents_first(root: Optional[TreeNode]) -> list[TreeNode]:
    """Return all nodes, with every parent before its children."""
    order = [] if root is None else [root]
    for node in order:  # the list grows while we read it
        if node.left is not None:
            order.append(node.left)
        if node.right is not None:
            order.append(node.right)
    return order


def _arm(node: TreeNode, child: Optional[TreeNode], down: dict[int, int]) -> int:
    """Return the links on the longest matching chain from node through child."""
    if child is None or child.val != node.val:
        return 0
    return 1 + down[id(child)]


def longest_same_value_path(root: Optional[TreeNode]) -> int:
    """Return the number of links on the longest path whose nodes all match.

    Every node on the path must hold the same value. The path may bend, and it
    need not pass through the root. Return 0 for a single node and for an empty
    tree (None).
    """
    # down[id(node)] is the number of links on the longest matching chain that
    # starts at node and only goes down.
    down: dict[int, int] = {}
    best = 0
    for node in reversed(_parents_first(root)):  # children before parents
        left = _arm(node, node.left, down)
        right = _arm(node, node.right, down)
        best = max(best, left + right)       # the path that bends at this node
        down[id(node)] = max(left, right)    # a parent can extend one side only
    return best


def longest_same_value_nodes(root: Optional[TreeNode]) -> list[TreeNode]:
    """Return the nodes along one longest path whose nodes all match.

    The nodes are in order from one end of the path to the other. Any longest
    path is allowed, in either direction. Return an empty list for an empty
    tree (None).
    """
    if root is None:
        return []
    down: dict[int, int] = {}
    best, top = -1, root
    for node in reversed(_parents_first(root)):
        left = _arm(node, node.left, down)
        right = _arm(node, node.right, down)
        if left + right > best:
            best, top = left + right, node
        down[id(node)] = max(left, right)

    def chain(node: TreeNode, child: Optional[TreeNode]) -> list[TreeNode]:
        """Return the longest matching chain below node that enters child."""
        nodes: list[TreeNode] = []
        while child is not None and child.val == node.val:
            nodes.append(child)
            node = child
            go_left = _arm(node, node.left, down) >= _arm(node, node.right, down)
            child = node.left if go_left else node.right
        return nodes

    return chain(top, top.left)[::-1] + [top] + chain(top, top.right)


def longest_same_value_descent(root: Optional[TreeNode]) -> int:
    """Return the number of links on the longest matching downward path.

    The path starts at any node and moves only from parent to child, and all of
    its nodes hold the same value. Return 0 for a single node and for an empty
    tree (None).
    """
    # A top-down pass is enough here, because the path never bends.
    best = 0
    run: dict[int, int] = {} if root is None else {id(root): 0}
    for node in _parents_first(root):
        length = run[id(node)]  # links on the matching run that ends at node
        best = max(best, length)
        for child in (node.left, node.right):
            if child is not None:
                run[id(child)] = length + 1 if child.val == node.val else 0
    return best


def longest_same_value_edges(values: Sequence[int],
                             edges: Sequence[Sequence[int]]) -> int:
    """Return the number of links on the longest matching path of a tree.

    Node i holds values[i], and each edge is a pair of labels from 0 to
    len(values) - 1. Every node on the path must hold the same value. Return 0
    when there are no nodes and no edges. Raise ValueError for a bad label or
    for edges that do not form one tree over all nodes.
    """
    n = len(values)
    if len(edges) != max(0, n - 1):
        raise ValueError(f"{n} nodes need {max(0, n - 1)} edges, got {len(edges)}")
    if n == 0:
        return 0

    neighbors: list[list[int]] = [[] for _ in range(n)]
    for edge in edges:
        if len(edge) != 2:
            raise ValueError(f"an edge needs two labels, got {edge!r}")
        for label in edge:
            # bool is a subclass of int, so it needs its own test.
            if (not isinstance(label, int) or isinstance(label, bool)
                    or not 0 <= label < n):
                raise ValueError(f"label {label!r} is not an integer in 0..{n - 1}")
        u, v = edge
        neighbors[u].append(v)
        neighbors[v].append(u)

    # List parents before children, starting at node 0.
    parent = [-1] * n
    parent[0] = 0
    order = [0]
    for node in order:
        for other in neighbors[node]:
            if parent[other] == -1:
                parent[other] = node
                order.append(other)
    # n - 1 edges that connect n nodes form a tree, so this one check also
    # rejects self-loops, repeated edges and cycles.
    if len(order) != n:
        raise ValueError("the edges do not form one tree")

    down = [0] * n  # links on the longest matching chain found so far below i
    best = 0
    for node in reversed(order[1:]):
        above = parent[node]
        if values[node] != values[above]:
            continue
        chain = down[node] + 1
        # Join this chain to the best earlier chain of the same parent.
        best = max(best, down[above] + chain)
        down[above] = max(down[above], chain)
    return best
