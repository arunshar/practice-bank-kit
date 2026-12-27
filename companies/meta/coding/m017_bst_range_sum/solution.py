"""Reference solution for m017: sums and averages over a value range in a search tree.

Every traversal uses an explicit stack. A tree of 20,000 nodes can be one long chain,
and Python's default recursion limit is 1000.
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


def _values_in_range(root: Optional[TreeNode], low: int, high: int) -> Iterator[int]:
    """Yield each value v with low <= v <= high, in no particular order."""
    stack = [root]
    while stack:
        node = stack.pop()
        if node is None:
            continue
        value = node.val
        if value < low:
            # Everything on the left is smaller still, so only the right can help.
            stack.append(node.right)
        elif value > high:
            # Everything on the right is larger still, so only the left can help.
            stack.append(node.left)
        else:
            yield value
            stack.append(node.right)
            stack.append(node.left)


def _values_in_order(root: Optional[TreeNode]) -> Iterator[int]:
    """Yield every value of the tree from left to right."""
    stack: list[TreeNode] = []
    node = root
    while stack or node is not None:
        while node is not None:
            stack.append(node)
            node = node.left
        node = stack.pop()
        yield node.val
        node = node.right


def range_sum(root: Optional[TreeNode], low: int, high: int) -> int:
    """Return the sum of all node values v with low <= v <= high.

    Return 0 when no value is in the range, which includes low > high.
    """
    return sum(_values_in_range(root, low, high))


def range_average(root: Optional[TreeNode], low: int, high: int) -> Optional[float]:
    """Return the mean of all node values v with low <= v <= high, as a float.

    Return None when no value is in the range, which includes low > high.
    """
    total = count = 0
    for value in _values_in_range(root, low, high):
        total += value
        count += 1
    return total / count if count else None


class FixedTreeRanges:
    """Answers many range questions about one tree, as it was at construction time."""

    def __init__(self, root: Optional[TreeNode]) -> None:
        """Raise ValueError when the tree breaks the search order or repeats a value."""
        self._values = list(_values_in_order(root))
        for smaller, larger in zip(self._values, self._values[1:]):
            if smaller >= larger:
                raise ValueError(f"not a search tree: {smaller} comes before {larger}")
        # _prefix[i] is the sum of the i smallest values, so _prefix[0] is 0.
        self._prefix = list(accumulate(self._values, initial=0))

    def _slice(self, low: int, high: int) -> tuple[int, int]:
        """Return (start, stop) so that _values[start:stop] is the in-range part."""
        start = bisect_left(self._values, low)
        stop = bisect_right(self._values, high)
        # With low > high, stop can fall before start, so clamp to an empty slice.
        return start, max(start, stop)

    def range_sum(self, low: int, high: int) -> int:
        """Return the sum of all values v with low <= v <= high, or 0 when there is none."""
        start, stop = self._slice(low, high)
        return self._prefix[stop] - self._prefix[start]

    def range_average(self, low: int, high: int) -> Optional[float]:
        """Return the mean of all values v with low <= v <= high, or None when there is none."""
        start, stop = self._slice(low, high)
        if start == stop:
            return None
        return (self._prefix[stop] - self._prefix[start]) / (stop - start)
