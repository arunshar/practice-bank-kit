"""Rewire a binary tree in place into a preorder chain of right links."""

from __future__ import annotations

from typing import Optional

MAX_SHALLOW_HEIGHT = 500


class TreeNode:
    """A binary tree node with a value and two links, left and right."""

    __slots__ = ("val", "left", "right")

    def __init__(
        self,
        val: int,
        left: Optional[TreeNode] = None,
        right: Optional[TreeNode] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right


# ---------------------------------------------------------------- base problem


def flatten_tree(root: Optional[TreeNode]) -> None:
    """Relink the nodes into one chain of right links, in preorder. Return None.

    The root stays the first node, and every left link becomes None. No node is
    created. An empty tree is left alone. The function must work for a tree of
    any height.
    """
    if root is None:
        return
    pending: list[TreeNode] = [root]  # subtrees not visited yet, next one on top
    last: Optional[TreeNode] = None  # tail of the finished part of the chain
    while pending:
        node = pending.pop()
        # Read both children now, because the next iteration overwrites the links.
        # The right child goes in first, so the left child comes out first.
        if node.right is not None:
            pending.append(node.right)
        if node.left is not None:
            pending.append(node.left)
        if last is not None:
            last.left = None
            last.right = node
        last = node
    # The last node in preorder is a leaf, so both of its links are already None.


# ------------------------------------------------------- variant 1: recursion


def _height(root: Optional[TreeNode]) -> int:
    """Count the levels one by one, without recursion."""
    level = [root] if root is not None else []
    height = 0
    while level:
        height += 1
        level = [
            child
            for node in level
            for child in (node.left, node.right)
            if child is not None
        ]
    return height


def flatten_tree_shallow(root: Optional[TreeNode]) -> None:
    """Do the same as flatten_tree for a tree of at most MAX_SHALLOW_HEIGHT levels.

    Raise ValueError for a taller tree and leave that tree unchanged. A single
    node has one level. Solve it with recursion.
    """
    if _height(root) > MAX_SHALLOW_HEIGHT:
        raise ValueError(f"the tree has more than {MAX_SHALLOW_HEIGHT} levels")

    following: Optional[TreeNode] = None  # head of the chain built so far

    def visit(node: Optional[TreeNode]) -> None:
        # Right, left, node is preorder backwards, so the chain grows at its front.
        nonlocal following
        if node is None:
            return
        visit(node.right)
        visit(node.left)
        node.right = following
        node.left = None
        following = node

    visit(root)


# ---------------------------------------------- variant 2: fixed extra memory


def flatten_tree_frugal(root: Optional[TreeNode]) -> None:
    """Do the same as flatten_tree with a fixed number of local variables.

    The extra memory must not grow with the size or the height of the tree.
    """
    node = root
    while node is not None:
        if node.left is not None:
            # Hang the right subtree below the rightmost node of the left subtree,
            # then move the left subtree to the right side.
            tail = node.left
            while tail.right is not None:
                tail = tail.right
            tail.right = node.right
            node.right = node.left
            node.left = None
        node = node.right
