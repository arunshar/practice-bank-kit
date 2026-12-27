"""s047: lowest common ancestor in a binary search tree, with four changed contracts."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Optional


class TreeNode:
    """A tree node with a value, a left child and a right child."""

    def __init__(
        self,
        val: int,
        left: Optional[TreeNode] = None,
        right: Optional[TreeNode] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        return f"TreeNode({self.val})"


def _require_nodes(*nodes: Optional[TreeNode]) -> None:
    """Raise ValueError when the root or a target is None."""
    if any(node is None for node in nodes):
        raise ValueError("the root and every target must be a node")


def lowest_common_ancestor(
    root: Optional[TreeNode], p: Optional[TreeNode], q: Optional[TreeNode]
) -> TreeNode:
    """Return the deepest node that is an ancestor of both p and q.

    The tree is a binary search tree with unique values, and it holds both targets.
    A node is an ancestor of itself. Raise ValueError when the root or a target is None.
    """
    _require_nodes(root, p, q)
    low, high = min(p.val, q.val), max(p.val, q.val)
    node: Optional[TreeNode] = root
    while node is not None:
        if high < node.val:
            node = node.left  # both targets are smaller
        elif low > node.val:
            node = node.right  # both targets are larger
        else:
            return node  # the targets split here, or one of them is this node
    # A valid input never gets here. Some missing targets do, but not all of them.
    raise ValueError("a target is not in the tree")


def lowest_common_ancestor_any_tree(
    root: Optional[TreeNode], p: Optional[TreeNode], q: Optional[TreeNode]
) -> TreeNode:
    """Return the deepest node that is an ancestor of both p and q, whatever the values are.

    The tree is any binary tree. Values may repeat and need no order, because nodes are compared by identity.
    Raise ValueError when the root or a target is None, or a target is not in the tree.
    """
    _require_nodes(root, p, q)
    # Record the parent of each node until both targets have been seen.
    parent: dict[TreeNode, Optional[TreeNode]] = {root: None}
    stack = [root]
    while stack and not (p in parent and q in parent):
        node = stack.pop()
        for child in (node.left, node.right):
            if child is not None:
                parent[child] = node
                stack.append(child)
    if p not in parent or q not in parent:
        raise ValueError("a target is not in the tree")

    ancestors_of_p = set()
    node = p
    while node is not None:
        ancestors_of_p.add(node)
        node = parent[node]
    # The first ancestor of q that is also above p is the deepest shared one.
    node = q
    while node not in ancestors_of_p:
        node = parent[node]
    return node


def _contains(node: Optional[TreeNode], value: int) -> bool:
    """Return True when the search tree under node holds value."""
    while node is not None and node.val != value:
        node = node.left if value < node.val else node.right
    return node is not None


def lowest_common_ancestor_value(
    root: Optional[TreeNode], a: int, b: int
) -> Optional[int]:
    """Return the value of the lowest common ancestor of values a and b, or None if either is absent.

    The tree is a binary search tree with unique values, and it may be empty.
    """
    low, high = min(a, b), max(a, b)
    node = root
    while node is not None:
        if high < node.val:
            node = node.left
        elif low > node.val:
            node = node.right
        else:
            break
    # If both values exist, both are under this node, so the checks can start here.
    if _contains(node, low) and _contains(node, high):
        return node.val
    return None


def lowest_common_ancestor_of_many(
    root: Optional[TreeNode], targets: Sequence[Optional[TreeNode]]
) -> TreeNode:
    """Return the deepest node that is an ancestor of every target.

    The tree is a binary search tree with unique values, and it holds every target.
    A target may appear more than once. Raise ValueError when the list is empty, or
    when the root or a target is None.
    """
    if not targets:
        raise ValueError("at least one target is needed")
    _require_nodes(root, *targets)
    # Every other target lies between these two, so they decide the answer.
    smallest = min(targets, key=lambda target: target.val)
    largest = max(targets, key=lambda target: target.val)
    return lowest_common_ancestor(root, smallest, largest)


def lowest_common_ancestor_with_duplicates(
    root: Optional[TreeNode], p: Optional[TreeNode], q: Optional[TreeNode]
) -> TreeNode:
    """Return the deepest node that is an ancestor of both p and q, when values may repeat.

    Values in a left subtree are smaller than the node. Values in a right subtree are
    greater than or equal to it. The tree holds both targets, which are compared by
    identity. Raise ValueError when the root or a target is None.
    """
    _require_nodes(root, p, q)
    low, high = min(p.val, q.val), max(p.val, q.val)
    node: Optional[TreeNode] = root
    while node is not None:
        if node is p or node is q:
            return node
        if high < node.val:
            node = node.left
        elif low >= node.val:
            # Neither target is this node, so an equal value must be on the right.
            node = node.right
        else:
            return node
    raise ValueError("a target is not in the tree")


def lowest_common_ancestor_shallow(
    root: Optional[TreeNode], p: Optional[TreeNode], q: Optional[TreeNode]
) -> TreeNode:
    """Return the deepest node that is an ancestor of both p and q.

    The tree is a binary search tree with unique values and at most 500 levels, and
    it holds both targets. Raise ValueError when the root or a target is None.
    """
    _require_nodes(root, p, q)
    low, high = min(p.val, q.val), max(p.val, q.val)

    def descend(node: TreeNode) -> TreeNode:
        if high < node.val:
            return descend(node.left)
        if low > node.val:
            return descend(node.right)
        return node

    return descend(root)


def lowest_common_ancestor_any_tree_shallow(
    root: Optional[TreeNode], p: Optional[TreeNode], q: Optional[TreeNode]
) -> TreeNode:
    """Return the deepest node that is an ancestor of both p and q, whatever the values are.

    The tree is any binary tree with at most 500 levels, and it holds both targets.
    Values may repeat, because nodes are compared by identity. Raise ValueError when
    the root or a target is None.
    """
    _require_nodes(root, p, q)

    def visit(node: Optional[TreeNode]) -> Optional[TreeNode]:
        # The result is the answer if this subtree holds both targets, the target
        # if it holds one of them, and None if it holds neither.
        if node is None or node is p or node is q:
            return node
        left = visit(node.left)
        right = visit(node.right)
        if left is not None and right is not None:
            return node  # one target is on each side
        return left if left is not None else right

    return visit(root)
