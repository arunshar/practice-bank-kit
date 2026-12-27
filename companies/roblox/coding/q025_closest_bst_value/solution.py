"""q025: Closest value in a binary search tree."""

from __future__ import annotations

import math
from bisect import bisect_right
from collections import deque
from itertools import islice
from typing import Iterator, Optional, Sequence, Union

Number = Union[int, float]


class TreeNode:
    """One tree node with an integer `val` and optional `left` and `right` children."""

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


def _check_target(target: Number) -> None:
    if isinstance(target, bool) or not isinstance(target, (int, float)):
        raise ValueError(f"target must be a real number, got {target!r}")
    if isinstance(target, float) and not math.isfinite(target):
        raise ValueError("target must be finite")


def _check_k(k: int) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError(f"k must be an integer of at least 1, got {k!r}")


def _smaller_wins(small: int, large: int, target: Number) -> bool:
    """For small <= large, say whether small is at least as close to target.

    small wins when target is at or below the midpoint of the two values.
    Doubling the target avoids a division, and it also avoids the rounding
    that abs(value - target) suffers. Python compares int with float exactly.
    """
    return small + large >= 2 * target


def build_tree(level_order: Sequence[Optional[int]]) -> Optional[TreeNode]:
    """Return the root of the tree that a level-order list describes.

    None marks a missing node. Each real node, in list order, takes the next
    two entries as its left and right children, and missing entries at the end
    count as None. Return None for an empty tree. Raise ValueError for an entry
    that is neither an integer nor None, or for an entry that has no parent.
    """
    for entry in level_order:
        if entry is not None and (isinstance(entry, bool) or not isinstance(entry, int)):
            raise ValueError(f"every entry must be an integer or None, got {entry!r}")
    if not level_order or level_order[0] is None:
        if len(level_order) > 1:
            raise ValueError("the list has entries below a missing root")
        return None

    root = TreeNode(level_order[0])
    waiting = deque([root])
    position = 1
    while waiting and position < len(level_order):
        parent = waiting.popleft()
        for side in ("left", "right"):
            if position < len(level_order):
                entry = level_order[position]
                position += 1
                if entry is not None:
                    child = TreeNode(entry)
                    setattr(parent, side, child)
                    waiting.append(child)
    if position < len(level_order):
        raise ValueError("the list has entries that belong to no node")
    return root


def _neighbors(
    root: Optional[TreeNode], target: Number
) -> tuple[Optional[int], Optional[int]]:
    """Find the largest value <= target and the smallest value > target.

    One walk down from the root meets both. Going right means that every
    skipped value is at most node.val, so node.val is the best lower value so
    far. Going left is the mirror image.
    """
    lower: Optional[int] = None
    upper: Optional[int] = None
    node = root
    while node is not None:
        if node.val == target:
            return node.val, None  # distance 0 cannot be beaten or tied
        if node.val < target:
            lower = node.val
            node = node.right
        else:
            upper = node.val
            node = node.left
    return lower, upper


def _pick(lower: Optional[int], upper: Optional[int], target: Number) -> int:
    """Choose between the two neighbors of target. Either one may be missing."""
    if lower is None:
        if upper is None:
            raise ValueError("the tree is empty")
        return upper
    if upper is None or _smaller_wins(lower, upper, target):
        return lower
    return upper


def closest_value(root: Optional[TreeNode], target: Number) -> int:
    """Return the tree value closest to target.

    When two values are equally close, return the smaller one. Raise
    ValueError when the tree is empty or target is not a finite int or float.
    """
    _check_target(target)
    lower, upper = _neighbors(root, target)
    return _pick(lower, upper, target)


def closest_values_tied(root: Optional[TreeNode], target: Number) -> list[int]:
    """Return every distinct tree value at the smallest distance from target.

    The list is in ascending order and holds one or two values. Raise
    ValueError for the same inputs as closest_value.
    """
    _check_target(target)
    lower, upper = _neighbors(root, target)
    if lower is not None and upper is not None and lower + upper == 2 * target:
        return [lower, upper]
    return [_pick(lower, upper, target)]


def _walk_outward(root: Optional[TreeNode], target: Number) -> Iterator[int]:
    """Yield values from the closest to the farthest, smaller first on a tie."""
    # The top of `below` is the largest unused value <= target.
    # The top of `above` is the smallest unused value > target.
    below: list[TreeNode] = []
    above: list[TreeNode] = []
    node = root
    while node is not None:
        if node.val <= target:
            below.append(node)
            node = node.right
        else:
            above.append(node)
            node = node.left

    while below or above:
        take_below = bool(below) and (
            not above or _smaller_wins(below[-1].val, above[-1].val, target)
        )
        if take_below:
            taken = below.pop()
            yield taken.val
            # The next smaller value is the rightmost node of the left subtree,
            # or the node that is now on top when that subtree is empty.
            node = taken.left
            while node is not None:
                below.append(node)
                node = node.right
        else:
            taken = above.pop()
            yield taken.val
            node = taken.right
            while node is not None:
                above.append(node)
                node = node.left


def closest_k_values(root: Optional[TreeNode], target: Number, k: int) -> list[int]:
    """Return the k tree values closest to target, in ascending order.

    When two values are equally close, the smaller one is preferred.
    Raise ValueError when k is not an integer from 1 to the number of nodes,
    or when target is not a finite int or float.
    """
    _check_target(target)
    _check_k(k)
    nearest = list(islice(_walk_outward(root, target), k))
    if len(nearest) < k:
        raise ValueError("k is larger than the number of nodes")
    # Values at or below target arrive in descending order, the rest ascending.
    lower = [value for value in nearest if value <= target]
    upper = [value for value in nearest if value > target]
    lower.reverse()
    return lower + upper


class RepeatedClosest:
    """Answers many closest-value queries about one tree that does not change."""

    def __init__(self, root: Optional[TreeNode]) -> None:
        """Prepare for queries on the tree under root. The tree may be empty."""
        self._values: list[int] = []
        stack: list[TreeNode] = []
        node = root
        while node is not None or stack:
            while node is not None:
                stack.append(node)
                node = node.left
            node = stack.pop()
            self._values.append(node.val)
            node = node.right

    def query(self, target: Number) -> int:
        """Return the same value as closest_value, with the same errors."""
        _check_target(target)
        split = bisect_right(self._values, target)  # count of values <= target
        lower = self._values[split - 1] if split > 0 else None
        upper = self._values[split] if split < len(self._values) else None
        return _pick(lower, upper, target)
