"""p107: count the nodes of a complete binary tree, with its practice variants.

Positions are numbered level by level, from left to right, and the root is 1.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass
class TreeNode:
    """One node of a binary tree. A missing child is None."""

    val: int = 0
    left: Optional["TreeNode"] = None
    right: Optional["TreeNode"] = None


def _left_edges(root: TreeNode) -> int:
    """Return the number of left links from the root to the leftmost node.

    In a complete tree this equals the height of the tree.
    """
    height = 0
    node = root.left
    while node is not None:
        height += 1
        node = node.left
    return height


def _walk_to(root: Optional[TreeNode], position: int) -> bool:
    """Follow the path to a positive position and report whether it ends on a node.

    The binary digits of the position, after the leading 1, spell the path.
    A 0 means go left and a 1 means go right.
    """
    node = root
    shift = position.bit_length() - 2
    while node is not None and shift >= 0:
        node = node.right if (position >> shift) & 1 else node.left
        shift -= 1
    return node is not None


def node_exists(root: Optional[TreeNode], position: int) -> bool:
    """Return True when the complete tree has a node at this position.

    Raise ValueError when the position is not an integer of at least 1.
    """
    if isinstance(position, bool) or not isinstance(position, int) or position < 1:
        raise ValueError("position must be an integer of at least 1")
    return _walk_to(root, position)


def count_nodes(root: Optional[TreeNode]) -> int:
    """Return the number of nodes in a complete binary tree."""
    if root is None:
        return 0
    height = _left_edges(root)
    # Every level above the last is full, so position 2**height is filled
    # and the answer lies on the last level.
    low, high = 1 << height, (1 << (height + 1)) - 1
    while low < high:
        middle = (low + high + 1) // 2  # round up so that low always moves
        if _walk_to(root, middle):
            low = middle
        else:
            high = middle - 1
    return low


def count_from_checker(exists: Callable[[int], bool]) -> int:
    """Return n, where exists(k) is True exactly for the positions 1 to n.

    The function is only called with positive integers.
    """
    if not exists(1):
        return 0
    low, high = 1, 2  # low is always filled
    while exists(high):
        low, high = high, high * 2
    while high - low > 1:  # now high is always empty
        middle = (low + high) // 2
        if exists(middle):
            low = middle
        else:
            high = middle
    return low


def is_complete(root: Optional[TreeNode]) -> bool:
    """Return True when the binary tree is complete."""
    queue = deque([root])
    seen_gap = False
    while queue:
        node = queue.popleft()
        if node is None:
            seen_gap = True
            continue
        if seen_gap:  # a node after a gap breaks the left-to-right filling
            return False
        queue.append(node.left)
        queue.append(node.right)
    return True


def count_any_tree(root: Optional[TreeNode]) -> int:
    """Return the number of nodes in a binary tree of any shape."""
    total = 0
    stack = [root]
    while stack:
        node = stack.pop()
        if node is not None:
            total += 1
            stack.append(node.left)
            stack.append(node.right)
    return total
