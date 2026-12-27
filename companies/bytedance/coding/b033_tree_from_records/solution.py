"""b033: build a binary tree from (parent, child, is_left) records.

One hash map holds one node per value, so a node is reused whether it is first seen as a
parent or as a child. The root is the only value that never appears as a child.

No function here is recursive, so a very deep tree does not hit Python's recursion limit
(1000 frames by default).
"""
from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Sequence
from typing import Optional


class TreeNode:
    """A binary tree node with an integer value."""

    def __init__(self, val: int = 0, left: Optional["TreeNode"] = None,
                 right: Optional["TreeNode"] = None):
        self.val = val
        self.left = left
        self.right = right


# (parent value, child value, 1 for a left child or 0 for a right child)
Record = Sequence[int]


def create_binary_tree(records: Iterable[Record]) -> Optional[TreeNode]:
    """Base problem: return the root of the one valid tree that the records describe.

    Returns None for no records. Raises ValueError for a bad flag, a record without exactly
    three fields, or records without exactly one root. Other defects are not detected, so use
    create_binary_tree_checked for input that you do not trust.
    """
    nodes: dict[int, TreeNode] = {}
    children: set[int] = set()

    for parent, child, is_left in records:
        if is_left not in (0, 1):
            raise ValueError(f"is_left must be 0 or 1, got {is_left!r}")
        # Create each node once, on first sight, in either role.
        for value in (parent, child):
            if value not in nodes:
                nodes[value] = TreeNode(value)
        if is_left:
            nodes[parent].left = nodes[child]
        else:
            nodes[parent].right = nodes[child]
        children.add(child)

    if not nodes:
        return None
    roots = [value for value in nodes if value not in children]
    if len(roots) != 1:
        raise ValueError(f"expected exactly one root, found {len(roots)}")
    return nodes[roots[0]]


def build_forest(records: Iterable[Record]) -> list[TreeNode]:
    """Variant 2: return every root, in the order in which the root values first appear.

    Raises ValueError when a node has two parents, when a child slot is used twice, when
    the records contain a cycle, or when a record is malformed.
    """
    nodes: dict[int, TreeNode] = {}
    children: set[int] = set()

    for parent, child, is_left in records:
        if is_left not in (0, 1):
            raise ValueError(f"is_left must be 0 or 1, got {is_left!r}")
        if child in children:
            raise ValueError(f"node {child!r} has more than one parent record")
        for value in (parent, child):
            if value not in nodes:
                nodes[value] = TreeNode(value)
        side = "left" if is_left else "right"
        # The final count would also catch this case, but the message here is clearer.
        if getattr(nodes[parent], side) is not None:
            raise ValueError(f"node {parent!r} has two {side} children")
        setattr(nodes[parent], side, nodes[child])
        children.add(child)

    # Python dicts keep insertion order, which gives the order of first appearance.
    roots = [node for value, node in nodes.items() if value not in children]

    # Every node has at most one parent here, so the walk visits no node twice.
    # A node that no root reaches lies on a cycle or below one.
    reached = 0
    stack = list(roots)
    while stack:
        node = stack.pop()
        reached += 1
        if node.left is not None:
            stack.append(node.left)
        if node.right is not None:
            stack.append(node.right)
    if reached != len(nodes):
        raise ValueError("the records contain a cycle")
    return roots


def create_binary_tree_checked(records: Iterable[Record]) -> Optional[TreeNode]:
    """Variant 1: like create_binary_tree, but reject records that are not one valid tree."""
    roots = build_forest(records)
    if len(roots) > 1:
        raise ValueError(f"expected exactly one root, found {len(roots)}")
    return roots[0] if roots else None


def tree_to_records(root: Optional[TreeNode]) -> list[tuple[int, int, int]]:
    """Variant 3: list the edges level by level, with left before right.

    Returns [] for None. Raises ValueError for a single node, which has no edge to record,
    and for a repeated value, which would make the records ambiguous.
    """
    if root is None:
        return []
    records: list[tuple[int, int, int]] = []
    seen = {root.val}
    queue = deque([root])
    while queue:
        node = queue.popleft()
        for child, is_left in ((node.left, 1), (node.right, 0)):
            if child is None:
                continue
            if child.val in seen:
                raise ValueError(f"value {child.val!r} appears more than once")
            seen.add(child.val)
            records.append((node.val, child.val, is_left))
            queue.append(child)
    if not records:
        raise ValueError("a single node cannot be described by parent and child records")
    return records
