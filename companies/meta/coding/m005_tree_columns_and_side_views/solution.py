"""Reference solution: binary tree vertical order and side views.

Every traversal is iterative, because a chain of 10^4 nodes would pass Python's
default recursion limit of 1000.
"""
from __future__ import annotations

from collections import defaultdict, deque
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
    # No node is left to own these entries, so only nulls are acceptable.
    for j in range(i, len(values)):
        if values[j] is not None:
            raise ValueError(f"entry {j} has no parent: {values[j]!r}")
    return root


def vertical_order(root: Optional[TreeNode]) -> list[list[int]]:
    """Return one list of node values per column, leftmost column first."""
    if root is None:
        return []
    columns: defaultdict[int, list[int]] = defaultdict(list)
    low = high = 0
    queue = deque([(root, 0)])
    while queue:
        node, col = queue.popleft()
        # BFS reaches nodes row by row and left to right, so append order is output order.
        columns[col].append(node.val)
        low = min(low, col)
        high = max(high, col)
        if node.left:
            queue.append((node.left, col - 1))
        if node.right:
            queue.append((node.right, col + 1))
    # A path moves one column per step, so no column between low and high is empty.
    return [columns[col] for col in range(low, high + 1)]


def vertical_order_second_method(root: Optional[TreeNode]) -> list[list[int]]:
    """Return the same answer as vertical_order by a different method."""
    if root is None:
        return []
    # DFS does not visit rows in order, so store each row and replay the rows later.
    rows: list[list[tuple[int, int]]] = []
    low = high = 0
    stack = [(root, 0, 0)]
    while stack:
        node, row, col = stack.pop()
        if row == len(rows):
            rows.append([])
        rows[row].append((col, node.val))
        low = min(low, col)
        high = max(high, col)
        # Push right first, so the left child is popped first.
        if node.right:
            stack.append((node.right, row + 1, col + 1))
        if node.left:
            stack.append((node.left, row + 1, col - 1))
    columns: list[list[int]] = [[] for _ in range(high - low + 1)]
    for row_items in rows:
        for col, val in row_items:
            columns[col - low].append(val)  # col - low is never negative
    return columns


def vertical_order_sorted_cells(root: Optional[TreeNode]) -> list[list[int]]:
    """Variant 1: Return one list of values per column, where nodes in one cell are ordered by value."""
    if root is None:
        return []
    columns: defaultdict[int, list[int]] = defaultdict(list)
    level = [(root, 0)]
    while level:
        cells: defaultdict[int, list[int]] = defaultdict(list)
        next_level = []
        for node, col in level:
            cells[col].append(node.val)
            if node.left:
                next_level.append((node.left, col - 1))
            if node.right:
                next_level.append((node.right, col + 1))
        for col, cell in cells.items():
            cell.sort()  # only values that share this row and column are compared
            columns[col].extend(cell)
        level = next_level
    return [columns[col] for col in range(min(columns), max(columns) + 1)]


def left_and_right_views(root: Optional[TreeNode]) -> tuple[list[int], list[int]]:
    """Variant 2: Return the first and the last value on each level as a pair of lists, top level first."""
    left_view: list[int] = []
    right_view: list[int] = []
    level = [root] if root else []
    while level:
        left_view.append(level[0].val)
        right_view.append(level[-1].val)
        level = [child for node in level for child in (node.left, node.right) if child]
    return left_view, right_view


def right_side_view(root: Optional[TreeNode]) -> list[int]:
    """Return the last value on each level, top level first."""
    view: list[int] = []
    queue = deque([root] if root else [])
    while queue:
        size = len(queue)  # the queue holds exactly one level at this point
        for i in range(size):
            node = queue.popleft()
            if i == size - 1:
                view.append(node.val)
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
    return view


def right_side_view_second_method(root: Optional[TreeNode]) -> list[int]:
    """Return the same answer as right_side_view by a different method."""
    view: list[int] = []
    stack = [(root, 0)] if root else []
    while stack:
        node, depth = stack.pop()
        # Right-first DFS: the first node that reaches a depth is the rightmost one there.
        if depth == len(view):
            view.append(node.val)
        # Push left first, so the right child is popped first.
        if node.left:
            stack.append((node.left, depth + 1))
        if node.right:
            stack.append((node.right, depth + 1))
    return view
