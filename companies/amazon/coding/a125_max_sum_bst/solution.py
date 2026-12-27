"""a125: Maximum sum BST in a binary tree."""

from __future__ import annotations

from collections.abc import Iterator
from math import inf
from typing import NamedTuple


class TreeNode:
    """A binary tree node with an integer value and optional left and right children."""

    def __init__(
        self,
        value: int,
        left: TreeNode | None = None,
        right: TreeNode | None = None,
    ) -> None:
        self.value = value
        self.left = left
        self.right = right


class _Summary(NamedTuple):
    """What a parent needs to know about a subtree that is a BST."""

    low: float  # Smallest value. It is an int except for the empty subtree.
    high: float  # Largest value. It is an int except for the empty subtree.
    total: int
    size: int


# The infinities let any value pass the comparison with a missing child.
_EMPTY = _Summary(low=inf, high=-inf, total=0, size=0)


def _children_first(root: TreeNode | None) -> list[TreeNode]:
    """List the nodes in left, right, node order without recursion."""
    order: list[TreeNode] = []
    seen: set[int] = set()
    stack = [root] if root is not None else []
    while stack:
        node = stack.pop()
        if id(node) in seen:
            raise ValueError("a node is reachable twice, so this is not a tree")
        if not isinstance(node.value, int) or isinstance(node.value, bool):
            raise ValueError(f"node values must be integers: {node.value!r}")
        seen.add(id(node))
        order.append(node)
        # The right child is popped first, which gives node, right, left order.
        if node.left is not None:
            stack.append(node.left)
        if node.right is not None:
            stack.append(node.right)
    order.reverse()
    return order


def _combine(
    value: int, left: _Summary | None, right: _Summary | None
) -> _Summary | None:
    """Merge two child summaries. None means that a subtree is not a BST."""
    if left is None or right is None:
        return None
    if not left.high < value < right.low:
        return None
    return _Summary(
        low=min(value, left.low),
        high=max(value, right.high),
        total=left.total + value + right.total,
        size=left.size + 1 + right.size,
    )


def _bst_subtrees(root: TreeNode | None) -> Iterator[tuple[TreeNode, _Summary]]:
    """Yield each node whose subtree is a BST, with the summary of that subtree."""
    summaries: dict[int, _Summary | None] = {}
    for node in _children_first(root):
        # Each child summary is used once, so pop it to release the memory.
        left = _EMPTY if node.left is None else summaries.pop(id(node.left))
        right = _EMPTY if node.right is None else summaries.pop(id(node.right))
        summary = _combine(node.value, left, right)
        summaries[id(node)] = summary
        if summary is not None:
            yield node, summary


def max_sum_bst(root: TreeNode | None) -> int:
    """Return the largest value sum over all subtrees that are BSTs.

    Return 0 for an empty tree, or when no such sum is above 0. Raise ValueError
    for a value that is not an int, or when a node is reachable twice.
    """
    best = 0
    for _, summary in _bst_subtrees(root):
        best = max(best, summary.total)
    return best


def max_sum_nonempty_bst(root: TreeNode | None) -> int:
    """Return the largest value sum over all BST subtrees, even when it is negative.

    Raise ValueError for an empty tree, for a value that is not an int, or when
    a node is reachable twice.
    """
    if root is None:
        raise ValueError("an empty tree has no subtree to choose")
    # A leaf is a BST, so the sequence is never empty here.
    return max(summary.total for _, summary in _bst_subtrees(root))


def largest_bst_size(root: TreeNode | None) -> int:
    """Return the number of nodes in the largest subtree that is a BST.

    Return 0 for an empty tree. Raise ValueError for a value that is not an int,
    or when a node is reachable twice.
    """
    return max((summary.size for _, summary in _bst_subtrees(root)), default=0)


def max_sum_bst_subtree(root: TreeNode | None) -> TreeNode | None:
    """Return the top node of the BST subtree with the largest value sum.

    Return None when no BST subtree has a sum above 0. On a tie, prefer the inner
    subtree when one contains the other, and otherwise the one further left.
    Raise ValueError for a value that is not an int, or when a node is reachable
    twice.
    """
    best_node: TreeNode | None = None
    best_total = 0
    for node, summary in _bst_subtrees(root):
        if summary.total > best_total:  # Strict, so the first tied node stays.
            best_node, best_total = node, summary.total
    return best_node
