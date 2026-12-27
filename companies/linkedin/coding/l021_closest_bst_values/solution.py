"""l021: K values in a binary search tree closest to a target."""

from __future__ import annotations

import math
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


def closest_k_values(root: Optional[TreeNode], target: Number, k: int) -> list[int]:
    """Return the k tree values closest to target, in ascending order.

    When two values are equally close, the smaller one is preferred.
    Raise ValueError when k is below 1 or above the number of nodes, or when
    target is not a finite int or float.
    """
    _check_target(target)
    _check_k(k)
    window: deque[int] = deque()  # the best k values so far, ascending
    stack: list[TreeNode] = []
    node = root
    while node is not None or stack:
        while node is not None:
            stack.append(node)
            node = node.left
        node = stack.pop()
        value = node.val
        if len(window) < k:
            window.append(value)
        elif _smaller_wins(window[0], value, target):
            break  # every later value is at least as large, so it loses too
        else:
            window.popleft()
            window.append(value)
        node = node.right
    if len(window) < k:
        raise ValueError("k is larger than the number of nodes")
    return list(window)


def iter_closest(root: Optional[TreeNode], target: Number) -> Iterator[int]:
    """Return an iterator over all tree values, from the closest to the farthest.

    When two values are equally close, the smaller one comes first. An empty
    tree gives an empty iterator. Raise ValueError at the call, before the
    first value is requested, when target is not a finite int or float.
    """
    _check_target(target)
    return _walk_outward(root, target)


def _walk_outward(root: Optional[TreeNode], target: Number) -> Iterator[int]:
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


def closest_k_values_balanced(
    root: Optional[TreeNode], target: Number, k: int
) -> list[int]:
    """Return the same list as closest_k_values, with the same errors.

    When the tree is balanced and k is small, read only a small part of it.
    """
    _check_target(target)
    _check_k(k)
    nearest = list(islice(iter_closest(root, target), k))
    if len(nearest) < k:
        raise ValueError("k is larger than the number of nodes")
    # Values at or below target arrive in descending order, the rest ascending.
    lower = [value for value in nearest if value <= target]
    upper = [value for value in nearest if value > target]
    lower.reverse()
    return lower + upper


class RepeatedClosest:
    """Answers many (target, k) queries about one tree that does not change."""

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

    def query(self, target: Number, k: int) -> list[int]:
        """Return the same list as closest_k_values, with the same errors."""
        _check_target(target)
        _check_k(k)
        values = self._values
        if k > len(values):
            raise ValueError("k is larger than the number of nodes")
        # Find the first start whose left end beats the value just past its end.
        low, high = 0, len(values) - k
        while low < high:
            middle = (low + high) // 2
            if _smaller_wins(values[middle], values[middle + k], target):
                high = middle
            else:
                low = middle + 1
        return values[low : low + k]
