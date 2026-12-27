"""Reference solution: root-to-leaf path with the smallest sum."""
from __future__ import annotations

from typing import Optional


class TreeNode:
    """A binary tree node with an integer value and two optional children.

    Raise ValueError when the value is not an integer.
    """

    def __init__(self, val: int, left: Optional[TreeNode] = None,
                 right: Optional[TreeNode] = None) -> None:
        # bool is a subclass of int, so it needs its own check.
        if isinstance(val, bool) or not isinstance(val, int):
            raise ValueError(f"node value must be an integer, got {val!r}")
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        # Show one value only, so that printing a deep tree never recurses.
        return f"TreeNode({self.val})"


# One visited node: its value and the index of its parent's record.
_Record = tuple[int, int]
# One leaf: the index of its record and the sum of its root-to-leaf path.
_Leaf = tuple[int, int]

_NO_PARENT = -1


def _scan(root: Optional[TreeNode]) -> tuple[list[_Record], list[_Leaf]]:
    """Visit each node once. Leaves come out from left to right."""
    records: list[_Record] = []
    leaves: list[_Leaf] = []
    # An explicit stack is used, because a chain of 10^5 nodes would pass
    # Python's default recursion limit of 1000.
    # Each entry is (node, index of the parent record, sum above the node).
    stack = [(root, _NO_PARENT, 0)] if root is not None else []
    while stack:
        node, parent, sum_above = stack.pop()
        index = len(records)
        records.append((node.val, parent))
        total = sum_above + node.val
        if node.left is None and node.right is None:
            leaves.append((index, total))
            continue
        # Push right first, so that the left subtree is popped first.
        if node.right is not None:
            stack.append((node.right, index, total))
        if node.left is not None:
            stack.append((node.left, index, total))
    return records, leaves


def _path_to(records: list[_Record], index: int) -> list[int]:
    """Follow parent indices up from one record, then reverse the values."""
    path: list[int] = []
    while index != _NO_PARENT:
        value, index = records[index]
        path.append(value)
    path.reverse()
    return path


def min_sum_path(root: Optional[TreeNode]) -> list[int]:
    """Return the values, root first, on a root-to-leaf path of smallest sum.

    Any one of the tied paths is correct. Return [] for an empty tree.
    """
    records, leaves = _scan(root)
    if not leaves:
        return []
    # min keeps the first of equal items, so a tie goes to the leftmost leaf.
    best_index, _ = min(leaves, key=lambda leaf: leaf[1])
    return _path_to(records, best_index)


def all_min_sum_paths(root: Optional[TreeNode]) -> list[list[int]]:
    """Return every root-to-leaf path of smallest sum, by leaf left to right.

    Each path lists its values with the root first. Return [] for an empty tree.
    """
    records, leaves = _scan(root)
    if not leaves:
        return []
    best = min(total for _, total in leaves)
    return [_path_to(records, index) for index, total in leaves if total == best]


def has_path_with_sum(root: Optional[TreeNode], target: int) -> bool:
    """Return True when some root-to-leaf path sums to target, else False.

    An empty tree has no path, so it returns False for every target.
    """
    _, leaves = _scan(root)
    return any(total == target for _, total in leaves)
