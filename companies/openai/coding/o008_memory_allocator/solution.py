"""o008: memory allocator with malloc and free.

Memory is a row of units numbered from 0. Every range in this file is half
open: [start, end) holds start and leaves out end.

SimpleAllocator      a short first version of the base problem
Allocator            the base problem at the complexity that the interviewer wants
MemoryAllocator      the form in which the caller passes the address and the size
BestFitAllocator     the smallest free block that fits
AlignedAllocator     every pointer is a multiple of an alignment
ResizableAllocator   blocks hold bytes and can be resized
ThreadSafeAllocator  the base problem for callers on many threads
"""

from __future__ import annotations

import random
from threading import Lock
from typing import Any, Optional


def _check_int(value: object, name: str, minimum: Optional[int] = None) -> None:
    """Reject bool, non-integers and values below the minimum."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}, got {value}")


# ---------------------------------------------------------------------------
# First version: a doubly linked list of gaps, sorted by address.
# ---------------------------------------------------------------------------

class _Gap:
    __slots__ = ("start", "end", "prev", "next")

    def __init__(self, start: int, end: int) -> None:
        self.start = start
        self.end = end
        self.prev: _Gap = self
        self.next: _Gap = self


class SimpleAllocator:
    """Same calls and same results as Allocator. Write this version first."""

    def __init__(self, size: int = 1000) -> None:
        _check_int(size, "size", 1)
        # The sentinel closes the list into a ring, so no link is ever None.
        # Its range [-1, -1) touches no real gap.
        self._ring = _Gap(-1, -1)
        self._sizes: dict[int, int] = {}  # live pointer -> size
        self._link_after(self._ring, _Gap(0, size))

    @staticmethod
    def _link_after(left: _Gap, gap: _Gap) -> None:
        gap.prev, gap.next = left, left.next
        left.next.prev = gap
        left.next = gap

    @staticmethod
    def _unlink(gap: _Gap) -> None:
        gap.prev.next = gap.next
        gap.next.prev = gap.prev

    def malloc(self, size: int) -> int:
        """Reserve `size` units and return the first address, or -1."""
        _check_int(size, "size", 1)
        gap = self._ring.next
        while gap is not self._ring and gap.end - gap.start < size:
            gap = gap.next
        if gap is self._ring:
            return -1
        pointer = gap.start
        gap.start += size
        if gap.start == gap.end:  # exact fit: do not keep an empty gap
            self._unlink(gap)
        self._sizes[pointer] = size
        return pointer

    def free(self, pointer: int) -> bool:
        """Release the block at `pointer`. Return False if none is live there."""
        _check_int(pointer, "pointer")
        if pointer not in self._sizes:
            return False
        end = pointer + self._sizes.pop(pointer)
        left = self._ring
        while left.next is not self._ring and left.next.start < pointer:
            left = left.next
        right = left.next
        joins_left = left.end == pointer
        joins_right = right.start == end
        if joins_left and joins_right:
            left.end = right.end
            self._unlink(right)
        elif joins_left:
            left.end = end
        elif joins_right:
            right.start = pointer
        else:
            self._link_after(left, _Gap(pointer, end))
        return True


# ---------------------------------------------------------------------------
# Fast version: a treap whose nodes also store the largest weight below them.
# ---------------------------------------------------------------------------

class _Node:
    __slots__ = ("key", "weight", "best", "priority", "left", "right")

    def __init__(self, key: Any, weight: int) -> None:
        self.key = key
        self.weight = weight
        self.best = weight  # largest weight in the subtree of this node
        self.priority = random.random()
        self.left: Optional[_Node] = None
        self.right: Optional[_Node] = None

    def refresh(self) -> _Node:
        """Recompute `best` after a child changed."""
        best = self.weight
        if self.left and self.left.best > best:
            best = self.left.best
        if self.right and self.right.best > best:
            best = self.right.best
        self.best = best
        return self


def _split(node: Optional[_Node], key: Any) -> tuple[Optional[_Node], Optional[_Node]]:
    """Split into a tree with keys below `key` and a tree with the rest."""
    if node is None:
        return None, None
    if node.key < key:
        node.right, rest = _split(node.right, key)
        return node.refresh(), rest
    small, node.left = _split(node.left, key)
    return small, node.refresh()


def _merge(small: Optional[_Node], large: Optional[_Node]) -> Optional[_Node]:
    """Join two trees when every key of `small` is below every key of `large`."""
    if small is None:
        return large
    if large is None:
        return small
    if small.priority > large.priority:
        small.right = _merge(small.right, large)
        return small.refresh()
    large.left = _merge(small, large.left)
    return large.refresh()


def _without(node: _Node, key: Any) -> Optional[_Node]:
    """Return the tree without `key`, which must be present."""
    if node.key == key:
        return _merge(node.left, node.right)
    if key < node.key:
        node.left = _without(node.left, key)
    else:
        node.right = _without(node.right, key)
    return node.refresh()


class _Treap:
    """Sorted keys with weights. The recursion depth is the tree height, which
    is logarithmic with high probability because the priorities are random."""

    def __init__(self) -> None:
        self.root: Optional[_Node] = None

    def insert(self, key: Any, weight: int) -> None:
        small, large = _split(self.root, key)
        self.root = _merge(_merge(small, _Node(key, weight)), large)

    def remove(self, key: Any) -> None:
        self.root = _without(self.root, key)

    def first_with_weight(self, weight: int) -> Any:
        """Smallest key whose weight is at least `weight`, or None."""
        node = self.root
        if node is None or node.best < weight:
            return None
        while True:  # invariant: the subtree of `node` holds an answer
            if node.left and node.left.best >= weight:
                node = node.left
            elif node.weight >= weight:
                return node.key
            else:
                node = node.right

    def first_from(self, key: Any) -> Any:
        """Smallest stored key that is not below `key`, or None."""
        node, answer = self.root, None
        while node:
            if node.key < key:
                node = node.right
            else:
                answer, node = node.key, node.left
        return answer


class _LeftmostGaps:
    """Free gaps. `take` picks the leftmost gap that can hold the request."""

    def __init__(self, size: int, alignment: int = 1) -> None:
        self._alignment = alignment
        self._index = _Treap()
        self._end_of: dict[int, int] = {}    # gap start -> gap end
        self._start_of: dict[int, int] = {}  # gap end -> gap start
        self.total = 0                       # free units in all gaps
        self.give(0, size)

    # The next three methods hold the policy. The subclass replaces them.
    def _index_add(self, start: int, end: int) -> None:
        # The weight is the usable length, counted from the first aligned unit.
        self._index.insert(start, max(0, end - self._align_up(start)))

    def _index_drop(self, start: int, end: int) -> None:
        self._index.remove(start)

    def _pick(self, size: int) -> Optional[int]:
        return self._index.first_with_weight(size)

    def _align_up(self, address: int) -> int:
        return -(-address // self._alignment) * self._alignment

    def _add(self, start: int, end: int) -> None:
        if start < end:  # an empty gap is never stored
            self._end_of[start] = end
            self._start_of[end] = start
            self.total += end - start
            self._index_add(start, end)

    def _drop(self, start: int) -> int:
        end = self._end_of.pop(start)
        del self._start_of[end]
        self.total -= end - start
        self._index_drop(start, end)
        return end

    def take(self, size: int) -> int:
        """Reserve `size` units and return the first address, or -1."""
        gap_start = self._pick(size)
        if gap_start is None:
            return -1
        gap_end = self._drop(gap_start)
        pointer = self._align_up(gap_start)
        self._add(gap_start, pointer)         # units skipped for alignment
        self._add(pointer + size, gap_end)    # the rest of the gap
        return pointer

    def give(self, start: int, end: int) -> None:
        """Release [start, end) and join it with the gaps that touch it."""
        if start in self._start_of:           # a gap ends where we start
            start = self._start_of[start]
            self._drop(start)
        if end in self._end_of:               # a gap starts where we end
            end = self._drop(end)
        self._add(start, end)

    def take_at(self, start: int, size: int) -> bool:
        """Reserve [start, start + size) if a gap that long begins at start."""
        if self._end_of.get(start, start) - start < size:
            return False
        end = self._drop(start)
        self._add(start + size, end)
        return True

    def largest(self) -> int:
        return self._index.root.best if self._index.root else 0


class _BestFitGaps(_LeftmostGaps):
    """`take` picks the shortest gap that fits, and the leftmost on a tie."""

    def _index_add(self, start: int, end: int) -> None:
        self._index.insert((end - start, start), end - start)

    def _index_drop(self, start: int, end: int) -> None:
        self._index.remove((end - start, start))

    def _pick(self, size: int) -> Optional[int]:
        key = self._index.first_from((size, 0))
        return None if key is None else key[1]


class Allocator:
    """Units 0 to size - 1, all free at the start."""

    def __init__(self, size: int = 1000) -> None:
        _check_int(size, "size", 1)
        self._gaps = _LeftmostGaps(size)
        self._sizes: dict[int, int] = {}  # live pointer -> size

    def malloc(self, size: int) -> int:
        """Reserve `size` units and return the first address, or -1."""
        _check_int(size, "size", 1)
        pointer = self._gaps.take(size)
        if pointer >= 0:
            self._sizes[pointer] = size
        return pointer

    def free(self, pointer: int) -> bool:
        """Release the block at `pointer`. Return False if none is live there."""
        _check_int(pointer, "pointer")
        if pointer not in self._sizes:
            return False
        self._gaps.give(pointer, pointer + self._sizes.pop(pointer))
        return True

    def get_free_memory(self) -> int:
        """Return the number of free units."""
        return self._gaps.total

    def get_largest_free_block(self) -> int:
        """Return the length of the longest run of free units, or 0."""
        return self._gaps.largest()


class BestFitAllocator:
    """Same malloc and free as Allocator, but malloc uses the shortest free
    block that fits, and the leftmost one on a tie."""

    def __init__(self, size: int = 1000) -> None:
        _check_int(size, "size", 1)
        self._gaps = _BestFitGaps(size)
        self._sizes: dict[int, int] = {}

    def malloc(self, size: int) -> int:
        """Reserve `size` units and return the first address, or -1."""
        _check_int(size, "size", 1)
        pointer = self._gaps.take(size)
        if pointer >= 0:
            self._sizes[pointer] = size
        return pointer

    def free(self, pointer: int) -> bool:
        """Release the block at `pointer`. Return False if none is live there."""
        _check_int(pointer, "pointer")
        if pointer not in self._sizes:
            return False
        self._gaps.give(pointer, pointer + self._sizes.pop(pointer))
        return True


class AlignedAllocator:
    """Same malloc and free as Allocator, but every pointer is a multiple of
    `alignment`."""

    def __init__(self, size: int = 1000, alignment: int = 8) -> None:
        _check_int(size, "size", 1)
        _check_int(alignment, "alignment", 1)
        self._gaps = _LeftmostGaps(size, alignment)
        self._sizes: dict[int, int] = {}

    def malloc(self, size: int) -> int:
        """Reserve `size` units and return the lowest legal address, or -1."""
        _check_int(size, "size", 1)
        pointer = self._gaps.take(size)
        if pointer >= 0:
            self._sizes[pointer] = size
        return pointer

    def free(self, pointer: int) -> bool:
        """Release the block at `pointer`. Return False if none is live there."""
        _check_int(pointer, "pointer")
        if pointer not in self._sizes:
            return False
        self._gaps.give(pointer, pointer + self._sizes.pop(pointer))
        return True


class MemoryAllocator:
    """The form in which the caller passes the size back to free."""

    def __init__(self, total_capacity: int) -> None:
        _check_int(total_capacity, "total_capacity", 1)
        self._capacity = total_capacity
        self._gaps = _LeftmostGaps(total_capacity)
        self._sizes: dict[int, int] = {}

    def allocate(self, size: int) -> int:
        """Return the first address of a new block.

        Raise ValueError for a bad size and MemoryError when nothing fits.
        """
        _check_int(size, "size", 1)
        address = self._gaps.take(size)
        if address < 0:
            raise MemoryError(f"no free block of {size} units")
        self._sizes[address] = size
        return address

    def free(self, address: int, size: int) -> None:
        """Release the block [address, address + size).

        Raise ValueError unless exactly this block is live.
        """
        _check_int(address, "address", 0)
        _check_int(size, "size", 1)
        if address >= self._capacity or address + size > self._capacity:
            raise ValueError("the range leaves the memory")
        if address not in self._sizes:
            raise ValueError(f"no live block starts at {address}")
        if self._sizes[address] != size:
            raise ValueError(f"the block at {address} has another size")
        del self._sizes[address]
        self._gaps.give(address, address + size)

    def get_free_memory(self) -> int:
        """Return the number of free units."""
        return self._gaps.total

    def get_largest_free_block(self) -> int:
        """Return the length of the longest run of free units, or 0."""
        return self._gaps.largest()


class ResizableAllocator(Allocator):
    """An Allocator whose units are bytes that the caller can read and write."""

    def __init__(self, size: int = 1000) -> None:
        super().__init__(size)
        self._bytes = bytearray(size)

    def _check_access(self, pointer: int, count: int) -> None:
        _check_int(pointer, "pointer")
        if pointer not in self._sizes:
            raise ValueError(f"no live block starts at {pointer}")
        if count > self._sizes[pointer]:
            raise ValueError("the access leaves the block")

    def write(self, pointer: int, data: bytes) -> None:
        """Store `data` from the first byte of the block at `pointer`."""
        # Count bytes, not items: one item of array('I') is several bytes long, and
        # a wrong count would resize the bytearray and shift every later block.
        data = memoryview(data).tobytes()
        self._check_access(pointer, len(data))
        self._bytes[pointer:pointer + len(data)] = data

    def read(self, pointer: int, count: int) -> bytes:
        """Return the first `count` bytes of the block at `pointer`."""
        _check_int(count, "count", 0)
        self._check_access(pointer, count)
        return bytes(self._bytes[pointer:pointer + count])

    def realloc(self, pointer: int, new_size: int) -> int:
        """Resize the block and return its address, which may be a new one.

        Keep the first min(old size, new size) bytes. Return -1 and leave the
        old block as it is when there is no room.
        """
        _check_int(new_size, "new_size", 1)
        self._check_access(pointer, 0)
        old_size = self._sizes[pointer]
        if new_size < old_size:
            self._gaps.give(pointer + new_size, pointer + old_size)
        elif new_size > old_size and not self._gaps.take_at(
                pointer + old_size, new_size - old_size):
            new_pointer = self.malloc(new_size)
            if new_pointer >= 0:
                self._bytes[new_pointer:new_pointer + old_size] = (
                    self._bytes[pointer:pointer + old_size])
                self.free(pointer)
            return new_pointer
        self._sizes[pointer] = new_size
        return pointer


class ThreadSafeAllocator:
    """Same malloc and free as Allocator, safe to call from many threads."""

    def __init__(self, size: int = 1000) -> None:
        self._inner = Allocator(size)
        self._lock = Lock()

    def malloc(self, size: int) -> int:
        """Reserve `size` units and return the first address, or -1."""
        with self._lock:
            return self._inner.malloc(size)

    def free(self, pointer: int) -> bool:
        """Release the block at `pointer`. Return False if none is live there."""
        with self._lock:
            return self._inner.free(pointer)
