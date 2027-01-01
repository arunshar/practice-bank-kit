"""u105: longest path of consecutive values in a binary tree, with three variants."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional


class TreeNode:
    """A binary tree node with a value and two optional children."""

    def __init__(self, val: int, left: Optional[TreeNode] = None,
                 right: Optional[TreeNode] = None) -> None:
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        return f"TreeNode({self.val})"


def _children(node: TreeNode) -> list[TreeNode]:
    return [child for child in (node.left, node.right) if child is not None]


def _runs(root: TreeNode) -> tuple[list[TreeNode], dict[int, int], dict[int, int]]:
    """Return the nodes, parents first, and two run lengths for each node.

    up[id(node)] counts the nodes on the longest downward path from node whose
    values rise by 1 at each step. down does the same for values that fall by 1.
    """
    order = [root]
    for node in order:  # the list grows while we read it
        order.extend(_children(node))
    up: dict[int, int] = {}
    down: dict[int, int] = {}
    for node in reversed(order):  # both children are finished before the parent
        rising = falling = 1
        for child in _children(node):
            if child.val == node.val + 1:
                rising = max(rising, 1 + up[id(child)])
            elif child.val == node.val - 1:
                falling = max(falling, 1 + down[id(child)])
        up[id(node)], down[id(node)] = rising, falling
    return order, up, down


def longest_consecutive(root: Optional[TreeNode]) -> int:
    """Return the number of nodes on the longest consecutive path.

    The values go up by 1 at every step or down by 1 at every step, and the path
    may pass through a parent. Return 0 for an empty tree (None).
    """
    if root is None:
        return 0
    order, up, down = _runs(root)
    # The falling side, read upward, joins the rising side at the node.
    return max(up[id(node)] + down[id(node)] - 1 for node in order)


def longest_downward_increasing(root: Optional[TreeNode]) -> int:
    """Return the most nodes on a parent-to-child path that rises by 1 each step.

    Return 0 for an empty tree (None).
    """
    if root is None:
        return 0
    return max(_runs(root)[1].values())


def longest_consecutive_nodes(root: Optional[TreeNode]) -> list[TreeNode]:
    """Return the nodes of one longest consecutive path, smallest value first.

    Return an empty list for an empty tree (None).
    """
    if root is None:
        return []
    order, up, down = _runs(root)
    middle = max(order, key=lambda node: up[id(node)] + down[id(node)])

    def follow(step: int, length: dict[int, int]) -> list[TreeNode]:
        """List the nodes below middle on its longest run with this step."""
        node, path = middle, []
        while length[id(node)] > 1:
            node = next(child for child in _children(node)
                        if child.val == node.val + step
                        and length[id(child)] == length[id(node)] - 1)
            path.append(node)
        return path

    return follow(-1, down)[::-1] + [middle] + follow(1, up)


def _is_int(value: object) -> bool:
    # bool is a subclass of int, so it needs its own test.
    return isinstance(value, int) and not isinstance(value, bool)


def longest_consecutive_in_graph(
    values: Sequence[int], edges: Sequence[Sequence[int]]
) -> int:
    """Return the number of nodes on the longest consecutive path of a graph.

    Node i holds values[i], and each edge is an undirected pair of node numbers.
    Return 0 when there are no nodes. Raise ValueError for a value or a node
    number that is not an integer, for an unknown node number, or for an entry
    that is not a pair.
    """
    n = len(values)
    if not all(_is_int(value) for value in values):
        raise ValueError("every value must be an integer")
    lower: list[list[int]] = [[] for _ in range(n)]  # neighbors that are 1 smaller
    for edge in edges:
        if not isinstance(edge, (list, tuple)) or len(edge) != 2:
            raise ValueError(f"an edge needs two node numbers, got {edge!r}")
        for node in edge:
            if not _is_int(node) or not 0 <= node < n:
                raise ValueError(f"unknown node number {node!r}")
        u, v = edge
        if values[u] == values[v] + 1:
            lower[u].append(v)
        elif values[v] == values[u] + 1:
            lower[v].append(u)
    # best[i] counts the nodes on the longest rising path that ends at i.
    best = [1] * n
    for node in sorted(range(n), key=lambda i: values[i]):
        for other in lower[node]:
            best[node] = max(best[node], best[other] + 1)
    return max(best, default=0)
