"""b057: a queue built from scratch without library containers.

Three classes share one idea: a queue only touches its two ends, so the code
tracks the ends and leaves every other element where it is.

* CircularQueue: fixed capacity, a ring over one array (the base problem).
* GrowableQueue: a ring that doubles when full and halves when a quarter full.
* BlockQueue: a linked list of small fixed-size arrays. It never moves an element.

A Python list appears here only as a raw array. It is created once with a fixed
length and is used through index reads and writes, never append, pop or insert.
"""

from __future__ import annotations

from typing import Any, List, Optional


def _check_positive_int(value: Any, name: str) -> int:
    """Return value when it is an int of at least 1, else raise ValueError."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1, got {value!r}")
    return value


class CircularQueue:
    """Fixed-capacity FIFO queue. Every operation is O(1)."""

    def __init__(self, k: int) -> None:
        self._capacity = _check_positive_int(k, "k")
        self._cells: List[Any] = [None] * self._capacity
        self._head = 0  # index of the oldest element when size > 0
        self._size = 0  # storing the size separates "full" from "empty"

    def enQueue(self, value: int) -> bool:
        if self._size == self._capacity:
            return False
        self._cells[(self._head + self._size) % self._capacity] = value
        self._size += 1
        return True

    def deQueue(self) -> bool:
        if self._size == 0:
            return False
        self._cells[self._head] = None  # drop the reference to the old element
        self._head = (self._head + 1) % self._capacity
        self._size -= 1
        return True

    def Front(self) -> int:
        return -1 if self._size == 0 else self._cells[self._head]

    def Rear(self) -> int:
        if self._size == 0:
            return -1
        return self._cells[(self._head + self._size - 1) % self._capacity]

    def isEmpty(self) -> bool:
        return self._size == 0

    def isFull(self) -> bool:
        return self._size == self._capacity


class GrowableQueue:
    """Unbounded ring buffer with amortized O(1) push and pop.

    Invariant after every call: the capacity equals min_capacity, or
    size > capacity / 4. So the array holds fewer than 4 cells per element
    once it is larger than its minimum.
    """

    def __init__(self, min_capacity: int = 4) -> None:
        self._min_capacity = _check_positive_int(min_capacity, "min_capacity")
        self._cells: List[Any] = [None] * self._min_capacity
        self._head = 0
        self._size = 0
        self._cells_moved = 0

    def push(self, value: Any) -> None:
        if self._size == len(self._cells):
            self._resize(2 * len(self._cells))
        self._cells[(self._head + self._size) % len(self._cells)] = value
        self._size += 1

    def pop(self) -> Any:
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
        if self._size == 0:
            raise IndexError("front of an empty queue")
        return self._cells[self._head]

    def rear(self) -> Any:
        if self._size == 0:
            raise IndexError("rear of an empty queue")
        return self._cells[(self._head + self._size - 1) % len(self._cells)]

    def is_empty(self) -> bool:
        return self._size == 0

    def __len__(self) -> int:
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


class _Block:
    """One fixed-size array plus a link to the next block."""

    __slots__ = ("cells", "next")

    def __init__(self, block_size: int) -> None:
        self.cells: List[Any] = [None] * block_size
        self.next: Optional[_Block] = None


class BlockQueue:
    """Unbounded queue on a linked list of fixed-size blocks.

    Elements never move. One emptied block is kept as a spare, so a queue of
    steady size stops allocating.
    """

    def __init__(self, block_size: int = 64) -> None:
        self._block_size = _check_positive_int(block_size, "block_size")
        self._blocks_allocated = 0
        self._blocks_held = 0
        self._spare: Optional[_Block] = None
        first = self._take_block()
        self._head_block = first
        self._tail_block = first
        self._head_index = 0  # next cell to pop inside the head block
        self._tail_index = 0  # next free cell inside the tail block
        self._size = 0

    def push(self, value: Any) -> None:
        if self._tail_index == self._block_size:
            block = self._take_block()
            self._tail_block.next = block
            self._tail_block = block
            self._tail_index = 0
        self._tail_block.cells[self._tail_index] = value
        self._tail_index += 1
        self._size += 1

    def pop(self) -> Any:
        if self._size == 0:
            raise IndexError("pop from an empty queue")
        value = self._head_block.cells[self._head_index]
        self._head_block.cells[self._head_index] = None
        self._head_index += 1
        self._size -= 1
        if self._size == 0:
            # A block is linked only when a value goes into it, so the last
            # element lived in the tail block and head and tail are the same.
            self._head_index = 0
            self._tail_index = 0
        elif self._head_index == self._block_size:
            emptied = self._head_block
            assert emptied.next is not None  # size > 0, so a later block exists
            self._head_block = emptied.next
            self._head_index = 0
            self._retire_block(emptied)
        return value

    def front(self) -> Any:
        if self._size == 0:
            raise IndexError("front of an empty queue")
        return self._head_block.cells[self._head_index]

    def rear(self) -> Any:
        if self._size == 0:
            raise IndexError("rear of an empty queue")
        return self._tail_block.cells[self._tail_index - 1]

    def is_empty(self) -> bool:
        return self._size == 0

    def __len__(self) -> int:
        return self._size

    @property
    def blocks_held(self) -> int:
        """Blocks owned right now, with the spare included."""
        return self._blocks_held

    @property
    def blocks_allocated(self) -> int:
        """Blocks created since the start. Reusing the spare does not count."""
        return self._blocks_allocated

    def _take_block(self) -> _Block:
        if self._spare is not None:
            block, self._spare = self._spare, None
            return block
        self._blocks_allocated += 1
        self._blocks_held += 1
        return _Block(self._block_size)

    def _retire_block(self, block: _Block) -> None:
        # Cut the link. Otherwise the spare would keep the drained chain alive.
        block.next = None
        if self._spare is None:
            self._spare = block
        else:
            self._blocks_held -= 1  # the second empty block is released
