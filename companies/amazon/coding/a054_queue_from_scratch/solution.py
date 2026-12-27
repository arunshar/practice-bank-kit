"""Reference solution for a054: a queue built by hand, with deletion methods."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any


class _Node:
    """One queued value and a link to the node behind it."""

    __slots__ = ("value", "next")

    def __init__(self, value: Any) -> None:
        self.value = value
        self.next: _Node | None = None


class ManualQueue:
    """A first-in, first-out queue that uses no native data structure."""

    def __init__(self) -> None:
        # Invariant: the queue is empty exactly when head and tail are both
        # None. Otherwise tail is reachable from head and tail.next is None.
        self._head: _Node | None = None
        self._tail: _Node | None = None
        self._size = 0

    # ----- base problem -----

    def enqueue(self, value: Any) -> None:
        """Add value at the back of the queue."""
        node = _Node(value)
        if self._tail is None:
            self._head = node
        else:
            self._tail.next = node
        self._tail = node
        self._size += 1

    def dequeue(self) -> Any:
        """Remove and return the front value. Raise IndexError when empty."""
        node = self._head
        if node is None:
            raise IndexError("dequeue from an empty queue")
        self._unlink(None, node)
        return node.value

    def peek(self) -> Any:
        """Return the front value and keep it. Raise IndexError when empty."""
        if self._head is None:
            raise IndexError("peek at an empty queue")
        return self._head.value

    def is_empty(self) -> bool:
        """Return True when the queue holds no values."""
        return self._head is None

    def __len__(self) -> int:
        """Return the number of values in the queue."""
        return self._size

    def __iter__(self) -> Iterator[Any]:
        """Yield the values from front to back and leave the queue unchanged."""
        node = self._head
        while node is not None:
            yield node.value
            node = node.next

    # ----- deletion by value -----

    def delete(self, x: Any) -> bool:
        """Remove the value equal to x that is nearest the front.

        Return True when a value was removed and False when nothing matched.
        """
        previous: _Node | None = None
        node = self._head
        while node is not None:
            if node.value == x:
                self._unlink(previous, node)
                return True
            previous = node
            node = node.next
        return False

    def delete_all(self, x: Any) -> int:
        """Remove every value equal to x and return the number removed."""
        return self._remove_matches_after(None, x)

    # ----- duplicates -----

    def remove_all_duplicates(self) -> int:
        """Keep only the copy nearest the front for each value.

        Return the number of values removed.
        """
        removed = 0
        keeper = self._head
        while keeper is not None:
            removed += self._remove_matches_after(keeper, keeper.value)
            keeper = keeper.next
        return removed

    def remove_repeated_values(self) -> int:
        """Remove every copy of each value that occurs more than once.

        Return the number of values removed.
        """
        removed = 0
        previous: _Node | None = None
        node = self._head
        while node is not None:
            later_copies = self._remove_matches_after(node, node.value)
            following = node.next  # Read this only after the later copies left.
            if later_copies > 0:
                self._unlink(previous, node)
                removed += later_copies + 1
            else:
                previous = node
            node = following
        return removed

    # ----- pointer helpers -----

    def _unlink(self, previous: _Node | None, node: _Node) -> None:
        """Take node out. previous is the node before it, or None at the head.

        This is the only place that removes a node, so head, tail and size are
        repaired in one spot.
        """
        if previous is None:
            self._head = node.next
        else:
            previous.next = node.next
        if node is self._tail:
            self._tail = previous
        node.next = None
        self._size -= 1

    def _remove_matches_after(self, start: _Node | None, x: Any) -> int:
        """Remove each value equal to x behind start, or anywhere if None."""
        removed = 0
        previous = start
        node = self._head if start is None else start.next
        while node is not None:
            following = node.next  # _unlink clears node.next, so save it first.
            if node.value == x:
                self._unlink(previous, node)  # previous stays where it is.
                removed += 1
            else:
                previous = node
            node = following
        return removed


class ContainerAssistedQueue(ManualQueue):
    """The same queue, for the case where native helper containers are allowed.

    The two duplicate methods have the same results as in ManualQueue. They
    raise TypeError, and change nothing, when a stored value is unhashable.
    """

    def remove_all_duplicates(self) -> int:
        """Keep only the copy nearest the front for each value.

        Return the number of values removed.
        """
        self._require_hashable()
        seen: set[Any] = set()
        removed = 0
        previous: _Node | None = None
        node = self._head
        while node is not None:
            following = node.next
            value = node.value
            # A set also matches by identity, so one NaN object stored twice
            # would look like a duplicate. The self-comparison prevents that.
            if value in seen and value == value:
                self._unlink(previous, node)
                removed += 1
            else:
                seen.add(value)
                previous = node
            node = following
        return removed

    def remove_repeated_values(self) -> int:
        """Remove every copy of each value that occurs more than once.

        Return the number of values removed.
        """
        self._require_hashable()
        counts: dict[Any, int] = {}
        for value in self:
            counts[value] = counts.get(value, 0) + 1
        removed = 0
        previous: _Node | None = None
        node = self._head
        while node is not None:
            following = node.next
            value = node.value
            if counts[value] > 1 and value == value:
                self._unlink(previous, node)
                removed += 1
            else:
                previous = node
            node = following
        return removed

    def _require_hashable(self) -> None:
        # Check everything first, so a failure cannot leave half of the work.
        for value in self:
            hash(value)
