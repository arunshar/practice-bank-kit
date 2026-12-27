"""Max stack with popMax, plus the Min Stack variant and both follow-ups.

MaxStack combines a doubly linked list (push order) with a heap (value order).
Removals are lazy in the heap, so push, pop and pop_max take amortized O(log N)
time, top and peek_max take O(1) time, and memory stays O(N).

MinStack keeps a second stack of minimums, so every operation is O(1).
RarePopMaxStack stores a running maximum per entry, for workloads with few pop_max calls.
ThreadSafeMaxStack guards a MaxStack with a single lock.
"""
from __future__ import annotations

import heapq
import threading


def _validate(x: int) -> None:
    """Reject anything that is not a plain integer."""
    if isinstance(x, bool) or not isinstance(x, int):
        raise TypeError(f"expected an integer, got {type(x).__name__}")


class _Node:
    """A stack element that is linked to its neighbors in push order."""

    __slots__ = ("value", "serial", "prev", "next", "alive")

    def __init__(self, value: int = 0, serial: int = 0) -> None:
        self.value = value
        self.serial = serial
        self.prev: _Node | None = self
        self.next: _Node | None = self
        self.alive = True


class MaxStack:
    """A stack that can also report and remove its largest value."""

    def __init__(self) -> None:
        self._sentinel = _Node()  # sentinel.prev is the top of the stack
        self._heap: list[tuple[int, int, _Node]] = []
        self._size = 0
        self._next_serial = 0

    def __len__(self) -> int:
        return self._size

    def push(self, x: int) -> None:
        """Add x on top."""
        _validate(x)
        node = _Node(x, self._next_serial)
        self._next_serial += 1
        self._append(node)
        heapq.heappush(self._heap, (-x, node.serial, node))
        self._size += 1

    def pop(self) -> int:
        """Remove the top value and return it."""
        self._ensure_not_empty()
        return self._remove(self._sentinel.prev)

    def top(self) -> int:
        """Return the top value."""
        self._ensure_not_empty()
        return self._sentinel.prev.value

    def peek(self) -> int:
        """Alias of top()."""
        return self.top()

    def peek_max(self) -> int:
        """Return the largest value."""
        self._ensure_not_empty()
        return self._heap[0][2].value

    def pop_max(self) -> int:
        """Remove the largest value and return it."""
        self._ensure_not_empty()
        return self._remove(self._heap[0][2])

    def _ensure_not_empty(self) -> None:
        if self._size == 0:
            raise IndexError("the stack is empty")

    def _append(self, node: _Node) -> None:
        last = self._sentinel.prev
        last.next = node
        node.prev = last
        node.next = self._sentinel
        self._sentinel.prev = node

    def _remove(self, node: _Node) -> int:
        """Unlink a node, mark it as removed and refresh the heap."""
        node.prev.next = node.next
        node.next.prev = node.prev
        node.prev = node.next = None
        node.alive = False
        self._size -= 1
        self._clean_heap()
        return node.value

    def _clean_heap(self) -> None:
        """Expose a live root and keep the heap proportional to the stack."""
        while self._heap and not self._heap[0][2].alive:
            heapq.heappop(self._heap)
        if len(self._heap) > self._size:
            self._heap = [entry for entry in self._heap if entry[2].alive]
            heapq.heapify(self._heap)


class MinStack:
    """A stack that reports its smallest value, with O(1) operations."""

    def __init__(self) -> None:
        self._values: list[int] = []
        self._mins: list[int] = []

    def __len__(self) -> int:
        return len(self._values)

    def push(self, x: int) -> None:
        """Add x on top."""
        _validate(x)
        self._values.append(x)
        if not self._mins or x <= self._mins[-1]:
            self._mins.append(x)

    def pop(self) -> int:
        """Remove the top value and return it."""
        self._ensure_not_empty()
        value = self._values.pop()
        if value == self._mins[-1]:
            self._mins.pop()
        return value

    def top(self) -> int:
        """Return the top value."""
        self._ensure_not_empty()
        return self._values[-1]

    def get_min(self) -> int:
        """Return the smallest value."""
        self._ensure_not_empty()
        return self._mins[-1]

    def _ensure_not_empty(self) -> None:
        if not self._values:
            raise IndexError("the stack is empty")


class RarePopMaxStack:
    """A max stack for workloads where pop_max is rare.

    Every operation is O(1) except pop_max, which is linear in the number of
    entries above the maximum.
    """

    def __init__(self) -> None:
        self._items: list[tuple[int, int]] = []  # (value, running maximum)

    def __len__(self) -> int:
        return len(self._items)

    def push(self, x: int) -> None:
        """Add x on top."""
        _validate(x)
        running_max = max(x, self._items[-1][1]) if self._items else x
        self._items.append((x, running_max))

    def pop(self) -> int:
        """Remove the top value and return it."""
        self._ensure_not_empty()
        return self._items.pop()[0]

    def top(self) -> int:
        """Return the top value."""
        self._ensure_not_empty()
        return self._items[-1][0]

    def peek_max(self) -> int:
        """Return the largest value."""
        self._ensure_not_empty()
        return self._items[-1][1]

    def pop_max(self) -> int:
        """Remove the largest value and return it."""
        self._ensure_not_empty()
        largest = self._items[-1][1]
        buffer: list[tuple[int, int]] = []
        while self._items[-1][0] != largest:
            buffer.append(self._items.pop())
        self._items.pop()
        self._items.extend(reversed(buffer))
        return largest

    def _ensure_not_empty(self) -> None:
        if not self._items:
            raise IndexError("the stack is empty")


class ThreadSafeMaxStack:
    """A MaxStack that several threads can share. Each call is atomic."""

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
        """Remove the top value and return it."""
        with self._lock:
            return self._stack.pop()

    def top(self) -> int:
        """Return the top value."""
        with self._lock:
            return self._stack.top()

    def peek_max(self) -> int:
        """Return the largest value."""
        with self._lock:
            return self._stack.peek_max()

    def pop_max(self) -> int:
        """Remove the largest value and return it."""
        with self._lock:
            return self._stack.pop_max()

    def pop_or_none(self) -> int | None:
        """Like pop(), but return None when the stack is empty."""
        with self._lock:
            return self._stack.pop() if len(self._stack) else None

    def pop_max_or_none(self) -> int | None:
        """Like pop_max(), but return None when the stack is empty."""
        with self._lock:
            return self._stack.pop_max() if len(self._stack) else None
