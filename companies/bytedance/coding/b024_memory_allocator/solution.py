"""b024: simulate a memory allocator.

Memory is a row of n units, numbered from 0. Every range below is half open:
[start, end) holds start and leaves out end.

AlignedAllocator   base problem: aligned starts, automatic block ids, pre-occupied cells
run_queries        base problem driven by a list of alloc and erase queries
BasicMemoryAllocator  caller ids, short version with a sorted list of gaps
MemoryAllocator    caller ids in O(log n) per allocation, plus free_block
BestFitAllocator   the same calls, but it picks the smallest gap that fits
run_operations     batch driver for the caller-id version
"""

from __future__ import annotations

from bisect import bisect_left, insort
from typing import Iterable, Sequence, Union

OwnerId = Union[int, str]


def _check_int(value: object, name: str, minimum: int) -> None:
    """Reject bool, non-integers and values below the minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


def _check_owner(owner: object) -> None:
    """Ids are integers (0 and negatives are fine) or strings."""
    if isinstance(owner, bool) or not isinstance(owner, (int, str)):
        raise ValueError(f"id must be an integer or a string, got {owner!r}")


class BasicMemoryAllocator:
    """Variant 1, short version: first fit over a sorted list of free gaps."""

    def __init__(self, n: int) -> None:
        _check_int(n, "n", 0)
        self._gaps: list[tuple[int, int]] = [(0, n)] if n else []
        self._blocks: dict[OwnerId, list[tuple[int, int]]] = {}

    def allocate(self, size: int, owner: OwnerId) -> int:
        _check_int(size, "size", 1)
        _check_owner(owner)
        for index, (start, end) in enumerate(self._gaps):
            if end - start >= size:
                rest = (start + size, end)
                # An exact fit removes the gap, so no empty gap is ever stored.
                self._gaps[index:index + 1] = [rest] if rest[0] < end else []
                self._blocks.setdefault(owner, []).append((start, start + size))
                return start
        return -1

    def free(self, owner: OwnerId) -> int:
        _check_owner(owner)
        released = self._blocks.pop(owner, [])
        if not released:
            return 0
        merged: list[tuple[int, int]] = []
        for start, end in sorted(self._gaps + released):
            if merged and merged[-1][1] == start:  # touching gaps become one
                merged[-1] = (merged[-1][0], end)
            else:
                merged.append((start, end))
        self._gaps = merged
        return sum(end - start for start, end in released)


class _FirstFitGaps:
    """Free gaps with an O(log n) leftmost fit.

    Two dictionaries find the neighbor gaps of a released range in O(1).
    A max segment tree is indexed by gap start. Leaf g holds the usable length
    of the gap that starts at g. The tree is a dictionary that stores only
    nonzero nodes, so its size depends on the number of gaps and not on n.
    """

    def __init__(self, n: int, alignment: int = 1) -> None:
        self._alignment = alignment
        self._leaves = 1
        while self._leaves < n:
            self._leaves *= 2
        self._best: dict[int, int] = {}
        self._end_of: dict[int, int] = {}    # gap start -> gap end
        self._start_of: dict[int, int] = {}  # gap end -> gap start

    def _align_up(self, position: int) -> int:
        return -(-position // self._alignment) * self._alignment

    def _set_leaf(self, position: int, value: int) -> None:
        node = self._leaves + position
        while node and self._best.get(node, 0) != value:
            if value:
                self._best[node] = value
            else:
                del self._best[node]
            sibling_value = self._best.get(node ^ 1, 0) if node > 1 else 0
            value = max(value, sibling_value)
            node //= 2

    def _insert(self, start: int, end: int) -> None:
        self._end_of[start] = end
        self._start_of[end] = start
        self._set_leaf(start, max(0, end - self._align_up(start)))

    def _remove(self, start: int) -> int:
        end = self._end_of.pop(start)
        del self._start_of[end]
        self._set_leaf(start, 0)
        return end

    def take(self, size: int) -> int:
        """Reserve the leftmost legal range of this size, or return -1."""
        if self._best.get(1, 0) < size:
            return -1
        node = 1
        while node < self._leaves:
            node *= 2                             # try the left child first
            if self._best.get(node, 0) < size:
                node += 1                         # so the right child must fit
        gap_start = node - self._leaves
        gap_end = self._remove(gap_start)
        start = self._align_up(gap_start)
        if gap_start < start:
            self._insert(gap_start, start)
        if start + size < gap_end:
            self._insert(start + size, gap_end)
        return start

    def give(self, start: int, end: int) -> None:
        """Release [start, end) and join it with the gaps that touch it."""
        if start in self._start_of:       # a gap ends exactly at start
            start = self._start_of[start]
            self._remove(start)
        if end in self._end_of:           # a gap starts exactly at end
            end = self._remove(end)
        self._insert(start, end)


class _BestFitGaps:
    """Free gaps sorted by (length, start), for the smallest gap that fits."""

    def __init__(self, n: int) -> None:
        self._by_length: list[tuple[int, int]] = []
        self._end_of: dict[int, int] = {}
        self._start_of: dict[int, int] = {}

    def _insert(self, start: int, end: int) -> None:
        insort(self._by_length, (end - start, start))
        self._end_of[start] = end
        self._start_of[end] = start

    def _remove(self, start: int) -> int:
        end = self._end_of.pop(start)
        del self._start_of[end]
        del self._by_length[bisect_left(self._by_length, (end - start, start))]
        return end

    def take(self, size: int) -> int:
        index = bisect_left(self._by_length, (size, 0))
        if index == len(self._by_length):
            return -1
        start = self._by_length[index][1]
        end = self._remove(start)
        if start + size < end:
            self._insert(start + size, end)
        return start

    def give(self, start: int, end: int) -> None:
        if start in self._start_of:
            start = self._start_of[start]
            self._remove(start)
        if end in self._end_of:
            end = self._remove(end)
        self._insert(start, end)


class MemoryAllocator:
    """Variant 1: leftmost fit, and free(id) releases every block of the id."""

    _gap_store: type = _FirstFitGaps

    def __init__(self, n: int) -> None:
        _check_int(n, "n", 0)
        self._n = n
        self._gaps = self._gap_store(n)
        if n:
            self._gaps.give(0, n)
        self._blocks: dict[OwnerId, dict[int, int]] = {}  # id -> {start: size}
        self._owner_at: dict[int, OwnerId] = {}           # block start -> id

    def allocate(self, size: int, owner: OwnerId) -> int:
        """Reserve `size` units and return the first index, or -1."""
        _check_int(size, "size", 1)
        _check_owner(owner)
        start = self._gaps.take(size)
        if start >= 0:
            self._blocks.setdefault(owner, {})[start] = size
            self._owner_at[start] = owner
        return start

    def free(self, owner: OwnerId) -> int:
        """Release all blocks of the id and return the number of units."""
        _check_owner(owner)
        blocks = self._blocks.pop(owner, {})
        for start, size in blocks.items():
            del self._owner_at[start]
            self._gaps.give(start, start + size)
        return sum(blocks.values())

    def free_block(self, start: int) -> int:
        """Release only the block whose first unit is `start`.

        Return its size, or 0 when no live block begins there.
        """
        _check_int(start, "start", 0)
        if start >= self._n:
            raise ValueError(f"start must be below {self._n}, got {start}")
        if start not in self._owner_at:
            return 0
        owner = self._owner_at.pop(start)
        size = self._blocks[owner].pop(start)
        if not self._blocks[owner]:
            del self._blocks[owner]
        self._gaps.give(start, start + size)
        return size


class BestFitAllocator(MemoryAllocator):
    """Variant 3: same calls as MemoryAllocator, but it uses the smallest gap that fits."""

    _gap_store = _BestFitGaps


class AlignedAllocator:
    """Base problem: blocks start at multiples of `alignment` and get ids 1, 2, 3, ...

    `memory` lists the units at the start: 0 is free and 1 is occupied. Units
    that are occupied at the start belong to no block and are never released.
    """

    def __init__(self, memory: Sequence[int], alignment: int = 8) -> None:
        _check_int(alignment, "alignment", 1)
        for unit in memory:
            if isinstance(unit, bool) or unit not in (0, 1):
                raise ValueError(f"memory units must be 0 or 1, got {unit!r}")
        self._gaps = _FirstFitGaps(len(memory), alignment)
        gap_start = 0
        for index in range(len(memory) + 1):
            if index == len(memory) or memory[index] == 1:
                if gap_start < index:
                    self._gaps.give(gap_start, index)
                gap_start = index + 1
        self._blocks: dict[int, tuple[int, int]] = {}  # id -> (start, size)
        self._next_id = 1

    def alloc(self, size: int) -> int:
        """Return the first index of the new block, or -1 when nothing fits. Failures use no id."""
        _check_int(size, "size", 1)
        start = self._gaps.take(size)
        if start >= 0:
            self._blocks[self._next_id] = (start, size)
            self._next_id += 1
        return start

    def erase(self, block_id: int) -> int:
        """Return the number of cells freed, or 0 when no live block has this id."""
        _check_int(block_id, "block_id", 1)
        if block_id not in self._blocks:
            return 0
        start, size = self._blocks.pop(block_id)
        self._gaps.give(start, start + size)
        return size


def run_queries(
    memory: Sequence[int], queries: Iterable[Sequence], alignment: int = 8
) -> list[int]:
    """Return one result per query, for ("alloc", x) and ("erase", id) entries."""
    allocator = AlignedAllocator(memory, alignment)
    results: list[int] = []
    for query in queries:
        if len(query) == 2 and query[0] == "alloc":
            results.append(allocator.alloc(query[1]))
        elif len(query) == 2 and query[0] == "erase":
            results.append(allocator.erase(query[1]))
        else:
            raise ValueError(f"unknown query: {query!r}")
    return results


def run_operations(n: int, operations: Iterable[Sequence]) -> list[int]:
    """Run ("allocate", size, id) and ("free", id) in order.

    Return one result per operation.
    """
    allocator = MemoryAllocator(n)
    results: list[int] = []
    for operation in operations:
        if len(operation) == 3 and operation[0] == "allocate":
            results.append(allocator.allocate(operation[1], operation[2]))
        elif len(operation) == 2 and operation[0] == "free":
            results.append(allocator.free(operation[1]))
        else:
            raise ValueError(f"unknown operation: {operation!r}")
    return results
