"""l005: Max stack with popMax. Reference solution.

MaxStack             base problem, plus the variant that says peek instead of top
MinStack             variant: Min Stack style screen where every operation is O(1)
RarePopMaxStack      follow-up: popMax is called rarely
ThreadSafeMaxStack   follow-up: concurrency
"""
from __future__ import annotations

import heapq
import threading


def _check_int(x: int) -> None:
    # bool is a subclass of int, and accepting it would hide a caller's mistake.
    if isinstance(x, bool) or not isinstance(x, int):
        raise TypeError("values must be integers")


class _Node:
    """One pushed element. It sits in the linked list while it is alive."""

    __slots__ = ("value", "serial", "prev", "next", "alive")

    def __init__(self, value: int = 0, serial: int = 0) -> None:
        self.value = value
        self.serial = serial
        self.prev: _Node | None = self  # None once the node is dead
        self.next: _Node | None = self
        self.alive = True


class MaxStack:
    """Base problem."""

    # A doubly linked list keeps push order. A heap keyed on (value, serial) finds the
    # maximum. A node removed from the list stays in the heap, marked dead, until it
    # reaches the heap root or a rebuild drops it.
    #
    # Invariants after every public call:
    #   1. The heap is empty exactly when the stack is empty, and otherwise its root is alive.
    #   2. The heap holds at most twice as many entries as the stack.

    def __init__(self) -> None:
        self._sentinel = _Node()  # sentinel.prev is the top, sentinel.next is the bottom
        self._heap: list[tuple[int, int, _Node]] = []
        self._size = 0
        self._next_serial = 0

    def __len__(self) -> int:
        return self._size

    def push(self, x: int) -> None:
        """Add x on top."""
        _check_int(x)
        node = _Node(x, self._next_serial)
        self._next_serial += 1
        last, end = self._sentinel.prev, self._sentinel
        last.next, node.prev = node, last
        node.next, end.prev = end, node
        # heapq is a min-heap, so both keys are negated. The largest value comes first, and
        # among equal values the newest comes first. Serials differ, so nodes never compare.
        heapq.heappush(self._heap, (-x, -node.serial, node))
        self._size += 1

    def pop(self) -> int:
        """Return the most recently pushed remaining value and remove it."""
        self._require_items()
        return self._remove(self._sentinel.prev)

    def top(self) -> int:
        """Return the most recently pushed remaining value without removing it."""
        self._require_items()
        return self._sentinel.prev.value

    def peek(self) -> int:
        """Return the same value as top()."""
        return self.top()

    def peek_max(self) -> int:
        """Return the largest value without removing it."""
        self._require_items()
        return self._heap[0][2].value

    def pop_max(self) -> int:
        """Return the largest value and remove its most recently pushed copy."""
        self._require_items()
        return self._remove(self._heap[0][2])

    def _require_items(self) -> None:
        if self._size == 0:
            raise IndexError("the stack is empty")

    def _remove(self, node: _Node) -> int:
        """Take one node out. pop and pop_max share this, so they cannot drift apart."""
        node.prev.next = node.next
        node.next.prev = node.prev
        node.alive = False
        # A dead node can wait in the heap. Without this line it would keep its old neighbors
        # in memory, and through them an unlimited chain of other dead nodes.
        node.prev = node.next = None
        self._size -= 1
        self._restore_heap()
        return node.value

    def _restore_heap(self) -> None:
        while self._heap and not self._heap[0][2].alive:
            heapq.heappop(self._heap)
        # Dead entries below a large live maximum would otherwise pile up without limit.
        if len(self._heap) > 2 * self._size:
            self._heap = [entry for entry in self._heap if entry[2].alive]
            heapq.heapify(self._heap)


class MinStack:
    """Variant: Min Stack style screen."""

    # Each entry stores the minimum at its own depth, so every operation is O(1).

    def __init__(self) -> None:
        self._items: list[tuple[int, int]] = []  # (value, minimum from the bottom to here)

    def __len__(self) -> int:
        return len(self._items)

    def push(self, x: int) -> None:
        """Add x on top."""
        _check_int(x)
        low = min(x, self._items[-1][1]) if self._items else x
        self._items.append((x, low))

    def pop(self) -> int:
        """Return the most recently pushed remaining value and remove it."""
        self._require_items()
        return self._items.pop()[0]

    def top(self) -> int:
        """Return the most recently pushed remaining value without removing it."""
        self._require_items()
        return self._items[-1][0]

    def get_min(self) -> int:
        """Return the smallest value without removing it."""
        self._require_items()
        return self._items[-1][1]

    def _require_items(self) -> None:
        if not self._items:
            raise IndexError("the stack is empty")


class RarePopMaxStack:
    """Follow-up 1: pop_max is called rarely."""

    # Every operation is amortized O(1) except pop_max. That one costs O(1 + k), where k is
    # the number of elements above the removed one.

    def __init__(self) -> None:
        self._items: list[tuple[int, int]] = []  # (value, maximum from the bottom to here)

    def __len__(self) -> int:
        return len(self._items)

    def push(self, x: int) -> None:
        """Add x on top."""
        _check_int(x)
        high = max(x, self._items[-1][1]) if self._items else x
        self._items.append((x, high))

    def pop(self) -> int:
        """Return the most recently pushed remaining value and remove it."""
        self._require_items()
        return self._items.pop()[0]

    def top(self) -> int:
        """Return the most recently pushed remaining value without removing it."""
        self._require_items()
        return self._items[-1][0]

    def peek_max(self) -> int:
        """Return the largest value without removing it."""
        self._require_items()
        return self._items[-1][1]

    def pop_max(self) -> int:
        """Return the largest value and remove its most recently pushed copy."""
        self._require_items()
        target = self._items[-1][1]
        above: list[int] = []
        while self._items[-1][0] != target:  # the first match from the top is the newest copy
            above.append(self._items.pop()[0])
        self._items.pop()
        while above:
            self.push(above.pop())  # push recomputes the stored maximum of each moved entry
        return target

    def _require_items(self) -> None:
        if not self._items:
            raise IndexError("the stack is empty")


class ThreadSafeMaxStack:
    """Follow-up 2: several threads share one object, and each call is atomic."""

    # One lock guards the list and the heap together.

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stack = MaxStack()

    def __len__(self) -> int:
        with self._lock:
            return len(self._stack)

    def push(self, x: int) -> None:
        """Add x on top."""
        with self._lock:
            self._stack.push(x)

    def pop(self) -> int:
        """Return the most recently pushed remaining value and remove it."""
        with self._lock:
            return self._stack.pop()

    def top(self) -> int:
        """Return the most recently pushed remaining value without removing it."""
        with self._lock:
            return self._stack.top()

    def peek_max(self) -> int:
        """Return the largest value without removing it."""
        with self._lock:
            return self._stack.peek_max()

    def pop_max(self) -> int:
        """Return the largest value and remove its most recently pushed copy."""
        with self._lock:
            return self._stack.pop_max()

    def pop_or_none(self) -> int | None:
        """Return what pop() would return, or None when nothing is left."""
        # The emptiness check and the removal share one lock hold, so no thread gets between them.
        with self._lock:
            return self._stack.pop() if len(self._stack) else None

    def pop_max_or_none(self) -> int | None:
        """Return what pop_max() would return, or None when nothing is left."""
        with self._lock:
            return self._stack.pop_max() if len(self._stack) else None
