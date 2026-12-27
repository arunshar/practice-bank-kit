"""f067: min stack, with the coded variants and follow-ups.

Base problem:  MinStack
Variants:      LeanMinStack, SingleSlotMinStack, PopMinStack
Follow-ups:    MinQueue, window_minimums

Shared rules: values are Python ints (bool is rejected with TypeError), and reading or
removing from an empty structure raises IndexError.
"""
from __future__ import annotations

import heapq
from typing import Sequence


def _check_int(value: int) -> int:
    """Return value unchanged, or raise TypeError when it is not a plain int."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"expected an int, got {value!r}")
    return value


# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------


class MinStack:
    """Stack of ints that also reports its smallest value."""

    def __init__(self) -> None:
        # Each entry is (value, minimum of this entry and everything below it).
        self._items: list[tuple[int, int]] = []

    def push(self, value: int) -> None:
        """Put value on top."""
        _check_int(value)
        smallest = min(value, self._items[-1][1]) if self._items else value
        self._items.append((value, smallest))

    def pop(self) -> int:
        """Remove and return the top value. Raise IndexError when empty."""
        if not self._items:
            raise IndexError("pop from an empty stack")
        return self._items.pop()[0]

    def top(self) -> int:
        """Return the top value without removing it. Raise IndexError when empty."""
        if not self._items:
            raise IndexError("top of an empty stack")
        return self._items[-1][0]

    def getMin(self) -> int:
        """Return the smallest stored value. Raise IndexError when empty."""
        if not self._items:
            raise IndexError("minimum of an empty stack")
        return self._items[-1][1]


# ---------------------------------------------------------------------------
# Variant 1: fewer extra records
# ---------------------------------------------------------------------------


class LeanMinStack:
    """Same contract as MinStack, and it also reports how many extra records it holds."""

    def __init__(self) -> None:
        self._values: list[int] = []
        # Each record is (minimum, index of the entry that set it). A record is written only
        # for a strictly smaller value, so equal values share the oldest record.
        self._records: list[tuple[int, int]] = []

    def push(self, value: int) -> None:
        """Put value on top."""
        _check_int(value)
        if not self._records or value < self._records[-1][0]:
            self._records.append((value, len(self._values)))
        self._values.append(value)

    def pop(self) -> int:
        """Remove and return the top value. Raise IndexError when empty."""
        if not self._values:
            raise IndexError("pop from an empty stack")
        value = self._values.pop()
        # After the pop, len(_values) is the index that the removed entry had.
        if self._records[-1][1] == len(self._values):
            self._records.pop()
        return value

    def top(self) -> int:
        """Return the top value without removing it. Raise IndexError when empty."""
        if not self._values:
            raise IndexError("top of an empty stack")
        return self._values[-1]

    def getMin(self) -> int:
        """Return the smallest stored value. Raise IndexError when empty."""
        if not self._records:
            raise IndexError("minimum of an empty stack")
        return self._records[-1][0]

    def extra_records(self) -> int:
        """Return the number of records held now besides the values themselves."""
        return len(self._records)


# ---------------------------------------------------------------------------
# Variant 2: one integer per entry
# ---------------------------------------------------------------------------


class SingleSlotMinStack:
    """Same contract as MinStack, with one stored int per entry and one int for the whole stack."""

    def __init__(self) -> None:
        # Each slot is value minus the minimum of everything below it. A negative slot means
        # that this entry set a new minimum. The bottom slot is 0.
        self._slots: list[int] = []
        self._minimum = 0  # meaningful only while the stack is not empty

    def push(self, value: int) -> None:
        """Put value on top."""
        _check_int(value)
        if not self._slots:
            self._slots.append(0)
            self._minimum = value
            return
        difference = value - self._minimum
        self._slots.append(difference)
        if difference < 0:
            self._minimum = value

    def pop(self) -> int:
        """Remove and return the top value. Raise IndexError when empty."""
        if not self._slots:
            raise IndexError("pop from an empty stack")
        value = self.top()
        difference = self._slots.pop()
        if difference < 0:
            self._minimum -= difference  # go back to the minimum from before this push
        return value

    def top(self) -> int:
        """Return the top value without removing it. Raise IndexError when empty."""
        if not self._slots:
            raise IndexError("top of an empty stack")
        return self._minimum + max(self._slots[-1], 0)

    def getMin(self) -> int:
        """Return the smallest stored value. Raise IndexError when empty."""
        if not self._slots:
            raise IndexError("minimum of an empty stack")
        return self._minimum


# ---------------------------------------------------------------------------
# Variant 3: remove the minimum from anywhere
# ---------------------------------------------------------------------------


class _Node:
    """One element of the doubly linked list inside PopMinStack."""

    __slots__ = ("value", "prev", "next", "alive")

    def __init__(self, value: int) -> None:
        self.value = value
        self.prev: _Node = self
        self.next: _Node = self
        self.alive = True


class PopMinStack:
    """Min stack that can also remove its smallest value from wherever it sits.

    When several copies of the minimum exist, popMin removes the one nearest the top.
    """

    def __init__(self) -> None:
        # The sentinel closes the list into a ring, so sentinel.prev is the stack top.
        self._sentinel = _Node(0)
        # Heap entries are (value, -serial, node). A larger serial means closer to the top.
        # Serials are unique, so a comparison never reaches the node.
        self._heap: list[tuple[int, int, _Node]] = []
        self._serial = 0
        self._size = 0

    def __len__(self) -> int:
        """Return the number of stored values."""
        return self._size

    def push(self, value: int) -> None:
        """Put value on top."""
        _check_int(value)
        node = _Node(value)
        last = self._sentinel.prev
        node.prev, node.next = last, self._sentinel
        last.next = node
        self._sentinel.prev = node
        self._serial += 1
        self._size += 1
        heapq.heappush(self._heap, (value, -self._serial, node))

    def pop(self) -> int:
        """Remove and return the top value. Raise IndexError when empty."""
        if not self._size:
            raise IndexError("pop from an empty stack")
        return self._remove(self._sentinel.prev)

    def top(self) -> int:
        """Return the top value without removing it. Raise IndexError when empty."""
        if not self._size:
            raise IndexError("top of an empty stack")
        return self._sentinel.prev.value

    def getMin(self) -> int:
        """Return the smallest stored value. Raise IndexError when empty."""
        if not self._size:
            raise IndexError("minimum of an empty stack")
        return self._heap[0][0]  # _remove keeps the heap top alive

    def popMin(self) -> int:
        """Remove and return the smallest value, nearest the top on a tie."""
        if not self._size:
            raise IndexError("popMin from an empty stack")
        return self._remove(self._heap[0][2])

    def _remove(self, node: _Node) -> int:
        """Unlink node in O(1), then clean the heap lazily."""
        node.prev.next = node.next
        node.next.prev = node.prev
        # A dead node can stay in the heap for a long time. Its old links would keep a chain of
        # other removed nodes in memory, so cut them now.
        node.prev = node.next = self._sentinel
        node.alive = False
        self._size -= 1
        heap = self._heap
        while heap and not heap[0][2].alive:
            heapq.heappop(heap)
        # Rebuild when dead entries exceed live ones by more than 16, so memory stays O(live values).
        if len(heap) > 2 * self._size + 16:
            self._heap = [entry for entry in heap if entry[2].alive]
            heapq.heapify(self._heap)
        return node.value


# ---------------------------------------------------------------------------
# Follow-ups 1 and 2: a queue with a minimum, and window minimums
# ---------------------------------------------------------------------------


class MinQueue:
    """First-in, first-out queue of ints that also reports its smallest value."""

    def __init__(self) -> None:
        self._inbox: list[int] = []  # newest value at the end
        self._inbox_min = 0  # meaningful only while _inbox is not empty
        self._outbox = MinStack()  # oldest value on top
        self._outbox_size = 0

    def enqueue(self, value: int) -> None:
        """Add value at the back."""
        _check_int(value)
        self._inbox_min = min(value, self._inbox_min) if self._inbox else value
        self._inbox.append(value)

    def dequeue(self) -> int:
        """Remove and return the oldest value. Raise IndexError when empty."""
        self._refill()
        value = self._outbox.pop()  # raises IndexError when the whole queue is empty
        self._outbox_size -= 1
        return value

    def front(self) -> int:
        """Return the oldest value without removing it. Raise IndexError when empty."""
        self._refill()
        return self._outbox.top()

    def getMin(self) -> int:
        """Return the smallest stored value. Raise IndexError when empty."""
        if not self._inbox:
            return self._outbox.getMin()
        if not self._outbox_size:
            return self._inbox_min
        return min(self._inbox_min, self._outbox.getMin())

    def _refill(self) -> None:
        """Move the inbox over, only when the outbox is empty. This reverses the order."""
        if self._outbox_size:
            return
        self._outbox_size = len(self._inbox)
        while self._inbox:
            self._outbox.push(self._inbox.pop())


def window_minimums(values: Sequence[int], k: int) -> list[int]:
    """Return the minimum of every k neighboring values, from left to right.

    The result is empty when k exceeds len(values). Raise ValueError when k is below 1,
    and TypeError when k or a value is not a plain int.
    """
    if _check_int(k) < 1:
        raise ValueError("k must be at least 1")
    queue = MinQueue()
    result = []
    for index, value in enumerate(values):
        queue.enqueue(value)
        if index >= k:
            queue.dequeue()
        if index >= k - 1:
            result.append(queue.getMin())
    return result
