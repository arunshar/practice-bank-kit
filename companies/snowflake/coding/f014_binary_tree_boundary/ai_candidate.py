"""Boundary of a binary tree: the ordered list, the sum, and the perfect-tree sum.

The boundary is split into four disjoint parts: the root, the left edge, the
leaves and the right edge. Leaves are excluded from both edges, so every node
is counted at most once. All walks are iterative, so deep trees are safe.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional, Sequence


# eq and repr are off because the generated versions recurse through the tree.
@dataclass(eq=False, repr=False)
class TreeNode:
    """One node of a binary tree."""

    val: int
    left: Optional["TreeNode"] = None
    right: Optional["TreeNode"] = None


def _is_leaf(node: TreeNode) -> bool:
    return node.left is None and node.right is None


def _left_edge(root: TreeNode) -> list[int]:
    """Return the non-leaf values of the left edge, top down, without the root."""
    values = []
    node = root.left
    while node is not None and not _is_leaf(node):
        values.append(node.val)
        node = node.left if node.left is not None else node.right
    return values


def _right_edge(root: TreeNode) -> list[int]:
    """Return the non-leaf values of the right edge, top down, without the root."""
    values = []
    node = root.right
    while node is not None and not _is_leaf(node):
        values.append(node.val)
        node = node.right if node.right is not None else node.left
    return values


@lru_cache(maxsize=None)
def _leaf_values(root: TreeNode) -> tuple[int, ...]:
    """Return the values of all leaves from left to right.

    The list version and the sum version share this full walk of the tree.
    """
    leaves = []
    queue = deque([root])
    while queue:
        node = queue.popleft()
        if _is_leaf(node):
            leaves.append(node.val)
            continue
        if node.left is not None:
            queue.append(node.left)
        if node.right is not None:
            queue.append(node.right)
    return tuple(leaves)


def boundary_values(root: Optional[TreeNode]) -> list[int]:
    """Return the boundary values counter-clockwise, starting at the root.

    An empty tree gives an empty list. Runs in O(n) time.
    """
    if root is None:
        return []
    if _is_leaf(root):
        return [root.val]
    return [
        root.val,
        *_left_edge(root),
        *_leaf_values(root),
        *reversed(_right_edge(root)),
    ]


def boundary_sum(root: Optional[TreeNode], include_root: bool = True) -> int:
    """Return the sum of the boundary values, counting every node at most once.

    Set include_root to False to leave the root out. An empty tree gives 0.
    """
    if root is None:
        return 0
    if _is_leaf(root):
        return root.val
    total = sum(_left_edge(root)) + sum(_leaf_values(root)) + sum(_right_edge(root))
    return total + root.val if include_root else total


def boundary_sum_perfect(values: Sequence[int], include_root: bool = True) -> int:
    """Return the boundary sum of a perfect tree given as a level-order array.

    Raise ValueError when the length is not 2**k - 1 for some k >= 0. An empty
    sequence gives 0.
    """
    size = len(values)
    if size & (size + 1):
        raise ValueError("a perfect tree needs 2**k - 1 values")
    if size == 0:
        return 0
    total = values[0] if include_root else 0
    first_leaf = size // 2
    start = 1
    while start < first_leaf:
        total += values[start] + values[2 * start]
        start = 2 * start + 1
    if size > 1:
        total += sum(values[i] for i in range(first_leaf, size))
    return total
