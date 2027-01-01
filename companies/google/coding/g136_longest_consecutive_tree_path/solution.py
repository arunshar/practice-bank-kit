"""g136: longest tree path whose values rise by one, downward or in any direction."""

from __future__ import annotations

from collections.abc import Sequence


class TreeNode:
    """A binary tree node with a value and two optional children."""

    def __init__(self, val: int, left: TreeNode | None = None,
                 right: TreeNode | None = None) -> None:
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        return f"TreeNode({self.val})"


def longest_rising_path(root: TreeNode | None) -> int:
    """Return the number of nodes on the longest downward path that rises by one.

    Each next node is a child of the node before it and holds its value plus 1.
    A single node counts as 1, and an empty tree (None) gives 0.
    """
    best = 0
    # Each item is a node and the length of the rising run that ends there.
    pending = [] if root is None else [(root, 1)]
    while pending:
        node, run = pending.pop()
        best = max(best, run)
        for child in (node.left, node.right):
            if child is not None:
                pending.append((child, run + 1 if child.val == node.val + 1 else 1))
    return best


def _parents_first(root: TreeNode | None) -> list[TreeNode]:
    """Return all nodes, with every parent before its children."""
    order = [] if root is None else [root]
    for node in order:  # the list grows while we read it
        if node.left is not None:
            order.append(node.left)
        if node.right is not None:
            order.append(node.right)
    return order


def _arms(root: TreeNode | None) -> list[tuple[TreeNode, int, int]]:
    """Return (node, up, down) for every node, children before parents.

    Both numbers count nodes on a chain that starts at the node and only goes to
    descendants. The values rise by 1 per step for up, and fall by 1 for down.
    """
    lengths: dict[int, tuple[int, int]] = {}  # keyed by id(node), since values repeat
    result = []
    for node in reversed(_parents_first(root)):
        up = down = 1
        for child in (node.left, node.right):
            if child is None:
                continue
            child_up, child_down = lengths[id(child)]
            if child.val == node.val + 1:
                up = max(up, child_up + 1)
            elif child.val == node.val - 1:
                down = max(down, child_down + 1)
        lengths[id(node)] = (up, down)
        result.append((node, up, down))
    return result


def longest_path_any_direction(root: TreeNode | None) -> int:
    """Return the number of nodes on the longest path whose values rise by one.

    The path follows links between parents and children in any direction, and it
    may pass through a node from one branch into the other. Read from one of its
    ends, each value is the previous value plus 1. A single node counts as 1, and
    an empty tree (None) gives 0.
    """
    # The node itself is part of both arms, so it is counted once too often.
    return max((up + down - 1 for _, up, down in _arms(root)), default=0)


def longest_path_nodes(root: TreeNode | None) -> list[TreeNode]:
    """Return the nodes of one longest path in any direction, smallest value first.

    Any one of the longest paths is allowed. An empty tree (None) gives [].
    """
    arms = _arms(root)
    if not arms:
        return []
    lengths = {id(node): (up, down) for node, up, down in arms}
    top = max(arms, key=lambda item: item[1] + item[2])[0]

    def follow(side: int, step: int) -> list[TreeNode]:
        """Walk down from top along its longest arm on one side."""
        node, nodes = top, []
        for left_over in range(lengths[id(top)][side] - 1, 0, -1):
            node = next(child for child in (node.left, node.right)
                        if child is not None and child.val == node.val + step
                        and lengths[id(child)][side] == left_over)
            nodes.append(node)
        return nodes

    return follow(1, -1)[::-1] + [top] + follow(0, 1)


def longest_path_in_graph(values: Sequence[int], edges: Sequence[tuple[int, int]]) -> int:
    """Return the number of nodes on the longest path whose values rise by one.

    Node i holds values[i], and each edge links two nodes in both directions.
    The edges may form any graph. Return 0 when there are no nodes. Raise
    ValueError for an edge that is not a pair of labels from 0 to
    len(values) - 1.
    """
    n = len(values)
    higher: list[list[int]] = [[] for _ in range(n)]  # neighbors with value + 1
    waiting = [0] * n  # unfinished neighbors with value - 1
    for edge in edges:
        if len(edge) != 2:
            raise ValueError(f"an edge needs two labels, got {edge!r}")
        for label in edge:
            # bool is a subclass of int, so it needs its own test.
            if isinstance(label, bool) or not isinstance(label, int) or not 0 <= label < n:
                raise ValueError(f"{label!r} is not a label from 0 to {n - 1}")
        u, v = edge
        if values[u] == values[v] + 1:
            u, v = v, u
        if values[v] == values[u] + 1:
            higher[u].append(v)
            waiting[v] += 1

    run = [1] * n  # the longest rising path that ends at each node
    ready = [node for node in range(n) if waiting[node] == 0]
    for node in ready:  # the list grows while we read it
        for other in higher[node]:
            run[other] = max(run[other], run[node] + 1)
            waiting[other] -= 1
            if waiting[other] == 0:
                ready.append(other)
    return max(run, default=0)
