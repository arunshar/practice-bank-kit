"""u137: the values of a binary tree, listed column by column.

Every walk uses a loop, so a deep tree does not hit Python's recursion limit.
"""
from __future__ import annotations

from collections import deque
from typing import Optional, Sequence


class TreeNode:
    """A binary tree node with an integer value and two optional children."""

    def __init__(self, val: int, left: Optional[TreeNode] = None,
                 right: Optional[TreeNode] = None) -> None:
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        # Show one value only, so that printing a deep tree never recurses.
        return f"TreeNode({self.val})"


def _make_node(value: object) -> TreeNode:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"node value must be an integer, got {value!r}")
    return TreeNode(value)


def build_tree(values: Sequence[Optional[int]]) -> Optional[TreeNode]:
    """Return the root node that a level-by-level list of values describes.

    None marks a missing child. Raise ValueError for a value with no parent or a
    value that is not an integer.
    """
    root = None
    if values and values[0] is not None:
        root = _make_node(values[0])
    parents = deque([root] if root else [])
    i = 1
    while parents and i < len(values):
        parent = parents.popleft()
        if values[i] is not None:
            parent.left = _make_node(values[i])
            parents.append(parent.left)
        i += 1
        if i < len(values):
            if values[i] is not None:
                parent.right = _make_node(values[i])
                parents.append(parent.right)
            i += 1
    # No node is left to own these entries, so only None is acceptable.
    for j in range(i, len(values)):
        if values[j] is not None:
            raise ValueError(f"entry {j} has no parent: {values[j]!r}")
    return root


def vertical_order(root: Optional[TreeNode]) -> list[list[int]]:
    """Return one list of node values per column, leftmost column first.

    A column goes from the top row to the bottom row. Nodes that share a row
    and a column are ordered by value, smallest first.
    """
    cells: list[tuple[int, int, int]] = []  # (column, row, value)
    stack = [(root, 0, 0)] if root else []
    while stack:
        node, column, row = stack.pop()
        cells.append((column, row, node.val))
        if node.left:
            stack.append((node.left, column - 1, row + 1))
        if node.right:
            stack.append((node.right, column + 1, row + 1))
    cells.sort()

    columns: list[list[int]] = []
    previous = None
    for column, _, value in cells:
        if column != previous:
            columns.append([])
            previous = column
        columns[-1].append(value)
    return columns


def vertical_order_second_method(root: Optional[TreeNode]) -> list[list[int]]:
    """Return the same answer as vertical_order by a different method."""
    columns: dict[int, list[int]] = {}
    level = [(root, 0)] if root else []
    while level:
        row_cells: dict[int, list[int]] = {}
        next_level = []
        for node, column in level:
            row_cells.setdefault(column, []).append(node.val)
            if node.left:
                next_level.append((node.left, column - 1))
            if node.right:
                next_level.append((node.right, column + 1))
        for column, values in row_cells.items():
            values.sort()  # only values in the same row and column are compared
            columns.setdefault(column, []).extend(values)
        level = next_level
    return _left_to_right(columns)


def vertical_order_by_position(root: Optional[TreeNode]) -> list[list[int]]:
    """Variant 1: Return one list of node values per column, leftmost column first.

    Nodes that share a row and a column keep the left-to-right order that they
    have in their row. Values are never compared.
    """
    columns: dict[int, list[int]] = {}
    queue = deque([(root, 0)] if root else [])
    while queue:
        node, column = queue.popleft()
        # Nodes arrive row by row and left to right, which is the output order.
        columns.setdefault(column, []).append(node.val)
        if node.left:
            queue.append((node.left, column - 1))
        if node.right:
            queue.append((node.right, column + 1))
    return _left_to_right(columns)


def _left_to_right(columns: dict[int, list[int]]) -> list[list[int]]:
    """List the columns from the smallest number to the largest."""
    if not columns:
        return []
    # An edge moves by one column, so no number between the two ends is missing.
    return [columns[c] for c in range(min(columns), max(columns) + 1)]
