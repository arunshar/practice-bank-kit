"""p147: check a binary search tree through a given comparison function."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

Compare = Callable[[Any, Any], int]
Less = Callable[[Any, Any], bool]


class TreeNode:
    """One node of a binary tree. A missing child is None, and val has any type."""

    def __init__(self, val: Any, left: Optional[TreeNode] = None,
                 right: Optional[TreeNode] = None) -> None:
        self.val = val
        self.left = left
        self.right = right


def is_search_tree(root: Optional[TreeNode], compare: Compare) -> bool:
    """Return True when the tree is a valid binary search tree under compare."""
    # A limit is the ancestor node that sets it, and None means "no limit".
    # Keeping the node, and not its value, leaves None free as a real value.
    todo: list[tuple[TreeNode, Optional[TreeNode], Optional[TreeNode]]] = []
    if root is not None:
        todo.append((root, None, None))
    while todo:
        node, low, high = todo.pop()
        if low is not None and compare(low.val, node.val) >= 0:
            return False
        if high is not None and compare(node.val, high.val) >= 0:
            return False
        if node.right is not None:
            todo.append((node.right, node, high))
        if node.left is not None:
            todo.append((node.left, low, node))
    return True


def is_search_tree_shallow(root: Optional[TreeNode], compare: Compare) -> bool:
    """Variant 1: return the same answer for a tree with at most 500 levels."""

    def valid(node: Optional[TreeNode], low: Optional[TreeNode],
              high: Optional[TreeNode]) -> bool:
        if node is None:
            return True
        if low is not None and compare(low.val, node.val) >= 0:
            return False
        if high is not None and compare(node.val, high.val) >= 0:
            return False
        return valid(node.left, low, node) and valid(node.right, node, high)

    return valid(root, None, None)


def is_search_tree_from_less(root: Optional[TreeNode], less: Less) -> bool:
    """Variant 2: return the same answer when only less(a, b) is available."""
    # The result 0 covers "equal" and "greater", and both are errors here.
    return is_search_tree(root, lambda a, b: -1 if less(a, b) else 0)


def is_search_tree_with_repeats(root: Optional[TreeNode], compare: Compare) -> bool:
    """Variant 3: return True when the tree is valid and equal values go right only."""
    todo: list[tuple[TreeNode, Optional[TreeNode], Optional[TreeNode]]] = []
    if root is not None:
        todo.append((root, None, None))
    while todo:
        node, low, high = todo.pop()
        if low is not None and compare(low.val, node.val) > 0:  # equal is fine here
            return False
        if high is not None and compare(node.val, high.val) >= 0:
            return False
        if node.right is not None:
            todo.append((node.right, node, high))
        if node.left is not None:
            todo.append((node.left, low, node))
    return True


def is_search_tree_few_compares(root: Optional[TreeNode], compare: Compare) -> bool:
    """Variant 4: return the same answer with at most n - 1 calls of compare."""
    path: list[TreeNode] = []  # nodes whose left side is done or in progress
    node = root
    previous: Optional[TreeNode] = None
    while path or node is not None:
        while node is not None:
            path.append(node)
            node = node.left
        node = path.pop()
        if previous is not None and compare(previous.val, node.val) >= 0:
            return False
        previous = node
        node = node.right
    return True
