"""f046: a fixed-capacity queue, and a practice variant without a fixed limit.

A Python list appears here only as a raw array. It is created with a fixed
length and is used through index reads and writes, never append, pop or insert.
"""

from __future__ import annotations

from typing import Any, List


def _check_positive_int(value: Any, name: str) -> int:
    """Return value when it is an int of at least 1, else raise ValueError."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1, got {value!r}")
    return value


class CircularQueue:
    """First-in, first-out queue that holds at most k integers.

    Raises ValueError when k is not an integer of at least 1.
    """

    # The value at offset i from the front lives in cell (head + i) % capacity.

    def __init__(self, k: int) -> None:
        self._capacity = _check_positive_int(k, "k")
        self._cells: List[Any] = [None] * self._capacity
        self._head = 0  # index of the oldest element when size > 0
        self._size = 0  # storing the size separates "full" from "empty"

    def enQueue(self, value: int) -> bool:
        """Add value at the rear. Return False, changing nothing, when full."""
        if self._size == self._capacity:
            return False
        self._cells[(self._head + self._size) % self._capacity] = value
        self._size += 1
        return True

    def deQueue(self) -> bool:
        """Remove the oldest value. Return False when the queue is empty."""
        if self._size == 0:
            return False
        self._cells[self._head] = None  # drop the reference to the old element
        self._head = (self._head + 1) % self._capacity
        self._size -= 1
        return True

    def Front(self) -> int:
        """Return the oldest value, or -1 when the queue is empty."""
        return -1 if self._size == 0 else self._cells[self._head]

    def Rear(self) -> int:
        """Return the newest value, or -1 when the queue is empty."""
        if self._size == 0:
            return -1
        return self._cells[(self._head + self._size - 1) % self._capacity]

    def isEmpty(self) -> bool:
        """Return True when the queue holds no value."""
        return self._size == 0

    def isFull(self) -> bool:
        """Return True when the queue holds k values."""
        return self._size == self._capacity


class GrowableQueue:
    """First-in, first-out queue without a fixed limit on its length.

    Raises ValueError when min_capacity is not an integer of at least 1.
    """

    # Invariant after every call: the capacity equals min_capacity, or
    # size > capacity / 4. So a larger array has fewer than 4 cells per value.

    def __init__(self, min_capacity: int = 4) -> None:
        self._min_capacity = _check_positive_int(min_capacity, "min_capacity")
        self._cells: List[Any] = [None] * self._min_capacity
        self._head = 0
        self._size = 0
        self._cells_moved = 0

    def push(self, value: Any) -> None:
        """Add value at the rear."""
        if self._size == len(self._cells):
            self._resize(2 * len(self._cells))
        self._cells[(self._head + self._size) % len(self._cells)] = value
        self._size += 1

    def pop(self) -> Any:
        """Remove and return the oldest value. Raise IndexError when empty."""
        if self._size == 0:
            raise IndexError("pop from an empty queue")
        value = self._cells[self._head]
        self._cells[self._head] = None
        self._head = (self._head + 1) % len(self._cells)
        self._size -= 1
        capacity = len(self._cells)
        # Shrink at one quarter, not one half. The gap stops a push and pop
        # pair at the boundary from resizing on every call.
        if capacity > self._min_capacity and 4 * self._size <= capacity:
            self._resize(capacity // 2)
        return value

    def front(self) -> Any:
        """Return the oldest value. Raise IndexError when empty."""
        if self._size == 0:
            raise IndexError("front of an empty queue")
        return self._cells[self._head]

    def rear(self) -> Any:
        """Return the newest value. Raise IndexError when empty."""
        if self._size == 0:
            raise IndexError("rear of an empty queue")
        return self._cells[(self._head + self._size - 1) % len(self._cells)]

    def is_empty(self) -> bool:
        """Return True when the queue holds no value."""
        return self._size == 0

    def __len__(self) -> int:
        """Return the number of stored values."""
        return self._size

    @property
    def capacity(self) -> int:
        """Number of cells in the current array."""
        return len(self._cells)

    @property
    def cells_moved(self) -> int:
        """Total element copies made by all resizes so far."""
        return self._cells_moved

    def _resize(self, new_capacity: int) -> None:
        """Copy the elements in queue order to the start of a new array."""
        old, old_capacity = self._cells, len(self._cells)
        fresh: List[Any] = [None] * new_capacity
        for offset in range(self._size):
            fresh[offset] = old[(self._head + offset) % old_capacity]
        self._cells = fresh
        self._head = 0
        self._cells_moved += self._size
