"""s048: contiguous memory pool with allocate(size) and free(offset)."""

from __future__ import annotations

from bisect import bisect_left, insort
from collections import OrderedDict
from heapq import heapify, heappop, heappush
from itertools import islice
from typing import Optional


def _check_int(value: object, name: str, minimum: int) -> None:
    """Reject bool, non-integers and values below the minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


class _Block:
    """One node of the block list. It covers [offset, offset + size)."""

    __slots__ = ("offset", "size", "is_free", "prev", "next")

    def __init__(self, offset: int, size: int, is_free: bool) -> None:
        self.offset = offset
        self.size = size
        self.is_free = is_free
        self.prev: _Block = self
        self.next: _Block = self


def _insert_after(left: _Block, block: _Block) -> None:
    block.prev, block.next = left, left.next
    left.next.prev = block
    left.next = block


def _unlink(block: _Block) -> None:
    block.prev.next = block.next
    block.next.prev = block.prev


class MemoryPool:
    """A fixed pool of n units that uses the lowest offset that fits."""

    # The list holds every block, free or used, in address order. It is
    # circular through one sentinel. The sentinel counts as used, so a merge
    # stops at both ends of the pool without a special case.
    # Invariant: two free blocks are never neighbors.

    def __init__(self, n: int) -> None:
        """Create a pool whose n units are all free."""
        _check_int(n, "n", 0)
        self._sentinel = _Block(-1, 0, False)
        self._live: dict[int, _Block] = {}  # offset -> used block
        if n:
            whole = _Block(0, n, True)
            _insert_after(self._sentinel, whole)
            self._index_add(whole)

    def allocate(self, size: int) -> Optional[int]:
        """Reserve `size` adjacent units and return the first offset.

        Return None and change nothing when no free run is long enough.
        """
        _check_int(size, "size", 1)
        block = self._find(size)
        if block is None:
            return None
        self._index_remove(block)
        if block.size > size:  # split: the tail stays free
            rest = _Block(block.offset + size, block.size - size, True)
            _insert_after(block, rest)
            self._index_add(rest)
            block.size = size
        block.is_free = False
        self._live[block.offset] = block
        return block.offset

    def free(self, offset: int) -> int:
        """Release the region that starts at `offset` and return its size.

        Raise ValueError when no live region starts there.
        """
        _check_int(offset, "offset", 0)
        block = self._live.pop(offset, None)
        if block is None:
            raise ValueError(f"no live region starts at {offset}")
        released = block.size
        block.is_free = True
        right = block.next
        if right.is_free:
            self._index_remove(right)
            block.size += right.size
            _unlink(right)
        left = block.prev
        if left.is_free:
            self._index_remove(left)
            left.size += block.size
            _unlink(block)
            block = left
        self._index_add(block)
        return released

    def free_runs(self) -> list[tuple[int, int]]:
        """Return the free runs as (offset, length), from left to right."""
        runs = []
        block = self._sentinel.next
        while block is not self._sentinel:
            if block.is_free:
                runs.append((block.offset, block.size))
            block = block.next
        return runs

    # The three methods below are the strategy. Subclasses replace them.

    def _find(self, size: int) -> Optional[_Block]:
        block = self._sentinel.next
        while block is not self._sentinel:
            if block.is_free and block.size >= size:
                return block
            block = block.next
        return None

    def _index_add(self, block: _Block) -> None:
        """Called after a free block gets its final offset and size."""

    def _index_remove(self, block: _Block) -> None:
        """Called before a free block changes size or stops being free."""


class SmallestFitPool(MemoryPool):
    """Same calls as MemoryPool, but it uses the shortest run that fits.

    The lowest offset wins among runs of equal length.
    """

    def __init__(self, n: int) -> None:
        """Create a pool whose n units are all free."""
        self._by_size: list[tuple[int, int]] = []  # sorted (size, offset)
        self._free_at: dict[int, _Block] = {}
        super().__init__(n)

    def _find(self, size: int) -> Optional[_Block]:
        index = bisect_left(self._by_size, (size, 0))
        if index == len(self._by_size):
            return None
        return self._free_at[self._by_size[index][1]]

    def _index_add(self, block: _Block) -> None:
        insort(self._by_size, (block.size, block.offset))
        self._free_at[block.offset] = block

    def _index_remove(self, block: _Block) -> None:
        del self._by_size[bisect_left(self._by_size, (block.size, block.offset))]
        del self._free_at[block.offset]


class FastPool(MemoryPool):
    """Same calls as MemoryPool, but any legal offset may be returned.

    A request still succeeds whenever some free run is long enough.
    """

    # Class k holds the free blocks with 2^k <= size < 2^(k+1). Bit k of
    # _nonempty is set when class k holds at least one block. A class is an
    # OrderedDict, because a plain dict scans the slots of deleted entries
    # each time the code asks for the first block.
    _PROBES = 8

    def __init__(self, n: int) -> None:
        """Create a pool whose n units are all free."""
        self._classes: dict[int, OrderedDict[int, _Block]] = {}
        self._nonempty = 0
        super().__init__(n)

    def _find(self, size: int) -> Optional[_Block]:
        k = size.bit_length() - 1
        own = self._classes.get(k, {})
        # 1. Try a few blocks of the request's own class. They may be too short.
        for block in islice(own.values(), self._PROBES):
            if block.size >= size:
                return block
        # 2. Every block of a higher class is long enough.
        higher = self._nonempty >> (k + 1)
        if higher:
            step = (higher & -higher).bit_length()  # lowest set bit, from 1
            return next(iter(self._classes[k + step].values()))
        # 3. Look at the rest, so a request never fails while a run fits.
        for block in islice(own.values(), self._PROBES, None):
            if block.size >= size:
                return block
        return None

    def _index_add(self, block: _Block) -> None:
        k = block.size.bit_length() - 1
        self._classes.setdefault(k, OrderedDict())[block.offset] = block
        self._nonempty |= 1 << k

    def _index_remove(self, block: _Block) -> None:
        k = block.size.bit_length() - 1
        del self._classes[k][block.offset]
        if not self._classes[k]:
            self._nonempty &= ~(1 << k)


class PowerOfTwoPool:
    """A pool whose regions have 2^k units and start at multiples of 2^k."""

    # _free[k] holds the offsets of the free pieces of size 2^k. _heaps[k]
    # gives the lowest one. A heap entry that is no longer in the set is stale.
    # _trim rebuilds a heap when most of its entries are stale.

    def __init__(self, n: int) -> None:
        """Create a pool whose n units are all free."""
        _check_int(n, "n", 0)
        self._orders = n.bit_length()
        self._free: list[set[int]] = [set() for _ in range(self._orders)]
        self._heaps: list[list[int]] = [[] for _ in range(self._orders)]
        self._live: dict[int, int] = {}  # offset -> order
        offset = 0
        for order in reversed(range(self._orders)):  # one piece per 1 bit of n
            if n >> order & 1:
                self._add(order, offset)
                offset += 1 << order

    def _add(self, order: int, offset: int) -> None:
        self._free[order].add(offset)
        heappush(self._heaps[order], offset)
        self._trim(order)

    def _trim(self, order: int) -> None:
        heap = self._heaps[order]
        if len(heap) > 2 * len(self._free[order]) + 8:
            heap[:] = self._free[order]
            heapify(heap)

    def _pop_lowest(self, order: int) -> int:
        while True:
            offset = heappop(self._heaps[order])
            if offset in self._free[order]:
                self._free[order].remove(offset)
                self._trim(order)
                return offset

    def allocate(self, size: int) -> Optional[int]:
        """Reserve `size` units, rounded up to a power of two.

        Return the first offset, or None when no free piece is large enough.
        """
        _check_int(size, "size", 1)
        wanted = (size - 1).bit_length()  # smallest k with 2^k >= size
        for order in range(wanted, self._orders):
            if self._free[order]:
                break
        else:
            return None
        offset = self._pop_lowest(order)
        while order > wanted:  # keep the left half, free the right half
            order -= 1
            self._add(order, offset + (1 << order))
        self._live[offset] = wanted
        return offset

    def free(self, offset: int) -> int:
        """Release the region at `offset` and return its rounded size.

        Raise ValueError when no live region starts there.
        """
        _check_int(offset, "offset", 0)
        if offset not in self._live:
            raise ValueError(f"no live region starts at {offset}")
        order = self._live.pop(offset)
        released = 1 << order
        # The partner of a piece differs from it in exactly one address bit.
        while offset ^ (1 << order) in self._free[order]:
            self._free[order].remove(offset ^ (1 << order))
            self._trim(order)
            offset &= ~(1 << order)
            order += 1
        self._add(order, offset)
        return released
