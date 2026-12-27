"""Reference solution for m038: sum of the numbers spelled by root-to-leaf paths.

Only sum_root_to_leaf_recursive uses recursion, because the question asks for that
comparison. The other functions work on a tree of any height.
"""
from __future__ import annotations

from typing import Optional


class TreeNode:
    """A binary tree node with one decimal digit and two optional children."""

    def __init__(self, val: int, left: Optional[TreeNode] = None,
                 right: Optional[TreeNode] = None) -> None:
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        # Show one value only, so that printing a deep tree never recurses.
        return f"TreeNode({self.val!r})"


def _is_digit(value: object) -> bool:
    """Tell whether value is an int from 0 to 9. bool is a subclass of int, so exclude it."""
    return type(value) is int and 0 <= value <= 9


def _digit(node: TreeNode) -> int:
    """Return the digit of a node, or raise ValueError."""
    if not _is_digit(node.val):
        raise ValueError(f"node value must be an int from 0 to 9, got {node.val!r}")
    return node.val


def sum_root_to_leaf(root: Optional[TreeNode]) -> int:
    """Return the sum of the numbers spelled by all root-to-leaf paths.

    Return 0 for an empty tree. Raise ValueError if a node value is not an int from
    0 to 9. The tree may be very deep.
    """
    if root is None:
        return 0
    total = 0
    # Each entry holds a node and the number spelled by the nodes above it.
    stack: list[tuple[TreeNode, int]] = [(root, 0)]
    while stack:
        node, above = stack.pop()
        number = above * 10 + _digit(node)
        if node.left is None and node.right is None:
            total += number
            continue
        if node.right is not None:
            stack.append((node.right, number))
        if node.left is not None:
            stack.append((node.left, number))
    return total


def sum_root_to_leaf_recursive(root: Optional[TreeNode]) -> int:
    """Return the same result as sum_root_to_leaf, computed with recursive calls.

    Return 0 for an empty tree. Raise ValueError if a node value is not an int from
    0 to 9. Only trees of moderate height, up to about 500 levels, must work.
    """
    def visit(node: Optional[TreeNode], above: int) -> int:
        if node is None:
            # A missing child adds nothing. The parent decides whether it is a leaf.
            return 0
        number = above * 10 + _digit(node)
        if node.left is None and node.right is None:
            return number
        return visit(node.left, number) + visit(node.right, number)

    return visit(root, 0)


def sum_root_to_leaf_mod(root: Optional[TreeNode], modulus: int) -> int:
    """Return the sum of all root-to-leaf numbers modulo modulus, from 0 to modulus - 1.

    Return 0 for an empty tree. Raise ValueError if modulus is not an int of at least 1,
    or if a node value is not an int from 0 to 9. The tree may be very deep, and no
    intermediate number may grow with its height.
    """
    if type(modulus) is not int or modulus < 1:
        raise ValueError(f"modulus must be an int of at least 1, got {modulus!r}")
    if root is None:
        return 0
    total = 0
    stack: list[tuple[TreeNode, int]] = [(root, 0)]
    while stack:
        node, above = stack.pop()
        # Reducing at each step is safe, because (a * 10 + d) mod m depends only on a mod m.
        number = (above * 10 + _digit(node)) % modulus
        if node.left is None and node.right is None:
            total = (total + number) % modulus
            continue
        if node.right is not None:
            stack.append((node.right, number))
        if node.left is not None:
            stack.append((node.left, number))
    return total


def sum_root_to_leaf_constant_space(root: Optional[TreeNode]) -> int:
    """Return the same result as sum_root_to_leaf with a fixed number of extra node references.

    Return 0 for an empty tree. Raise ValueError if a node value is not an int from
    0 to 9. Links may change during the call, but the tree has its original form again
    when the function returns or raises. The tree may be very deep.
    """
    total = 0
    number = 0  # The number spelled from the root down to the last node entered.
    bad_node: Optional[TreeNode] = None
    node = root
    while node is not None:
        if node.left is not None:
            # Find the last node of the left subtree in left-to-right order.
            last = node.left
            levels = 1  # How far last lies below node.
            while last.right is not None and last.right is not node:
                last = last.right
                levels += 1
            if last.right is node:
                # The left subtree is done, and number still ends at last.
                if last.left is None:
                    total += number  # Without the borrowed link, last is a leaf.
                number //= 10 ** levels  # Drop the digits below node.
                last.right = None  # Give the borrowed link back.
                node = node.right
                continue
            last.right = node  # Borrow the empty link as the way back up.

        # This is the first visit to node.
        if _is_digit(node.val):
            number = number * 10 + node.val
        else:
            # Raising here would leave borrowed links behind, so finish the walk first.
            if bad_node is None:
                bad_node = node
            number = number * 10
        if node.left is not None:
            node = node.left
        else:
            if node.right is None:
                total += number
            node = node.right
    if bad_node is not None:
        _digit(bad_node)  # This raises ValueError with the usual message.
    return total
