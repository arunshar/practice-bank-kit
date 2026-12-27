"""Boundary of a binary tree, as an ordered list and as a sum."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, Optional, Sequence


# eq and repr are off because the generated versions recurse through the tree.
@dataclass(eq=False, repr=False)
class TreeNode:
    """One node of a binary tree."""

    val: int
    left: Optional["TreeNode"] = None
    right: Optional["TreeNode"] = None


def _is_leaf(node: TreeNode) -> bool:
    return node.left is None and node.right is None


def _edge(start: Optional[TreeNode], prefer_left: bool) -> Iterator[TreeNode]:
    """Yield the non-leaf nodes of one edge, top down, from a child of the root."""
    node = start
    while node is not None and not _is_leaf(node):
        yield node
        if prefer_left:
            node = node.left if node.left is not None else node.right
        else:
            node = node.right if node.right is not None else node.left


def _leaves(root: TreeNode) -> Iterator[TreeNode]:
    """Yield every leaf from left to right with an explicit stack."""
    stack = [root]
    while stack:
        node = stack.pop()
        if _is_leaf(node):
            yield node
            continue
        # The right child goes in first, so the left subtree is finished first.
        if node.right is not None:
            stack.append(node.right)
        if node.left is not None:
            stack.append(node.left)


def boundary_values(root: Optional[TreeNode]) -> list[int]:
    """Return the boundary values counter-clockwise, starting at the root.

    The order is the root, the left edge top down without leaves, all leaves
    left to right, and the right edge bottom up without leaves. Every node
    appears at most once. An empty tree gives an empty list.
    """
    if root is None:
        return []
    if _is_leaf(root):  # The root would otherwise be listed again as a leaf.
        return [root.val]
    result = [root.val]
    result.extend(node.val for node in _edge(root.left, prefer_left=True))
    result.extend(node.val for node in _leaves(root))
    right_edge = [node.val for node in _edge(root.right, prefer_left=False)]
    result.extend(reversed(right_edge))
    return result


def boundary_sum(root: Optional[TreeNode], include_root: bool = True) -> int:
    """Return the sum of the boundary values, counting every node at most once.

    When include_root is False the root never counts, even if it has no
    children. An empty tree gives 0.
    """
    if root is None:
        return 0
    total = root.val if include_root else 0
    if _is_leaf(root):
        return total
    total += sum(node.val for node in _edge(root.left, prefer_left=True))
    total += sum(node.val for node in _leaves(root))
    total += sum(node.val for node in _edge(root.right, prefer_left=False))
    return total


def boundary_sum_perfect(values: Sequence[int], include_root: bool = True) -> int:
    """Return the boundary sum of a tree whose levels are all full.

    values lists the tree level by level, from left to right. Raise ValueError
    when the length is not 2**k - 1 for some k >= 0. When include_root is False
    the root never counts. An empty sequence gives 0.
    """
    size = len(values)
    if size & (size + 1):  # size + 1 must be a power of two.
        raise ValueError("a perfect tree needs 2**k - 1 values")
    if size == 0:
        return 0
    total = values[0] if include_root else 0
    # A level that starts at index i has i + 1 nodes, so it ends at index 2 * i.
    start = 1
    while start < size:
        end = 2 * start
        if end == size - 1:  # This is the last level, so all of it is leaves.
            total += sum(values[i] for i in range(start, end + 1))
        else:
            total += values[start] + values[end]
        start = end + 1
    return total
