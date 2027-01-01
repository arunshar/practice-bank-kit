"""g147: insert numbers and return the value at any rank from the top."""

from __future__ import annotations

import heapq
from bisect import insort


class LargestFinder:
    """A collection of integers that returns the value at any rank from the top."""

    def __init__(self) -> None:
        """Create an empty collection."""
        self._values: list[int] = []  # always sorted from smallest to largest

    def insert(self, num: int) -> None:
        """Add num. Equal values are all kept."""
        insort(self._values, num)

    def findLargest(self, k: int) -> int:
        """Return the value at rank k from the top, where rank 0 is the maximum.

        Raise IndexError unless 0 <= k < the number of values.
        """
        if not 0 <= k < len(self._values):
            raise IndexError(f"no value at rank {k}")
        return self._values[-1 - k]


class _Node:
    """One distinct value, with data about the subtree below it."""

    __slots__ = ("value", "copies", "size", "height", "left", "right")

    def __init__(self, value: int) -> None:
        self.value = value
        self.copies = 1  # how many times the value is present
        self.size = 1  # copies in this node and in both subtrees
        self.height = 1
        self.left: _Node | None = None
        self.right: _Node | None = None


def _size(node: _Node | None) -> int:
    return 0 if node is None else node.size


def _height(node: _Node | None) -> int:
    return 0 if node is None else node.height


def _refresh(node: _Node) -> None:
    """Recompute the size and the height of node from its children."""
    node.size = _size(node.left) + node.copies + _size(node.right)
    node.height = 1 + max(_height(node.left), _height(node.right))


def _rotate_right(node: _Node) -> _Node:
    top = node.left
    node.left, top.right = top.right, node
    _refresh(node)
    _refresh(top)
    return top


def _rotate_left(node: _Node) -> _Node:
    top = node.right
    node.right, top.left = top.left, node
    _refresh(node)
    _refresh(top)
    return top


def _add(node: _Node | None, value: int) -> _Node:
    """Add value below node, and return the new top of this subtree."""
    if node is None:
        return _Node(value)
    if value == node.value:
        node.copies += 1
    elif value < node.value:
        node.left = _add(node.left, value)
    else:
        node.right = _add(node.right, value)
    _refresh(node)
    lean = _height(node.left) - _height(node.right)
    if lean > 1:
        if _height(node.left.left) < _height(node.left.right):
            node.left = _rotate_left(node.left)
        return _rotate_right(node)
    if lean < -1:
        if _height(node.right.right) < _height(node.right.left):
            node.right = _rotate_right(node.right)
        return _rotate_left(node)
    return node


class FastInsertFinder:
    """The same collection for a workload with many inserts, and with remove."""

    def __init__(self) -> None:
        """Create an empty collection."""
        self._root: _Node | None = None

    def insert(self, num: int) -> None:
        """Add num. Equal values are all kept."""
        self._root = _add(self._root, num)

    def remove(self, num: int) -> bool:
        """Remove one copy of num. Return False when there is no copy."""
        path = []
        node = self._root
        while node is not None and node.value != num:
            path.append(node)
            node = node.left if num < node.value else node.right
        if node is None or node.copies == 0:
            return False
        node.copies -= 1  # a node with no copies stays, and every search skips it
        for above in (*path, node):
            above.size -= 1
        return True

    def findLargest(self, k: int) -> int:
        """Return the value at rank k from the top, where rank 0 is the maximum.

        Raise IndexError unless 0 <= k < the number of values.
        """
        node = self._root
        if not 0 <= k < _size(node):
            raise IndexError(f"no value at rank {k}")
        while True:
            larger = _size(node.right)
            if k < larger:
                node = node.right
            elif k < larger + node.copies:
                return node.value
            else:
                k -= larger + node.copies  # skip the right side and this node
                node = node.left


class SmallRangeFinder:
    """The same collection when every value lies in a known small range."""

    def __init__(self, low: int, high: int) -> None:
        """Accept values from low to high, both included.

        Raise ValueError when low is greater than high.
        """
        if low > high:
            raise ValueError("low must not be greater than high")
        self._low = low
        self._slots = high - low + 1
        # Fenwick tree: _tree[i] counts the values in the lowbit(i) slots that end at i.
        self._tree = [0] * (self._slots + 1)
        self._count = 0

    def insert(self, num: int) -> None:
        """Add num. Raise ValueError when num is outside the range."""
        slot = num - self._low + 1
        if not 1 <= slot <= self._slots:
            raise ValueError(f"{num} is outside the range")
        self._count += 1
        while slot <= self._slots:
            self._tree[slot] += 1
            slot += slot & -slot

    def findLargest(self, k: int) -> int:
        """Return the value at rank k from the top, where rank 0 is the maximum.

        Raise IndexError unless 0 <= k < the number of values.
        """
        if not 0 <= k < self._count:
            raise IndexError(f"no value at rank {k}")
        below = self._count - 1 - k  # how many values come before the answer
        slot = 0
        jump = 1 << (self._slots.bit_length() - 1)
        while jump:
            ahead = slot + jump
            if ahead <= self._slots and self._tree[ahead] <= below:
                slot = ahead
                below -= self._tree[ahead]
            jump >>= 1
        return self._low + slot  # the answer is in slot number slot + 1


class FixedRankFinder:
    """The same collection when the rank never changes."""

    def __init__(self, k: int) -> None:
        """Fix the rank k, where rank 0 is the maximum. Raise ValueError when k < 0."""
        if k < 0:
            raise ValueError("k must not be negative")
        self._keep = k + 1
        self._top: list[int] = []  # a min-heap of the k + 1 largest values

    def insert(self, num: int) -> None:
        """Add num. Equal values are all kept."""
        if len(self._top) < self._keep:
            heapq.heappush(self._top, num)
        elif num > self._top[0]:
            heapq.heapreplace(self._top, num)

    def findLargest(self) -> int:
        """Return the value at the fixed rank.

        Raise IndexError when there are not enough values.
        """
        if len(self._top) < self._keep:
            raise IndexError("not enough values")
        return self._top[0]
