"""Vertical order traversal of a binary tree."""

from __future__ import annotations

from collections import defaultdict, deque
from typing import Optional, Sequence


class TreeNode:
    """One tree node with a value and two optional children."""

    __slots__ = ("val", "left", "right")

    def __init__(
        self,
        val: int,
        left: Optional[TreeNode] = None,
        right: Optional[TreeNode] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right


def vertical_order(root: Optional[TreeNode]) -> list[list[int]]:
    """Return the node values grouped by column, from leftmost to rightmost.

    Inside a column, higher rows come first. Nodes that share a row and a
    column are ordered from left to right. An empty tree gives an empty list.
    """
    if root is None:
        return []
    columns: defaultdict[int, list[int]] = defaultdict(list)
    lowest = highest = 0
    queue = deque([(root, 0)])
    while queue:
        node, col = queue.popleft()
        # Nodes leave the queue row by row and left to right inside a row,
        # so a plain append already gives the required order.
        columns[col].append(node.val)
        lowest = min(lowest, col)
        highest = max(highest, col)
        if node.left is not None:
            queue.append((node.left, col - 1))
        if node.right is not None:
            queue.append((node.right, col + 1))
    # Every column between the two ends holds a node, so no sort is needed.
    return [columns[col] for col in range(lowest, highest + 1)]


def vertical_order_by_value(root: Optional[TreeNode]) -> list[list[int]]:
    """Return the columns as vertical_order does, but with ties ordered by value.

    Nodes that share a row and a column are listed with the smaller value first.
    """
    if root is None:
        return []
    columns: defaultdict[int, list[int]] = defaultdict(list)
    level = [(root, 0)]
    while level:
        # After this sort, nodes of this row reach each column in value order.
        level.sort(key=lambda entry: entry[0].val)
        next_level: list[tuple[TreeNode, int]] = []
        for node, col in level:
            columns[col].append(node.val)
            if node.left is not None:
                next_level.append((node.left, col - 1))
            if node.right is not None:
                next_level.append((node.right, col + 1))
        level = next_level
    return [columns[col] for col in range(min(columns), max(columns) + 1)]


def top_view(root: Optional[TreeNode]) -> list[int]:
    """Return the first value of each column, from leftmost to rightmost.

    The first value is the one that vertical_order lists first in that column.
    """
    if root is None:
        return []
    first: dict[int, int] = {}
    queue = deque([(root, 0)])
    while queue:
        node, col = queue.popleft()
        # Later nodes of the same column are lower, or further right in a tie.
        first.setdefault(col, node.val)
        if node.left is not None:
            queue.append((node.left, col - 1))
        if node.right is not None:
            queue.append((node.right, col + 1))
    return [first[col] for col in range(min(first), max(first) + 1)]


def build_tree(values: Sequence[Optional[int]]) -> Optional[TreeNode]:
    """Build a tree from a compact level-order array and return its root.

    None marks a missing node, and only real nodes own two child entries.
    Return None for an empty tree. Raise ValueError if a value has no parent.
    """
    nodes = [None if value is None else TreeNode(value) for value in values]
    # The entry at next_child is the next one that no parent has claimed yet.
    next_child = 1
    for index, node in enumerate(nodes):
        if node is None:
            continue
        if index >= next_child:
            raise ValueError("a value has no parent")
        if next_child < len(nodes):
            node.left = nodes[next_child]
        if next_child + 1 < len(nodes):
            node.right = nodes[next_child + 1]
        next_child += 2
    return nodes[0] if nodes else None


def vertical_order_from_array(
    values: Sequence[Optional[int]],
) -> list[list[int]]:
    """Return vertical_order for the tree that a level-order array describes.

    Raise ValueError if the array holds a value that has no parent.
    """
    return vertical_order(build_tree(values))
