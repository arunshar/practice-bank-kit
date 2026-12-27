"""Lowest common ancestor for binary, search, N-ary and parent-linked trees.

The general searches record parent links with an explicit stack, so they handle
trees of any depth. The search-tree version walks down by value in O(h) time.
"""
from __future__ import annotations

from typing import Any, Callable, Iterable, Optional, Sequence


class TreeNode:
    """A binary tree node with an integer value and two optional children."""

    def __init__(self, val: int, left: Optional[TreeNode] = None,
                 right: Optional[TreeNode] = None) -> None:
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        return f"TreeNode({self.val})"


class NaryNode:
    """A tree node with an integer value and a list of any number of children."""

    def __init__(self, val: int,
                 children: Optional[Sequence[Optional[NaryNode]]] = None) -> None:
        self.val = val
        self.children = list(children) if children is not None else []

    def __repr__(self) -> str:
        return f"NaryNode({self.val})"


class ParentNode:
    """A tree node with an integer value and a link to its parent, or None."""

    def __init__(self, val: int, parent: Optional[ParentNode] = None) -> None:
        self.val = val
        self.parent = parent

    def __repr__(self) -> str:
        return f"ParentNode({self.val})"


def _check_targets(p: Any, q: Any) -> None:
    """Raise ValueError if either target is None."""
    if p is None or q is None:
        raise ValueError("p and q must both be nodes")


def _lca_from_root(root: Any, p: Any, q: Any,
                   children_of: Callable[[Any], Iterable[Any]]) -> Any:
    """Return the LCA of p and q below root, or None if a target is missing.

    Nodes are keyed by id, so two nodes with equal values stay distinct.
    """
    if root is None:
        return None

    parent: dict[int, Any] = {id(root): None}
    stack = [root]
    while stack and (id(p) not in parent or id(q) not in parent):
        node = stack.pop()
        for child in children_of(node):
            if child is not None:
                parent[id(child)] = node
                stack.append(child)

    # Collect p and everything above it, then climb from q.
    ancestors: set[int] = set()
    node = p
    while node is not None:
        ancestors.add(id(node))
        node = parent.get(id(node))

    node = q
    while node is not None and id(node) not in ancestors:
        node = parent.get(id(node))
    return node


def lowest_common_ancestor(root: Optional[TreeNode], p: TreeNode,
                           q: TreeNode) -> TreeNode:
    """Return the LCA of p and q in a binary tree.

    Raise ValueError if a target is None or is not in the tree.
    """
    result = lca_or_none(root, p, q)
    if result is None:
        raise ValueError("p and q must both be in the tree")
    return result


def lca_or_none(root: Optional[TreeNode], p: TreeNode,
                q: TreeNode) -> Optional[TreeNode]:
    """Return the LCA of p and q, or None if either one is not in the tree."""
    _check_targets(p, q)
    return _lca_from_root(root, p, q, lambda node: (node.left, node.right))


def lca_nary(root: Optional[NaryNode], p: NaryNode,
             q: NaryNode) -> Optional[NaryNode]:
    """Return the LCA of p and q, or None if either one is not in the tree."""
    _check_targets(p, q)
    return _lca_from_root(root, p, q, lambda node: node.children)


def _reachable_by_value(start: TreeNode, target: TreeNode) -> bool:
    """Return True if the search path for target.val from start ends at target."""
    node: Optional[TreeNode] = start
    while node is not None and node.val != target.val:
        node = node.left if target.val < node.val else node.right
    return node is target


def lca_search_tree(root: Optional[TreeNode], p: TreeNode,
                    q: TreeNode) -> TreeNode:
    """Return the LCA of p and q in a binary search tree with distinct values.

    Raise ValueError if a target is None or is not in the tree.
    """
    _check_targets(p, q)
    node = root
    while node is not None:
        if p.val < node.val and q.val < node.val:
            node = node.left
        elif p.val > node.val and q.val > node.val:
            node = node.right
        else:
            break

    # A node is an ancestor of itself, so a target at the split is the answer.
    if node is p or node is q:
        return node
    if (node is None or not _reachable_by_value(node, p)
            or not _reachable_by_value(node, q)):
        raise ValueError("p and q must both be in the tree")
    return node


def lca_with_parents(p: ParentNode, q: ParentNode) -> Optional[ParentNode]:
    """Return the LCA of p and q, or None if they are in different trees."""
    _check_targets(p, q)
    ancestors: set[int] = set()
    node = p
    while node.parent is not None:
        ancestors.add(id(node))
        node = node.parent

    climber: Optional[ParentNode] = q
    while climber is not None and id(climber) not in ancestors:
        climber = climber.parent
    return climber


def lowest_common_ancestor_shallow(root: Optional[TreeNode], p: TreeNode,
                                   q: TreeNode) -> Optional[TreeNode]:
    """Return the LCA of p and q recursively, for trees of at most 500 levels.

    The caller guarantees that both targets are in the tree.
    """
    _check_targets(p, q)

    def visit(node: Optional[TreeNode]) -> Optional[TreeNode]:
        if node is None or node is p or node is q:
            return node
        left = visit(node.left)
        right = visit(node.right)
        if left is not None and right is not None:
            return node
        return left if left is not None else right

    return visit(root)
