"""u115: kth smallest value in a binary search tree, with three changed contracts."""

from __future__ import annotations

from typing import Optional


class TreeNode:
    """A tree node with the fields val, left and right."""

    def __init__(
        self,
        val: int = 0,
        left: Optional[TreeNode] = None,
        right: Optional[TreeNode] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right

    def __repr__(self) -> str:
        return f"TreeNode({self.val})"


def _require_positive(k: int) -> None:
    """Raise ValueError when k is below the first rank."""
    if k < 1:
        raise ValueError("k must be at least 1")


def kth_smallest(root: Optional[TreeNode], k: int) -> int:
    """Return the kth smallest value in the binary search tree, where k starts at 1.

    Raise ValueError when k is less than 1 or greater than the number of nodes.
    """
    _require_positive(k)
    remaining = k
    waiting: list[TreeNode] = []  # nodes whose left subtree is in progress
    node = root
    while node is not None or waiting:
        while node is not None:  # go to the smallest value not yet visited
            waiting.append(node)
            node = node.left
        node = waiting.pop()  # visit: every smaller value was visited before
        remaining -= 1
        if remaining == 0:
            return node.val
        node = node.right
    raise ValueError("k is greater than the number of nodes")


def kth_largest(root: Optional[TreeNode], k: int) -> int:
    """Return the kth largest value in the binary search tree, where k starts at 1.

    Raise ValueError when k is less than 1 or greater than the number of nodes.
    """
    _require_positive(k)
    remaining = k
    waiting: list[TreeNode] = []
    node = root
    while node is not None or waiting:
        while node is not None:  # the mirror image: go to the largest value first
            waiting.append(node)
            node = node.right
        node = waiting.pop()
        remaining -= 1
        if remaining == 0:
            return node.val
        node = node.left
    raise ValueError("k is greater than the number of nodes")


def kth_smallest_low_memory(root: Optional[TreeNode], k: int) -> int:
    """Return the kth smallest value in the binary search tree, where k starts at 1.

    Use only a fixed number of extra variables. The tree has its original shape when
    the function returns or raises. Raise ValueError when k is less than 1 or greater
    than the number of nodes.
    """
    _require_positive(k)
    visited = 0
    answer: Optional[int] = None
    node = root
    while node is not None:
        if node.left is not None:
            # Find the node that comes just before this one in sorted order.
            before = node.left
            while before.right is not None and before.right is not node:
                before = before.right
            if before.right is node:
                before.right = None  # second arrival: the left side is done
            elif answer is None:
                before.right = node  # temporary link back up to this node
                node = node.left
                continue
            # With the answer known, a left side without a link needs no visit.
        visited += 1
        if visited == k:
            # Links above this node still exist, so the loop goes on. From here it
            # only moves right, adds no link, and removes the links that it meets.
            answer = node.val
        node = node.right  # a real child or a temporary link
    if answer is None:
        raise ValueError("k is greater than the number of nodes")
    return answer


class _CountedNode:
    """A search tree node that also knows how many nodes its subtree holds."""

    __slots__ = ("value", "left", "right", "size")

    def __init__(self, value: int) -> None:
        self.value = value
        self.left: Optional[_CountedNode] = None
        self.right: Optional[_CountedNode] = None
        self.size = 1


def _size(node: Optional[_CountedNode]) -> int:
    """Return the number of nodes under node, with 0 for None."""
    return 0 if node is None else node.size


class RankedSet:
    """A set of integers that can return its kth smallest value."""

    # The tree does not rebalance itself, so each operation costs O(height).

    def __init__(self) -> None:
        """Create an empty set."""
        self._root: Optional[_CountedNode] = None

    def __len__(self) -> int:
        """Return the number of values in the set."""
        return _size(self._root)

    def add(self, value: int) -> bool:
        """Add value. Return True if it is new and False if it was already there."""
        path: list[_CountedNode] = []
        node = self._root
        while node is not None:
            if value == node.value:
                return False  # no count has changed yet
            path.append(node)
            node = node.left if value < node.value else node.right
        new = _CountedNode(value)
        if not path:
            self._root = new
        elif value < path[-1].value:
            path[-1].left = new
        else:
            path[-1].right = new
        for above in path:
            above.size += 1
        return True

    def remove(self, value: int) -> bool:
        """Remove value. Return True if it was there and False if it was not."""
        path: list[_CountedNode] = []
        node = self._root
        while node is not None and node.value != value:
            path.append(node)
            node = node.left if value < node.value else node.right
        if node is None:
            return False  # no count has changed yet
        if node.left is not None and node.right is not None:
            # Copy the next larger value here, then delete the node that held it.
            target = node
            path.append(node)
            node = node.right
            while node.left is not None:
                path.append(node)
                node = node.left
            target.value = node.value
        # Now node has at most one child, which takes its place.
        child = node.left if node.left is not None else node.right
        if not path:
            self._root = child
        elif path[-1].left is node:
            path[-1].left = child
        else:
            path[-1].right = child
        for above in path:
            above.size -= 1
        return True

    def kth(self, k: int) -> int:
        """Return the kth smallest value, where k starts at 1.

        Raise ValueError when k is less than 1 or greater than the number of values.
        """
        if not 1 <= k <= len(self):
            raise ValueError("k must be between 1 and the number of values")
        node = self._root
        while True:
            smaller = _size(node.left)
            if k <= smaller:
                node = node.left
            elif k == smaller + 1:
                return node.value
            else:
                k -= smaller + 1  # skip the left side and this node
                node = node.right
