"""p105: a linked list that many threads can share.

SharedList gives every node its own lock and walks the list hand over hand:
a thread takes the next node's lock before it gives up the one it holds.
OneLockList is the comparison design with a single lock for the whole list.
"""

from __future__ import annotations

import threading
from typing import Any, List, Optional


def _check_index(index: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(index, bool) or not isinstance(index, int) or index < 0:
        raise ValueError(f"index must be a non-negative int, got {index!r}")


def _matches(stored: Any, wanted: Any) -> bool:
    return stored is wanted or bool(stored == wanted)


class _Node:
    __slots__ = ("value", "next", "lock")

    def __init__(self, value: Any, next_node: Optional["_Node"]) -> None:
        self.value = value
        self.next = next_node
        # A node's lock guards its `next` pointer.
        self.lock = threading.Lock()


class SharedList:
    """A linked list that is safe to use from many threads."""

    def __init__(self) -> None:
        # Two sentinel nodes hold no value and are never removed.
        self._tail = _Node(None, None)
        self._head = _Node(None, self._tail)

    def insert(self, value: Any, index: int = 0) -> None:
        """Put value at position index, where 0 is the front.

        Raise ValueError for a bad index and IndexError for one past the back.
        """
        _check_index(index)
        pred = self._head
        pred.lock.acquire()
        try:
            for _ in range(index):
                nxt = pred.next
                if nxt is self._tail:
                    raise IndexError("index is past the back of the list")
                nxt.lock.acquire()  # take the next lock first
                pred.lock.release()  # then give up the old one
                pred = nxt
            # Only pred.next changes, and pred's lock guards it.
            pred.next = _Node(value, pred.next)
        finally:
            pred.lock.release()

    def delete(self, value: Any) -> bool:
        """Remove the first matching item and return whether one was removed."""
        pred = self._head
        pred.lock.acquire()
        cur = pred.next
        cur.lock.acquire()
        try:
            while cur is not self._tail:
                if _matches(cur.value, value):
                    # pred: we change its pointer. cur: nobody stands on it.
                    pred.next = cur.next
                    return True
                nxt = cur.next
                nxt.lock.acquire()
                pred.lock.release()
                pred, cur = cur, nxt
            return False
        finally:
            cur.lock.release()
            pred.lock.release()

    def read(self) -> List[Any]:
        """Return all values from front to back as they stood at one moment."""
        values: List[Any] = []
        node = self._head
        node.lock.acquire()
        try:
            while True:
                nxt = node.next
                nxt.lock.acquire()
                node.lock.release()
                node = nxt
                if node is self._tail:
                    return values
                values.append(node.value)
        finally:
            node.lock.release()


class OneLockList:
    """A thread-safe linked list in which only one call runs at a time."""

    def __init__(self) -> None:
        self._head = _Node(None, None)
        self._guard = threading.Lock()

    def insert(self, value: Any, index: int = 0) -> None:
        """Put value at position index, where 0 is the front.

        Raise ValueError for a bad index and IndexError for one past the back.
        """
        _check_index(index)
        with self._guard:
            pred = self._head
            for _ in range(index):
                if pred.next is None:
                    raise IndexError("index is past the back of the list")
                pred = pred.next
            pred.next = _Node(value, pred.next)

    def delete(self, value: Any) -> bool:
        """Remove the first matching item and return whether one was removed."""
        with self._guard:
            pred = self._head
            while pred.next is not None:
                if _matches(pred.next.value, value):
                    pred.next = pred.next.next
                    return True
                pred = pred.next
            return False

    def read(self) -> List[Any]:
        """Return all values from front to back as they stood at one moment."""
        with self._guard:
            values: List[Any] = []
            node = self._head.next
            while node is not None:
                values.append(node.value)
                node = node.next
            return values
