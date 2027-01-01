"""Binary tree values, listed column by column.

vertical_order answers the main question. The other functions give a second
method and the variant with left-to-right ties.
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

    def visit(node: Optional[TreeNode], column: int, row: int) -> None:
        if node is None:
            return
        cells.append((column, row, node.val))
        visit(node.left, column - 1, row + 1)
        visit(node.right, column + 1, row + 1)

    visit(root, 0, 0)
    columns: dict[int, list[int]] = {}
    for column, _, value in sorted(cells):
        columns.setdefault(column, []).append(value)
    return _left_to_right(columns)


def vertical_order_second_method(root: Optional[TreeNode]) -> list[list[int]]:
    """Return the same answer as vertical_order, one row at a time."""
    columns: dict[int, list[int]] = {}
    level = [(root, 0)] if root else []
    while level:
        next_level = []
        for node, column in level:
            columns.setdefault(column, []).append(node.val)
            if node.left:
                next_level.append((node.left, column - 1))
            if node.right:
                next_level.append((node.right, column + 1))
        # Put the values that this row added into the right order.
        for column in {column for _, column in level}:
            columns[column].sort()
        level = next_level
    return _left_to_right(columns)


def vertical_order_by_position(root: Optional[TreeNode]) -> list[list[int]]:
    """Return the columns when ties keep the left-to-right order of their row."""
    cells: list[tuple[int, int, int]] = []  # (column, row, value)
    stack = [(root, 0, 0)] if root else []
    while stack:
        node, column, row = stack.pop()
        cells.append((column, row, node.val))
        if node.left:
            stack.append((node.left, column - 1, row + 1))
        if node.right:
            stack.append((node.right, column + 1, row + 1))
    # Python's sort is stable, so nodes in one cell keep the order of the walk.
    cells.sort(key=lambda cell: (cell[0], cell[1]))
    columns: dict[int, list[int]] = {}
    for column, _, value in cells:
        columns.setdefault(column, []).append(value)
    return _left_to_right(columns)


def _left_to_right(columns: dict[int, list[int]]) -> list[list[int]]:
    """List the columns from the smallest number to the largest."""
    if not columns:
        return []
    # An edge moves by one column, so no number between the two ends is missing.
    return [columns[c] for c in range(min(columns), max(columns) + 1)]
