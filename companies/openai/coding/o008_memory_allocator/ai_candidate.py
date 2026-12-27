"""Memory allocator with malloc and free, plus the interview variants.

Free memory is kept as a set of maximal gaps, each a half-open range
[start, end). Two dictionaries find the gaps that touch a released block in
constant time, and a treap finds a gap for a request in O(log m) expected time.
Live blocks are kept in a dictionary from pointer to size.
"""

from __future__ import annotations

import random
from threading import Lock
from typing import Optional


def _require_int(value: object, name: str, minimum: Optional[int] = None) -> None:
    """Raise ValueError unless `value` is a real integer of at least `minimum`."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}, got {value}")


class _Node:
    """Treap node. `widest` is the largest width in the subtree."""

    __slots__ = ("key", "width", "widest", "priority", "left", "right")

    def __init__(self, key: int, width: int) -> None:
        self.key = key
        self.width = width
        self.widest = width
        self.priority = random.random()
        self.left: Optional[_Node] = None
        self.right: Optional[_Node] = None

    def update(self) -> _Node:
        self.widest = max(
            self.width,
            self.left.widest if self.left else 0,
            self.right.widest if self.right else 0,
        )
        return self


def _split(node: Optional[_Node], key: int) -> tuple[Optional[_Node], Optional[_Node]]:
    """Return the nodes with keys below `key`, and the other nodes."""
    if node is None:
        return None, None
    if node.key < key:
        node.right, high = _split(node.right, key)
        return node.update(), high
    low, node.left = _split(node.left, key)
    return low, node.update()


def _join(low: Optional[_Node], high: Optional[_Node]) -> Optional[_Node]:
    """Join two treaps where every key in `low` is below every key in `high`."""
    if low is None or high is None:
        return low or high
    if low.priority > high.priority:
        low.right = _join(low.right, high)
        return low.update()
    high.left = _join(low, high.left)
    return high.update()


class _Treap:
    """Ordered integer keys, each with a width."""

    def __init__(self) -> None:
        self.root: Optional[_Node] = None

    def insert(self, key: int, width: int) -> None:
        low, high = _split(self.root, key)
        self.root = _join(_join(low, _Node(key, width)), high)

    def remove(self, key: int) -> None:
        low, rest = _split(self.root, key)
        _, high = _split(rest, key + 1)
        self.root = _join(low, high)

    def first_wide_enough(self, width: int) -> Optional[int]:
        """Return the smallest key whose width is at least `width`."""
        node = self.root
        if node is None or node.widest < width:
            return None
        while True:
            if node.left and node.left.widest >= width:
                node = node.left
            elif node.width >= width:
                return node.key
            else:
                node = node.right

    def ceiling(self, key: int) -> Optional[int]:
        """Return the smallest stored key that is at least `key`."""
        node, found = self.root, None
        while node:
            if node.key >= key:
                found, node = node.key, node.left
            else:
                node = node.right
        return found


class _FirstFitIndex:
    """Finds the leftmost gap that can hold an aligned block."""

    def __init__(self, alignment: int = 1) -> None:
        self._alignment = alignment
        self._by_start = _Treap()

    def align(self, address: int) -> int:
        """Round `address` up to a multiple of the alignment."""
        return (address + self._alignment - 1) // self._alignment * self._alignment

    def add(self, start: int, end: int) -> None:
        self._by_start.insert(start, max(0, end - self.align(start)))

    def discard(self, start: int, end: int) -> None:
        self._by_start.remove(start)

    def find(self, size: int) -> Optional[int]:
        return self._by_start.first_wide_enough(size)

    def largest(self) -> int:
        return self._by_start.root.widest if self._by_start.root else 0


class _BestFitIndex:
    """Finds the shortest gap that can hold a block.

    Gaps of equal length share one bucket, so the treap holds only the
    distinct lengths.
    """

    def __init__(self) -> None:
        self._lengths = _Treap()
        self._buckets: dict[int, dict[int, None]] = {}

    def align(self, address: int) -> int:
        return address

    def add(self, start: int, end: int) -> None:
        length = end - start
        if length not in self._buckets:
            self._buckets[length] = {}
            self._lengths.insert(length, length)
        self._buckets[length][start] = None

    def discard(self, start: int, end: int) -> None:
        length = end - start
        bucket = self._buckets[length]
        del bucket[start]
        if not bucket:
            del self._buckets[length]
            self._lengths.remove(length)

    def find(self, size: int) -> Optional[int]:
        length = self._lengths.ceiling(size)
        if length is None:
            return None
        return next(iter(self._buckets[length]))


class _FreeSpace:
    """The gaps of the memory, never empty and never touching each other."""

    def __init__(self, size: int, index: _FirstFitIndex | _BestFitIndex) -> None:
        self.index = index
        self.total = 0
        self._end_of: dict[int, int] = {}
        self._start_of: dict[int, int] = {}
        self._add(0, size)

    def _add(self, start: int, end: int) -> None:
        if start == end:
            return
        self._end_of[start] = end
        self._start_of[end] = start
        self.total += end - start
        self.index.add(start, end)

    def _remove(self, start: int) -> int:
        end = self._end_of.pop(start)
        del self._start_of[end]
        self.total -= end - start
        self.index.discard(start, end)
        return end

    def reserve(self, size: int) -> int:
        """Take `size` units from the gap that the index picks, or return -1."""
        start = self.index.find(size)
        if start is None:
            return -1
        end = self._remove(start)
        pointer = self.index.align(start)
        self._add(start, pointer)
        self._add(pointer + size, end)
        return pointer

    def extend(self, end_of_block: int, extra: int) -> bool:
        """Take `extra` units directly after a block, if they are free."""
        gap_end = self._end_of.get(end_of_block)
        if gap_end is None or end_of_block + extra >= gap_end:
            return False
        self._remove(end_of_block)
        self._add(end_of_block + extra, gap_end)
        return True

    def release(self, start: int, end: int) -> None:
        """Return [start, end) and merge it with the gaps on both sides."""
        if start in self._start_of:
            start = self._start_of[start]
            self._remove(start)
        if end in self._end_of:
            end = self._remove(end)
        self._add(start, end)


class _BlockAllocator:
    """Shared malloc and free. Subclasses choose the free-space index."""

    def __init__(self, size: int, index: _FirstFitIndex | _BestFitIndex) -> None:
        self._space = _FreeSpace(size, index)
        self._sizes: dict[int, int] = {}

    def is_live(self, pointer: int) -> bool:
        """Tell whether a live block starts at `pointer`."""
        _require_int(pointer, "pointer")
        return pointer in self._sizes

    def release(self, pointer: int) -> None:
        """Release the live block at `pointer`."""
        size = self._sizes.pop(pointer)
        self._space.release(pointer, pointer + size)

    def malloc(self, size: int) -> int:
        """Reserve `size` units and return the first address, or -1."""
        _require_int(size, "size", 1)
        pointer = self._space.reserve(size)
        if pointer != -1:
            self._sizes[pointer] = size
        return pointer

    def free(self, pointer: int) -> bool:
        """Release the block at `pointer`. Return False if none starts there."""
        if not self.is_live(pointer):
            return False
        self.release(pointer)
        return True


class Allocator(_BlockAllocator):
    """Leftmost fit over units 0 to size - 1."""

    def __init__(self, size: int = 1000) -> None:
        _require_int(size, "size", 1)
        super().__init__(size, _FirstFitIndex())

    def get_free_memory(self) -> int:
        """Return the number of free units."""
        return self._space.total

    def get_largest_free_block(self) -> int:
        """Return the length of the longest free run, or 0."""
        return self._space.index.largest()


class BestFitAllocator(_BlockAllocator):
    """Uses the shortest free run that is long enough."""

    def __init__(self, size: int = 1000) -> None:
        _require_int(size, "size", 1)
        super().__init__(size, _BestFitIndex())


class AlignedAllocator(_BlockAllocator):
    """Leftmost fit where every pointer is a multiple of `alignment`."""

    def __init__(self, size: int = 1000, alignment: int = 8) -> None:
        _require_int(size, "size", 1)
        _require_int(alignment, "alignment", 1)
        super().__init__(size, _FirstFitIndex(alignment))


class MemoryAllocator:
    """The form in which the caller passes the size back to free."""

    def __init__(self, total_capacity: int) -> None:
        _require_int(total_capacity, "total_capacity", 1)
        self._capacity = total_capacity
        self._blocks = Allocator(total_capacity)
        self._sizes: dict[int, int] = {}

    def allocate(self, size: int) -> int:
        """Return the address of a new block, or raise MemoryError."""
        address = self._blocks.malloc(size)
        if address == -1:
            raise MemoryError(f"no free run of {size} units")
        self._sizes[address] = size
        return address

    def free(self, address: int, size: int) -> None:
        """Release exactly the live block [address, address + size)."""
        _require_int(address, "address", 0)
        _require_int(size, "size", 1)
        if address + size > self._capacity:
            raise ValueError("the range leaves the memory")
        if address not in self._sizes:
            raise ValueError(f"no live block starts at {address}")
        if self._sizes[address] != size:
            raise ValueError(f"the block at {address} has {self._sizes[address]} units")
        del self._sizes[address]
        self._blocks.free(address)

    def get_free_memory(self) -> int:
        """Return the number of free units."""
        return self._blocks.get_free_memory()

    def get_largest_free_block(self) -> int:
        """Return the length of the longest free run, or 0."""
        return self._blocks.get_largest_free_block()


class ResizableAllocator(Allocator):
    """An Allocator that stores one byte per unit and can resize blocks."""

    def __init__(self, size: int = 1000) -> None:
        super().__init__(size)
        self._memory = bytearray(size)

    def _block_size(self, pointer: int) -> int:
        if not self.is_live(pointer):
            raise ValueError(f"no live block starts at {pointer}")
        return self._sizes[pointer]

    def write(self, pointer: int, data: bytes) -> None:
        """Store `data` at the start of the block."""
        raw = memoryview(data).tobytes()
        if len(raw) > self._block_size(pointer):
            raise ValueError("the data does not fit in the block")
        self._memory[pointer:pointer + len(raw)] = raw

    def read(self, pointer: int, count: int) -> bytes:
        """Return the first `count` bytes of the block."""
        _require_int(count, "count", 0)
        if count > self._block_size(pointer):
            raise ValueError("the read passes the end of the block")
        return bytes(self._memory[pointer:pointer + count])

    def realloc(self, pointer: int, new_size: int) -> int:
        """Resize the block, in place if possible, and return its address.

        Return -1 and keep the old block when there is no room.
        """
        _require_int(new_size, "new_size", 1)
        old_size = self._block_size(pointer)
        if new_size < old_size:
            self._space.release(pointer + new_size, pointer + old_size)
            self._sizes[pointer] = new_size
            return pointer
        if new_size == old_size:
            return pointer
        if self._space.extend(pointer + old_size, new_size - old_size):
            self._sizes[pointer] = new_size
            return pointer
        moved = self.malloc(new_size)
        if moved != -1:
            self._memory[moved:moved + old_size] = self._memory[pointer:pointer + old_size]
            self.free(pointer)
        return moved


class ThreadSafeAllocator:
    """Leftmost fit for callers on many threads, guarded by one lock."""

    def __init__(self, size: int = 1000) -> None:
        self._inner = Allocator(size)
        self._lock = Lock()

    def malloc(self, size: int) -> int:
        """Reserve `size` units and return the first address, or -1."""
        with self._lock:
            return self._inner.malloc(size)

    def free(self, pointer: int) -> bool:
        """Release the block at `pointer`. Return False if none starts there."""
        if not self._inner.is_live(pointer):
            return False
        with self._lock:
            self._inner.release(pointer)
        return True
