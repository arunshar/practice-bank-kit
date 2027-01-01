"""u117: lowest common ancestor (LCA) of two nodes, in several kinds of tree."""
# The tree searches are iterative, because a long chain would pass Python's
# default recursion limit of 1000. The one recursive function states its limit.
from __future__ import annotations

from typing import Any, Callable, Iterable, Iterator, Optional, Sequence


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


def _require_targets(p: Any, q: Any) -> None:
    if p is None or q is None:
        raise ValueError("both targets must be nodes, got None")


def lowest_common_ancestor(root: Optional[TreeNode], p: TreeNode,
                           q: TreeNode) -> TreeNode:
    """Return the lowest node that has both p and q in its subtree.

    A node belongs to its own subtree. Raise ValueError if a target is None or
    is not in the tree.
    """
    _require_targets(p, q)
    # Nodes hash by identity, so two nodes with equal values stay apart.
    parent: dict[TreeNode, Optional[TreeNode]] = {}
    if root is not None:
        parent[root] = None
    stack = list(parent)
    while stack and not (p in parent and q in parent):
        node = stack.pop()
        for child in (node.left, node.right):
            if child is not None:
                parent[child] = node
                stack.append(child)
    if p not in parent or q not in parent:
        raise ValueError("both targets must be in the tree")

    above_p = set()
    node = p
    while node is not None:
        above_p.add(node)
        node = parent[node]
    # The climb ends at the root at the latest, because the root is above p.
    node = q
    while node not in above_p:
        node = parent[node]
    return node


def lowest_common_ancestor_shallow(root: Optional[TreeNode], p: TreeNode,
                                   q: TreeNode) -> Optional[TreeNode]:
    """Return the LCA of p and q in a tree of at most 500 levels.

    The caller guarantees that both targets are in the tree. Raise ValueError if
    a target is None.
    """
    _require_targets(p, q)

    def visit(node: Optional[TreeNode]) -> Optional[TreeNode]:
        # Returns the LCA if this subtree holds both targets, the target if it
        # holds one, and None if it holds neither.
        if node is None or node is p or node is q:
            return node
        left = visit(node.left)
        right = visit(node.right)
        if left is not None and right is not None:
            return node
        return left if left is not None else right

    return visit(root)


def _search(root: Any, p: Any, q: Any,
            children_of: Callable[[Any], Iterable[Any]]) -> Any:
    """Depth-first search that returns the LCA, or None if a target is missing.

    The stack is exactly the path from the root to the current node. After the
    first target is found, `low` is the index of the deepest node that is still
    on the path and has the first target in its subtree.
    """
    if root is None:
        return None
    path: list[tuple[Any, Iterator[Any]]] = []
    low: Optional[int] = None
    entering = root
    while True:
        if entering is not None:
            path.append((entering, iter(children_of(entering))))
            if entering is p or entering is q:
                if low is None:
                    low = len(path) - 1
                    if p is q:
                        return entering
                else:
                    # This is the second target, and path[low] holds the first.
                    return path[low][0]
        try:
            entering = next(path[-1][1])  # a None child is skipped above
        except StopIteration:
            path.pop()
            if not path:
                return None
            if low == len(path):
                # The node at `low` just closed, so its parent takes over.
                low -= 1
            entering = None


def _binary_children(node: TreeNode) -> tuple[Optional[TreeNode], Optional[TreeNode]]:
    return node.left, node.right


def lca_or_none(root: Optional[TreeNode], p: TreeNode,
                q: TreeNode) -> Optional[TreeNode]:
    """Return the LCA of p and q, or None if either one is not in the tree.

    Raise ValueError if a target is None.
    """
    _require_targets(p, q)
    return _search(root, p, q, _binary_children)


def _in_search_tree(start: Optional[TreeNode], target: TreeNode) -> bool:
    node = start
    while node is not None and node is not target:
        if target.val == node.val:
            return False  # same value, but a different node
        node = node.left if target.val < node.val else node.right
    return node is not None


def lca_search_tree(root: Optional[TreeNode], p: TreeNode,
                    q: TreeNode) -> TreeNode:
    """Return the LCA of p and q in a binary search tree with distinct values.

    Raise ValueError if a target is None or is not in the tree.
    """
    _require_targets(p, q)
    small, large = min(p.val, q.val), max(p.val, q.val)
    node = root
    while node is not None:
        if large < node.val:
            node = node.left
        elif small > node.val:
            node = node.right
        else:
            break  # small <= node.val <= large, so the two paths part here
    if node is None or not (_in_search_tree(node, p) and _in_search_tree(node, q)):
        raise ValueError("both targets must be in the tree")
    return node


def lca_nary(root: Optional[NaryNode], p: NaryNode,
             q: NaryNode) -> Optional[NaryNode]:
    """Return the LCA of p and q, or None if either one is not in the tree.

    Skip any child entry that is None. Raise ValueError if a target is None.
    """
    _require_targets(p, q)
    return _search(root, p, q, lambda node: node.children)


def lca_with_parents(p: ParentNode, q: ParentNode) -> Optional[ParentNode]:
    """Return the LCA of p and q, or None if they are in different trees.

    Raise ValueError if a target is None.
    """
    _require_targets(p, q)
    a: Optional[ParentNode] = p
    b: Optional[ParentNode] = q
    # Each pointer walks its own path and then the other one, so both walk the
    # same total distance. In different trees they reach None together.
    while a is not b:
        a = a.parent if a is not None else q
        b = b.parent if b is not None else p
    return a
