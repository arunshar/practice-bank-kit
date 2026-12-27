"""Merge binary trees by adding the values that share a position."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence


# eq and repr are off because the generated versions recurse through the tree.
@dataclass(eq=False, repr=False)
class TreeNode:
    """One node of a binary tree."""

    val: int
    left: Optional["TreeNode"] = None
    right: Optional["TreeNode"] = None


def _joined(a: Optional[TreeNode], b: Optional[TreeNode]) -> Optional[TreeNode]:
    """Return a new childless node for one position, or None if it is empty."""
    if a is None and b is None:
        return None
    return TreeNode((a.val if a else 0) + (b.val if b else 0))


def merge_trees(
    first: Optional[TreeNode], second: Optional[TreeNode]
) -> Optional[TreeNode]:
    """Return the root of a new tree that is the sum of both trees.

    A position that both trees fill holds the sum of the two values. A position
    that one tree fills holds that value. The inputs stay unchanged, and the
    result shares no node with them. Two empty trees give None.
    """
    root = _joined(first, second)
    if root is None:
        return None
    # Each entry is a finished output node and the input nodes at its position.
    # At least one of the two input nodes exists.
    stack = [(root, first, second)]
    while stack:
        out, a, b = stack.pop()
        a_left, a_right = (a.left, a.right) if a else (None, None)
        b_left, b_right = (b.left, b.right) if b else (None, None)
        out.left = _joined(a_left, b_left)
        out.right = _joined(a_right, b_right)
        if out.left:
            stack.append((out.left, a_left, b_left))
        if out.right:
            stack.append((out.right, a_right, b_right))
    return root


def merge_trees_in_place(
    first: Optional[TreeNode], second: Optional[TreeNode]
) -> Optional[TreeNode]:
    """Return the merged tree and create no new nodes.

    The result is the first root when both roots exist, and otherwise the one
    root that exists, or None. The inputs may change, and the caller must not
    use the second tree afterwards. The two trees must not share nodes.
    """
    if first is None:
        return second
    if second is None:
        return first
    stack = [(first, second)]  # positions that both trees fill
    while stack:
        a, b = stack.pop()
        a.val += b.val
        if a.left is None:
            a.left = b.left  # Take over the whole subtree, which may be None.
        elif b.left is not None:
            stack.append((a.left, b.left))
        if a.right is None:
            a.right = b.right
        elif b.right is not None:
            stack.append((a.right, b.right))
    return first


def merge_many_trees(roots: Sequence[Optional[TreeNode]]) -> Optional[TreeNode]:
    """Return the root of a new tree that is the sum of all given trees.

    Each position holds the sum of the values that the trees have there. Empty
    trees add nothing. The inputs stay unchanged, and the result shares no node
    with them. If there is no node at all, return None.
    """
    top = [root for root in roots if root is not None]
    if not top:
        return None
    result = TreeNode(sum(node.val for node in top))
    # Each entry is an output node and all input nodes at its position.
    stack = [(result, top)]
    while stack:
        out, group = stack.pop()
        lefts = [node.left for node in group if node.left is not None]
        rights = [node.right for node in group if node.right is not None]
        if lefts:
            out.left = TreeNode(sum(node.val for node in lefts))
            stack.append((out.left, lefts))
        if rights:
            out.right = TreeNode(sum(node.val for node in rights))
            stack.append((out.right, rights))
    return result
