"""b085: vertical order traversal of a binary tree, and its close variants.

The root is in column 0. A left child is one column to the left of its parent, and a right
child is one column to the right. The answer lists the columns from left to right.

No function here uses recursion, so a very deep tree does not hit Python's recursion limit
(1000 frames by default).
"""
from __future__ import annotations

from collections import deque
from collections.abc import Iterator, Sequence
from typing import Optional, TypeVar

T = TypeVar("T")


class TreeNode:
    """A binary tree node with an integer value."""

    def __init__(self, val: int = 0, left: Optional["TreeNode"] = None,
                 right: Optional["TreeNode"] = None):
        self.val = val
        self.left = left
        self.right = right


def build_tree(values: Sequence[Optional[int]]) -> Optional[TreeNode]:
    """Warm-up: build a tree from level-order values, where None marks a missing child.

    Missing nodes have no entries for their own children. Raises ValueError when a value
    has no parent to hang from.
    """
    if not values or values[0] is None:
        if any(value is not None for value in values):
            raise ValueError("a tree without a root cannot hold other values")
        return None
    root = TreeNode(values[0])
    waiting = deque([root])  # nodes whose children have not been read yet
    position = 1
    while position < len(values):
        if not waiting:
            if any(value is not None for value in values[position:]):
                raise ValueError("a value has no parent")
            break
        parent = waiting.popleft()
        if values[position] is not None:
            parent.left = TreeNode(values[position])
            waiting.append(parent.left)
        position += 1
        if position < len(values) and values[position] is not None:
            parent.right = TreeNode(values[position])
            waiting.append(parent.right)
        position += 1
    return root


def vertical_order(root: Optional[TreeNode]) -> list[list[int]]:
    """Base problem: columns left to right, each one top to bottom, then left to right."""
    if root is None:
        return []
    columns: dict[int, list[int]] = {}
    leftmost = rightmost = 0
    queue = deque([(root, 0)])
    while queue:
        node, column = queue.popleft()
        # The queue visits rows from the top and each row from the left, so appending
        # already puts the values of every column in the required order.
        columns.setdefault(column, []).append(node.val)
        leftmost = min(leftmost, column)
        rightmost = max(rightmost, column)
        if node.left is not None:
            queue.append((node.left, column - 1))
        if node.right is not None:
            queue.append((node.right, column + 1))
    # No column in this range is empty, because each edge moves by exactly one column.
    return [columns[column] for column in range(leftmost, rightmost + 1)]


def _cells_in_level_order(root: Optional[TreeNode]) -> Iterator[tuple[int, int, int]]:
    """Yield (row, column, value), row by row from the top and left to right in a row."""
    if root is None:
        return
    queue = deque([(root, 0, 0)])
    while queue:
        node, row, column = queue.popleft()
        yield row, column, node.val
        if node.left is not None:
            queue.append((node.left, row + 1, column - 1))
        if node.right is not None:
            queue.append((node.right, row + 1, column + 1))


def _left_to_right(columns: dict[int, T]) -> list[T]:
    """List the dictionary entries from the smallest column number to the largest."""
    if not columns:
        return []
    return [columns[column] for column in range(min(columns), max(columns) + 1)]


def vertical_order_by_value(root: Optional[TreeNode]) -> list[list[int]]:
    """Variant 1: nodes that share a row and a column are listed by increasing value."""
    columns: dict[int, list[tuple[int, int]]] = {}
    for row, column, value in _cells_in_level_order(root):
        columns.setdefault(column, []).append((row, value))
    # A tuple sort compares the row first, and it uses the value only inside one row.
    return [[value for _, value in sorted(cells)] for cells in _left_to_right(columns)]


def top_view(root: Optional[TreeNode]) -> list[int]:
    """Variant 2A: the first value of each column in the base order."""
    first: dict[int, int] = {}
    for _, column, value in _cells_in_level_order(root):
        first.setdefault(column, value)
    return _left_to_right(first)


def bottom_view(root: Optional[TreeNode]) -> list[int]:
    """Variant 2B: the last value of each column in the base order."""
    last: dict[int, int] = {}
    for _, column, value in _cells_in_level_order(root):
        last[column] = value
    return _left_to_right(last)


def column_sums(root: Optional[TreeNode]) -> list[int]:
    """Variant 3: the sum of each column. The visiting order does not matter here."""
    totals: dict[int, int] = {}
    stack = [(root, 0)] if root is not None else []
    while stack:
        node, column = stack.pop()
        totals[column] = totals.get(column, 0) + node.val
        if node.left is not None:
            stack.append((node.left, column - 1))
        if node.right is not None:
            stack.append((node.right, column + 1))
    return _left_to_right(totals)


def vertical_order_dfs(root: Optional[TreeNode]) -> list[list[int]]:
    """Variant 4: the base answer from a depth-first walk."""
    columns: dict[int, list[tuple[int, int]]] = {}
    stack = [(root, 0, 0)] if root is not None else []
    while stack:
        node, row, column = stack.pop()
        columns.setdefault(column, []).append((row, node.val))
        # The right child goes on the stack first, so the left subtree is visited first.
        if node.right is not None:
            stack.append((node.right, row + 1, column + 1))
        if node.left is not None:
            stack.append((node.left, row + 1, column - 1))
    # Preorder meets the nodes of one row from left to right. The sort is stable and looks
    # only at the row, so it keeps that order for nodes in the same cell.
    return [[value for _, value in sorted(cells, key=lambda cell: cell[0])]
            for cells in _left_to_right(columns)]
