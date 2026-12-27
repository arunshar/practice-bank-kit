"""Binary tree vertical order and side views.

vertical_order and right_side_view answer the two parts of the question. The other
functions cover the variants and the alternative traversals.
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
        # Show the value only, which keeps printed output short.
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
    """Return the values of each column, leftmost column first, in O(n) time."""
    if root is None:
        return []
    columns: defaultdict[int, list[int]] = defaultdict(list)
    seen_columns: list[int] = []
    queue = deque([(root, 0)])
    while queue:
        node, col = queue.popleft()
        if col not in seen_columns:
            seen_columns.append(col)
        columns[col].append(node.val)
        if node.left:
            queue.append((node.left, col - 1))
        if node.right:
            queue.append((node.right, col + 1))
    return [columns[col] for col in range(min(seen_columns), max(seen_columns) + 1)]


def vertical_order_second_method(root: Optional[TreeNode]) -> list[list[int]]:
    """Return the same answer as vertical_order, using depth-first search."""
    if root is None:
        return []
    rows: list[list[tuple[int, int]]] = []
    stack = [(root, 0, 0)]
    while stack:
        node, row, col = stack.pop()
        if row == len(rows):
            rows.append([])
        rows[row].append((col, node.val))
        if node.right:
            stack.append((node.right, row + 1, col + 1))
        if node.left:
            stack.append((node.left, row + 1, col - 1))
    columns: defaultdict[int, list[int]] = defaultdict(list)
    for row_items in rows:
        for col, val in row_items:
            columns[col].append(val)
    return [columns[col] for col in range(min(columns), max(columns) + 1)]


def vertical_order_sorted_cells(root: Optional[TreeNode]) -> list[list[int]]:
    """Return the columns, with nodes that share a row and a column in increasing order of value."""
    entries: list[tuple[int, int, int]] = []
    queue = deque([(root, 0, 0)] if root else [])
    while queue:
        node, row, col = queue.popleft()
        entries.append((col, row, node.val))
        if node.left:
            queue.append((node.left, row + 1, col - 1))
        if node.right:
            queue.append((node.right, row + 1, col + 1))
    entries.sort()
    columns: defaultdict[int, list[int]] = defaultdict(list)
    for col, _, val in entries:
        columns[col].append(val)
    return list(columns.values())


def left_and_right_views(root: Optional[TreeNode]) -> tuple[list[int], list[int]]:
    """Return the left side view and the right side view from a single pass over the tree."""
    left_view: list[int] = []
    right_view: list[int] = []
    level = [(root, 0)] if root else []
    while level:
        leftmost, _ = min(level, key=lambda entry: entry[1])
        rightmost, _ = max(level, key=lambda entry: entry[1])
        left_view.append(leftmost.val)
        right_view.append(rightmost.val)
        next_level = []
        for node, col in level:
            if node.left:
                next_level.append((node.left, col - 1))
            if node.right:
                next_level.append((node.right, col + 1))
        level = next_level
    return left_view, right_view


def right_side_view(root: Optional[TreeNode]) -> list[int]:
    """Return the last value on each level, top level first."""
    view: list[int] = []
    queue = deque([root] if root else [])
    while queue:
        view.append(queue[-1].val)
        for _ in range(len(queue)):
            node = queue.popleft()
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
    return view


def right_side_view_second_method(root: Optional[TreeNode]) -> list[int]:
    """Return the same answer as right_side_view, using a right-first depth-first search."""
    view: list[int] = []

    def visit(node: Optional[TreeNode], depth: int) -> None:
        if node is None:
            return
        if depth == len(view):
            view.append(node.val)
        visit(node.right, depth + 1)
        visit(node.left, depth + 1)

    visit(root, 0)
    return view
