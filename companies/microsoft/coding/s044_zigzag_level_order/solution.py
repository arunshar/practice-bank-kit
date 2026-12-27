"""Zigzag level order of a tree."""

from __future__ import annotations

from collections import deque
from typing import Iterator, Optional, Sequence


class TreeNode:
    """One binary tree node with a value and two optional children."""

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


class NaryNode:
    """One tree node with a value and an ordered list of children."""

    __slots__ = ("val", "children")

    def __init__(self, val: int, children: Optional[list[NaryNode]] = None) -> None:
        self.val = val
        self.children = [] if children is None else children


def zigzag_level_order(root: Optional[TreeNode]) -> list[list[int]]:
    """Return one list of values per level, from the top level to the bottom one.

    The root level reads left to right, and the direction changes at each level.
    Return an empty list for an empty tree.
    """
    result: list[list[int]] = []
    # The queue stays in left-to-right order. Only the output changes direction.
    queue: deque[TreeNode] = deque() if root is None else deque([root])
    left_to_right = True
    while queue:
        values: deque[int] = deque()
        # len(queue) is read once here, before the children of this level join.
        for _ in range(len(queue)):
            node = queue.popleft()
            if left_to_right:
                values.append(node.val)
            else:
                values.appendleft(node.val)
            if node.left is not None:
                queue.append(node.left)
            if node.right is not None:
                queue.append(node.right)
        result.append(list(values))
        left_to_right = not left_to_right
    return result


def zigzag_level_order_alternate(root: Optional[TreeNode]) -> list[list[int]]:
    """Return the same result as zigzag_level_order, for the source's follow-up.

    Return an empty list for an empty tree.
    """
    result: list[list[int]] = []
    current = [] if root is None else [root]
    following: list[TreeNode] = []
    left_to_right = True
    while current:
        values: list[int] = []
        while current:
            node = current.pop()
            values.append(node.val)
            # The child pushed last is read first on the next level.
            if left_to_right:
                children = (node.left, node.right)
            else:
                children = (node.right, node.left)
            following.extend(child for child in children if child is not None)
        result.append(values)
        # `current` is empty now, so it becomes the next level's collector.
        current, following = following, current
        left_to_right = not left_to_right
    return result


def zigzag_from_array(values: Sequence[Optional[int]]) -> list[list[int]]:
    """Return the zigzag level order of a tree given as a compact level-order array.

    None marks a missing node, and only real nodes take two child entries.
    Raise ValueError if a real value has no parent.
    """
    return zigzag_level_order(_build_tree(values))


def zigzag_values(root: Optional[TreeNode]) -> Iterator[int]:
    """Return an iterator over the values in zigzag level order, without grouping."""
    # Popping from the end of `current` gives this level in its reading order.
    current = [] if root is None else [root]
    left_to_right = True
    while current:
        following: list[TreeNode] = []
        while current:
            node = current.pop()
            yield node.val
            # The child pushed last is read first, so push the near side first.
            if left_to_right:
                children = (node.left, node.right)
            else:
                children = (node.right, node.left)
            following.extend(child for child in children if child is not None)
        current = following
        left_to_right = not left_to_right


def zigzag_level_order_nary(root: Optional[NaryNode]) -> list[list[int]]:
    """Return the zigzag level order of a tree with any number of children per node.

    Return an empty list for an empty tree. Raise ValueError if a child is None.
    """
    result: list[list[int]] = []
    row = [] if root is None else [root]
    left_to_right = True
    while row:
        values = [node.val for node in row]
        if not left_to_right:
            values.reverse()
        result.append(values)
        row = [child for node in row for child in node.children]
        if any(child is None for child in row):
            raise ValueError("a child list must hold only nodes")
        left_to_right = not left_to_right
    return result


def _build_tree(values: Sequence[Optional[int]]) -> Optional[TreeNode]:
    """Build a tree from a compact level-order array and return its root."""
    nodes = [None if value is None else TreeNode(value) for value in values]
    # Entry 0 is the root. Each real node then owns the next two entries.
    next_child = 1
    for index, node in enumerate(nodes):
        if node is None:
            continue
        if index >= next_child:
            raise ValueError(f"the value at index {index} has no parent")
        if next_child < len(nodes):
            node.left = nodes[next_child]
        if next_child + 1 < len(nodes):
            node.right = nodes[next_child + 1]
        next_child += 2
    return nodes[0] if nodes else None
