"""a128: add a value to a maximum binary tree, with variants and codeable follow-ups."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Optional


class TreeNode:
    """A tree node with a value, a left child and a right child."""

    def __init__(
        self,
        value: int,
        left: Optional[TreeNode] = None,
        right: Optional[TreeNode] = None,
    ) -> None:
        self.value = value
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        return f"TreeNode({self.value})"


def _check_value(value: int) -> None:
    """Raise ValueError unless value is an int. A bool is rejected too."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"value must be an int, got {value!r}")


def _is_larger(first: int, second: int) -> bool:
    """Tell whether first is larger, and raise ValueError on a tie."""
    if first == second:
        raise ValueError(f"values must be distinct, but {first} appears twice")
    return first > second


# ----------------------------------------------------------------- base problem

def insert_into_max_tree(root: Optional[TreeNode], value: int) -> TreeNode:
    """Return the new root after value is added at the end of the original list.

    The given tree may be changed. An empty tree (None) gives a single node.
    Raise ValueError, and leave the tree unchanged, when value is not an int or
    when it equals a value that it is compared with.
    """
    _check_value(value)
    parent: Optional[TreeNode] = None
    node = root
    # Every node on the right edge that beats value stays above the new node.
    while node is not None and _is_larger(node.value, value):
        parent, node = node, node.right
    # Everything below that point comes earlier in the list, so it goes left.
    new_node = TreeNode(value, left=node)
    if parent is None:
        return new_node
    parent.right = new_node
    assert root is not None  # a parent exists, so the tree was not empty
    return root


# --------------------------------------------------------------------- variants

def build_max_tree(values: Iterable[int]) -> Optional[TreeNode]:
    """Return the root that the rule gives for values, or None when there are none.

    Raise ValueError when a value is not an int or appears twice.
    """
    tree = AppendOnlyMaxTree()
    for value in values:
        tree.append(value)
    return tree.root()


def insert_without_mutation(root: Optional[TreeNode], value: int) -> TreeNode:
    """Return the new root after value is added at the end, and leave everything under the old root as it was.

    The two trees may share nodes. An empty tree (None) gives a single node.
    Raise ValueError when value is not an int or equals a value that it is compared with.
    """
    _check_value(value)
    # The dummy node stands above the root, so the root needs no special case.
    dummy = TreeNode(0)
    tail = dummy
    node = root
    while node is not None and _is_larger(node.value, value):
        tail.right = TreeNode(node.value, left=node.left)  # share the left subtree
        tail = tail.right
        node = node.right
    new_node = TreeNode(value, left=node)
    tail.right = new_node
    return dummy.right or new_node


def insert_at_front(root: Optional[TreeNode], value: int) -> TreeNode:
    """Return the new root after value is added before the first item of the original list.

    The given tree may be changed. An empty tree (None) gives a single node.
    Raise ValueError, and leave the tree unchanged, when value is not an int or
    when it equals a value that it is compared with.
    """
    _check_value(value)
    parent: Optional[TreeNode] = None
    node = root
    while node is not None and _is_larger(node.value, value):
        parent, node = node, node.left
    new_node = TreeNode(value, right=node)  # the old items all come later
    if parent is None:
        return new_node
    parent.left = new_node
    assert root is not None
    return root


class AppendOnlyMaxTree:
    """A maximum binary tree that starts empty and grows by one value at a time."""

    def __init__(self) -> None:
        self._edge: list[TreeNode] = []  # right edge, from the root downward
        self._seen: set[int] = set()

    def append(self, value: int) -> None:
        """Add value at the end of the list that the tree stands for.

        Raise ValueError, and change nothing, when value is not an int or was added before.
        """
        _check_value(value)
        if value in self._seen:
            raise ValueError(f"values must be distinct, but {value} appears twice")
        self._seen.add(value)

        below: Optional[TreeNode] = None
        while self._edge and self._edge[-1].value < value:
            below = self._edge.pop()  # the last one popped is the highest
        new_node = TreeNode(value, left=below)
        if self._edge:
            self._edge[-1].right = new_node
        self._edge.append(new_node)

    def root(self) -> Optional[TreeNode]:
        """Return the current root, or None when nothing was added."""
        return self._edge[0] if self._edge else None


# ---------------------------------------------------------- codeable follow-ups

def recover_list(root: Optional[TreeNode]) -> list[int]:
    """Return the original list that root stands for."""
    values: list[int] = []
    waiting: list[TreeNode] = []
    node = root
    while node is not None or waiting:
        while node is not None:
            waiting.append(node)
            node = node.left
        node = waiting.pop()
        values.append(node.value)
        node = node.right
    return values


def remove_last(root: Optional[TreeNode]) -> Optional[TreeNode]:
    """Return the new root after the last item of the original list is removed.

    The given tree may be changed. A tree with one node gives None.
    Raise ValueError when the tree is empty.
    """
    if root is None:
        raise ValueError("cannot remove an item from an empty tree")
    parent: Optional[TreeNode] = None
    node = root
    while node.right is not None:
        parent, node = node, node.right
    if parent is None:
        return node.left
    parent.right = node.left
    return root


def join_max_trees(
    first: Optional[TreeNode], second: Optional[TreeNode]
) -> Optional[TreeNode]:
    """Return the root for the list of first followed by the list of second.

    Both given trees may be changed. Joining two empty trees gives None.
    Raise ValueError, and leave both trees unchanged, when two values that are
    compared with each other are equal.
    """
    # Walk once without writing, so that a tie cannot leave a half-joined tree.
    a, b = first, second
    while a is not None and b is not None:
        if _is_larger(a.value, b.value):
            a = a.right
        else:
            b = b.left

    dummy = TreeNode(0)
    parent, use_right = dummy, True  # the open slot that the next node fills
    a, b = first, second
    while a is not None and b is not None:
        winner = a if a.value > b.value else b
        if use_right:
            parent.right = winner
        else:
            parent.left = winner
        parent = winner
        if winner is a:
            a, use_right = a.right, True
        else:
            b, use_right = b.left, False
    rest = a if a is not None else b
    if use_right:
        parent.right = rest
    else:
        parent.left = rest
    return dummy.right
