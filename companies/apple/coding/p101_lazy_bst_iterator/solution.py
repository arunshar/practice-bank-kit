"""p101: hand out the values of a binary search tree in inorder, on demand."""

import threading
from typing import Optional


class TreeNode:
    """A binary tree node with a value and two optional children."""

    def __init__(
        self,
        val: int = 0,
        left: Optional["TreeNode"] = None,
        right: Optional["TreeNode"] = None,
    ) -> None:
        self.val = val
        self.left = left
        self.right = right


class BSTIterator:
    """Return the values of a binary search tree one at a time, smallest first."""

    def __init__(self, root: Optional[TreeNode]) -> None:
        """Start just before the smallest value. None means an empty tree."""
        # Nodes whose value and right subtree are still waiting. The top is next.
        self._pending: list[TreeNode] = []
        self._descend(root)

    def _descend(self, node: Optional[TreeNode]) -> None:
        while node is not None:
            self._pending.append(node)
            node = node.left

    def hasNext(self) -> bool:
        """Return True if a value is left."""
        return bool(self._pending)

    def next(self) -> int:
        """Move forward and return that value. Raise StopIteration at the end."""
        if not self._pending:
            raise StopIteration("no value is left")
        node = self._pending.pop()
        self._descend(node.right)
        return node.val


class PeekingBSTIterator(BSTIterator):
    """A BSTIterator that can also show the coming value."""

    def peek(self) -> int:
        """Return what next() would return, without moving."""
        if not self._pending:
            raise StopIteration("no value is left")
        return self._pending[-1].val


class DescendingBSTIterator:
    """Return the values of a binary search tree one at a time, largest first."""

    def __init__(self, root: Optional[TreeNode]) -> None:
        """Start just before the largest value. None means an empty tree."""
        self._pending: list[TreeNode] = []
        self._descend(root)

    def _descend(self, node: Optional[TreeNode]) -> None:
        while node is not None:
            self._pending.append(node)
            node = node.right

    def hasNext(self) -> bool:
        """Return True if a value is left."""
        return bool(self._pending)

    def next(self) -> int:
        """Move forward and return that value. Raise StopIteration at the end."""
        if not self._pending:
            raise StopIteration("no value is left")
        node = self._pending.pop()
        self._descend(node.left)
        return node.val


class ThreadSafeBSTIterator:
    """A smallest-first iterator that several threads may share."""

    def __init__(self, root: Optional[TreeNode]) -> None:
        """Start just before the smallest value. None means an empty tree."""
        self._inner = BSTIterator(root)
        self._lock = threading.Lock()

    def hasNext(self) -> bool:
        """Return True if a value was left at the moment of the call."""
        with self._lock:
            return self._inner.hasNext()

    def next(self) -> int:
        """Move forward and return that value. Raise StopIteration at the end."""
        with self._lock:
            return self._inner.next()

    def try_next(self) -> Optional[int]:
        """Take the next value in one step, or return None if none is left."""
        # Testing and taking share one lock hold, so no thread can slip between.
        with self._lock:
            return self._inner.next() if self._inner.hasNext() else None
