"""c015: Tree sum, then link the leaves in depth-first order.

Part 3 is the main result. It keeps the list of pending subtrees inside the `next`
fields of the nodes themselves, so it needs only a few local references.
"""
from __future__ import annotations

from typing import Iterable, Iterator, Optional


class TreeNode:
    """A tree node with any number of ordered children."""

    __slots__ = ("value", "children", "next")

    def __init__(self, value: int, children: Optional[Iterable["TreeNode"]] = None) -> None:
        self.value = value
        self.children: list[TreeNode] = [] if children is None else list(children)
        self.next: Optional[TreeNode] = None
        for child in self.children:
            if not isinstance(child, TreeNode):
                raise ValueError("every child must be a TreeNode")


class BinaryNode:
    """A binary tree node with a spare `next` field."""

    __slots__ = ("value", "left", "right", "next")

    def __init__(self, value: int, left: Optional["BinaryNode"] = None,
                 right: Optional["BinaryNode"] = None) -> None:
        for child in (left, right):
            if child is not None and not isinstance(child, BinaryNode):
                raise ValueError("left and right must be a BinaryNode or None")
        self.value = value
        self.left = left
        self.right = right
        self.next: Optional[BinaryNode] = None


def _preorder(root: Optional[TreeNode]) -> Iterator[TreeNode]:
    """Yield every node in depth-first preorder.

    The stack holds one child iterator per node on the current path, so its length is at
    most the height plus one. A stack of nodes would also hold waiting siblings.
    """
    if root is None:
        return
    yield root
    stack = [iter(root.children)]
    while stack:
        child = next(stack[-1], None)
        if child is None:
            stack.pop()
        else:
            yield child
            stack.append(iter(child.children))


def tree_sum(root: Optional[TreeNode]) -> int:
    """Part 1: Return the sum of all node values, or 0 when root is None."""
    return sum(node.value for node in _preorder(root))


def link_leaves(root: Optional[TreeNode]) -> Optional[TreeNode]:
    """Part 2: Return the first leaf after every leaf points to the leaf that follows it."""
    first: Optional[TreeNode] = None
    previous: Optional[TreeNode] = None
    for node in _preorder(root):
        node.next = None  # Remove leftovers on internal nodes and on the last leaf.
        if node.children:
            continue
        if previous is None:
            first = node
        else:
            previous.next = node
        previous = node
    return first


def sum_and_link_leaves(root: Optional[TreeNode]) -> tuple[int, Optional[TreeNode]]:
    """Variant 1: Return the sum of all values and the first leaf, with the leaves linked."""
    total = 0
    first: Optional[TreeNode] = None
    previous: Optional[TreeNode] = None  # the last leaf that was reached
    if root is not None:
        root.next = None  # A leftover value here would extend the pending list.
    current = root

    # Invariant: the list current -> next -> next ... holds the roots of the subtrees
    # that are still pending, from left to right.
    while current is not None:
        total += current.value
        rest = current.next
        if current.children:
            # Replace the internal node by its children at the front of the list.
            tail: Optional[TreeNode] = None
            for child in current.children:
                if tail is not None:
                    tail.next = child
                tail = child
            tail.next = rest
            current.next = None
            current = current.children[0]
        else:
            # The old previous.next may name an internal node, so overwrite it.
            if previous is None:
                first = current
            else:
                previous.next = current
            previous = current
            current = rest
    # The last pending node had next = None and was a leaf, so the chain is closed.
    return total, first


def link_leaves_constant_space(root: Optional[TreeNode]) -> Optional[TreeNode]:
    """Part 3: Return the first leaf, with the same links as link_leaves."""
    return sum_and_link_leaves(root)[1]


def link_leaves_binary(root: Optional[BinaryNode]) -> Optional[BinaryNode]:
    """Variant 2: Return the first leaf, with no write to the next field of an internal node."""
    first: Optional[BinaryNode] = None
    previous: Optional[BinaryNode] = None

    def add_leaf(leaf: BinaryNode) -> None:
        nonlocal first, previous
        leaf.next = None
        if previous is None:
            first = leaf
        else:
            previous.next = leaf
        previous = leaf

    current = root
    while current is not None:
        if current.left is None:
            if current.right is None:
                add_leaf(current)  # Only the final inorder node gets here as a leaf.
            current = current.right  # a real child, or a thread back to an ancestor
            continue
        # Find the inorder predecessor: the rightmost node of the left subtree.
        predecessor = current.left
        while predecessor.right is not None and predecessor.right is not current:
            predecessor = predecessor.right
        if predecessor.right is None:
            predecessor.right = current  # Leave a thread back to this node.
            current = current.left
        else:
            predecessor.right = None  # Remove the thread, so the tree is restored here.
            if predecessor.left is None:
                add_leaf(predecessor)
            current = current.right
    return first
