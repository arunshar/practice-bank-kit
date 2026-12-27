"""Lowest common ancestor in a binary search tree, plus its variants.

The search-tree functions walk down from the root in O(h) time and O(1) extra space,
where h is the height of the tree. The version for an arbitrary binary tree records
parent links and runs in O(n) time and O(n) space. Only the two functions named shallow
use recursion and O(h) stack space, and they accept trees of at most 500 levels.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional


class TreeNode:
    """A tree node with a value, a left child and a right child."""

    def __init__(
        self,
        val: int,
        left: Optional[TreeNode] = None,
        right: Optional[TreeNode] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        return f"TreeNode({self.val})"


def _validate(*nodes: Optional[TreeNode]) -> None:
    """Raise ValueError if any argument is None."""
    for node in nodes:
        if node is None:
            raise ValueError("root and targets must not be None")


def lowest_common_ancestor(
    root: Optional[TreeNode], p: Optional[TreeNode], q: Optional[TreeNode]
) -> TreeNode:
    """Return the deepest node whose subtree contains both p and q.

    The tree is a binary search tree with unique values and contains both targets.
    Raise ValueError if the root or a target is None.
    """
    _validate(root, p, q)
    current: Optional[TreeNode] = root
    while current is not None:
        if p.val < current.val and q.val < current.val:
            current = current.left
        elif p.val > current.val and q.val > current.val:
            current = current.right
        else:
            return current
    raise ValueError("both targets must be in the tree")


def _path_to_root(
    node: TreeNode, parents: dict[TreeNode, Optional[TreeNode]]
) -> list[TreeNode]:
    """Return the nodes from node up to the root, both included."""
    path = []
    current: Optional[TreeNode] = node
    while current is not None:
        path.append(current)
        current = parents[current]
    return path


def lowest_common_ancestor_any_tree(
    root: Optional[TreeNode], p: Optional[TreeNode], q: Optional[TreeNode]
) -> TreeNode:
    """Return the deepest node whose subtree contains both p and q in any binary tree.

    Nodes are compared by identity, so values may repeat and need no order.
    Raise ValueError if the root or a target is None, or if a target is not in the tree.
    Time is O(n) and space is O(n).
    """
    _validate(root, p, q)
    parents: dict[TreeNode, Optional[TreeNode]] = {root: None}
    stack = [root]
    while stack:
        node = stack.pop()
        for child in (node.left, node.right):
            if child is not None:
                parents[child] = node
                stack.append(child)
    if p not in parents or q not in parents:
        raise ValueError("both targets must be in the tree")

    p_ancestors = _path_to_root(p, parents)
    for node in _path_to_root(q, parents):
        if node in p_ancestors:
            return node
    raise ValueError("the targets have no common ancestor")


def _contains(root: Optional[TreeNode], value: int) -> bool:
    """Return True if the search tree under root holds value."""
    current = root
    while current is not None:
        if value == current.val:
            return True
        current = current.left if value < current.val else current.right
    return False


def lowest_common_ancestor_value(
    root: Optional[TreeNode], a: int, b: int
) -> Optional[int]:
    """Return the value of the lowest common ancestor of a and b.

    The tree is a binary search tree with unique values and may be empty.
    Return None if either value is not in the tree.
    """
    low, high = min(a, b), max(a, b)
    current = root
    while current is not None:
        if current.val in (low, high):
            return current.val
        if high < current.val:
            current = current.left
        elif low > current.val:
            current = current.right
        elif _contains(current.left, low) and _contains(current.right, high):
            return current.val
        else:
            return None
    return None


def lowest_common_ancestor_of_many(
    root: Optional[TreeNode], targets: Sequence[Optional[TreeNode]]
) -> TreeNode:
    """Return the deepest node whose subtree contains every target.

    The tree is a binary search tree with unique values and contains every target.
    Raise ValueError if there are no targets, or if the root or a target is None.
    """
    if not targets:
        raise ValueError("targets must not be empty")
    _validate(root, *targets)
    smallest = largest = targets[0]
    for target in targets:
        if target.val < smallest.val:
            smallest = target
        if target.val > largest.val:
            largest = target
    return lowest_common_ancestor(root, smallest, largest)


def lowest_common_ancestor_with_duplicates(
    root: Optional[TreeNode], p: Optional[TreeNode], q: Optional[TreeNode]
) -> TreeNode:
    """Return the deepest node whose subtree contains both p and q when values may repeat.

    A value equal to a node appears only in its right subtree. The tree contains both
    targets, which are compared by identity. Raise ValueError if the root or a target
    is None.
    """
    _validate(root, p, q)
    low, high = min(p.val, q.val), max(p.val, q.val)
    current: Optional[TreeNode] = root
    while current is not None:
        if current is p or current is q:
            return current
        if high < current.val:
            current = current.left
        elif low > current.val:
            current = current.right
        else:
            return current
    raise ValueError("both targets must be in the tree")


def lowest_common_ancestor_shallow(
    root: Optional[TreeNode], p: Optional[TreeNode], q: Optional[TreeNode]
) -> TreeNode:
    """Return the deepest node that is an ancestor of both p and q.

    The tree is a binary search tree with unique values and at most 500 levels, and
    it holds both targets. Raise ValueError when the root or a target is None.
    """
    _validate(root, p, q)
    low, high = min(p.val, q.val), max(p.val, q.val)

    def descend(node: TreeNode) -> TreeNode:
        if high < node.val:
            return descend(node.left)
        if low > node.val:
            return descend(node.right)
        return node

    return descend(root)


def lowest_common_ancestor_any_tree_shallow(
    root: Optional[TreeNode], p: Optional[TreeNode], q: Optional[TreeNode]
) -> TreeNode:
    """Return the deepest node that is an ancestor of both p and q, whatever the values are.

    The tree is any binary tree with at most 500 levels, and it holds both targets.
    Values may repeat, because nodes are compared by identity. Raise ValueError when
    the root or a target is None.
    """
    _validate(root, p, q)

    def visit(node: Optional[TreeNode]) -> Optional[TreeNode]:
        # The result is the answer if this subtree holds both targets, the target
        # if it holds one of them, and None if it holds neither.
        if node is None or node is p or node is q:
            return node
        left = visit(node.left)
        right = visit(node.right)
        if left is not None and right is not None:
            return node  # one target is on each side
        return left if left is not None else right

    return visit(root)
