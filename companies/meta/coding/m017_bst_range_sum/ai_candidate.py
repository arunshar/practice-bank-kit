"""Sums and averages over a value range in a binary search tree.

The one-shot functions walk the tree iteratively, so deep chains are safe.
FixedTreeRanges flattens the tree once and answers each query with two binary
searches over prefix sums.
"""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from itertools import accumulate
from typing import Iterator, Optional


class TreeNode:
    """A binary tree node with an integer value and two optional children."""

    def __init__(self, val: int, left: Optional[TreeNode] = None,
                 right: Optional[TreeNode] = None) -> None:
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        # Show one value only, so that printing a deep tree never recurses.
        return f"TreeNode({self.val})"


def _in_order(root: Optional[TreeNode]) -> Iterator[int]:
    """Yield the values of the tree in ascending order."""
    stack: list[TreeNode] = []
    node = root
    while stack or node is not None:
        while node is not None:
            stack.append(node)
            node = node.left
        node = stack.pop()
        yield node.val
        node = node.right


def _validate(root: Optional[TreeNode]) -> None:
    """Raise ValueError when a value falls outside the bounds set by its ancestors."""
    stack: list[tuple[Optional[TreeNode], Optional[int], Optional[int]]] = [(root, None, None)]
    while stack:
        node, lower, upper = stack.pop()
        if node is None:
            continue
        value = node.val
        if lower is not None and value < lower:
            raise ValueError(f"not a search tree: {value} is on the right of {lower}")
        if upper is not None and value >= upper:
            raise ValueError(f"not a search tree: {value} is on the left of {upper}")
        stack.append((node.left, lower, value))
        stack.append((node.right, value, upper))


def range_sum(root: Optional[TreeNode], low: int, high: int) -> int:
    """Return the sum of all node values v with low <= v <= high."""
    total = 0
    stack = [root]
    while stack:
        node = stack.pop()
        if node is None:
            continue
        value = node.val
        if value < low:
            stack.append(node.right)
        elif value > high:
            stack.append(node.left)
        else:
            total += value
            stack.append(node.left)
            stack.append(node.right)
    return total


def range_average(root: Optional[TreeNode], low: int, high: int) -> Optional[float]:
    """Return the mean of all node values v with low <= v <= high, or None if there are none."""
    total = count = 0
    for value in _in_order(root):
        if value > high:
            break
        if value >= low:
            total += value
            count += 1
    return total / count if count else None


class FixedTreeRanges:
    """Answers many range queries on one tree, as it was at construction time."""

    def __init__(self, root: Optional[TreeNode]) -> None:
        """Flatten the tree, or raise ValueError when it is not a valid search tree."""
        _validate(root)
        self._values = list(_in_order(root))
        self._prefix = list(accumulate(self._values, initial=0))

    def _bounds(self, low: int, high: int) -> tuple[int, int]:
        """Return (start, stop) so that _values[start:stop] holds the values in range."""
        return bisect_left(self._values, low), bisect_right(self._values, high)

    def range_sum(self, low: int, high: int) -> int:
        """Return the sum of all values v with low <= v <= high."""
        start, stop = self._bounds(low, high)
        return self._prefix[stop] - self._prefix[start]

    def range_average(self, low: int, high: int) -> Optional[float]:
        """Return the mean of all values v with low <= v <= high, or None if there are none."""
        start, stop = self._bounds(low, high)
        if start == stop:
            return None
        return (self._prefix[stop] - self._prefix[start]) / (stop - start)
