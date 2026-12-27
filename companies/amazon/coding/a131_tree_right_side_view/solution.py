"""a131: the side view of a tree, with a left-side, a wide-tree and an n-ary variant."""

from __future__ import annotations

from typing import Optional


class TreeNode:
    """A binary tree node with a value, a left child and a right child."""

    def __init__(
        self,
        value: int,
        left: Optional[TreeNode] = None,
        right: Optional[TreeNode] = None,
    ) -> None:
        self.value = value
        self.left = left
        self.right = right


class NaryNode:
    """A tree node with a value and a list of children ordered from left to right."""

    def __init__(self, value: int, children: Optional[list[NaryNode]] = None) -> None:
        self.value = value
        self.children = [] if children is None else children


def right_side_view(root: Optional[TreeNode]) -> list[int]:
    """Return the value of the rightmost node of each level, from top to bottom.

    Return an empty list for an empty tree.
    """
    view: list[int] = []
    level = [root] if root is not None else []
    while level:
        # The list holds one full level from left to right, so its end is visible.
        view.append(level[-1].value)
        level = [
            child
            for node in level
            for child in (node.left, node.right)
            if child is not None
        ]
    return view


def left_side_view(root: Optional[TreeNode]) -> list[int]:
    """Return the value of the leftmost node of each level, from top to bottom.

    Return an empty list for an empty tree.
    """
    view: list[int] = []
    level = [root] if root is not None else []
    while level:
        view.append(level[0].value)
        level = [
            child
            for node in level
            for child in (node.left, node.right)
            if child is not None
        ]
    return view


def right_side_view_wide(root: Optional[TreeNode]) -> list[int]:
    """Return the same list as right_side_view, for a tree that is wide but not tall.

    Return an empty list for an empty tree.
    """
    view: list[int] = []
    stack = [(root, 0)] if root is not None else []
    while stack:
        node, depth = stack.pop()
        # Right subtrees are finished first, so the first node met at a depth
        # is the rightmost one. Depths are first met in the order 0, 1, 2, ...
        if depth == len(view):
            view.append(node.value)
        # The stack returns the last push first, so push left before right.
        if node.left is not None:
            stack.append((node.left, depth + 1))
        if node.right is not None:
            stack.append((node.right, depth + 1))
    return view


def right_side_view_nary(root: Optional[NaryNode]) -> list[int]:
    """Return the value of the rightmost node of each level, from top to bottom.

    A node may have any number of children. Return an empty list for an empty tree.
    Raise ValueError when a children list contains None.
    """
    view: list[int] = []
    level = [root] if root is not None else []
    while level:
        view.append(level[-1].value)
        level = [child for node in level for child in node.children]
        if any(child is None for child in level):
            raise ValueError("a children list must not contain None")
    return view
