"""b024: memory allocator simulation.

Memory is a row of n units, numbered 0 to n - 1. All ranges are half open.
Free memory is kept as maximal gaps, so nothing is stored per unit and n can
be as large as 10**15.

BasicMemoryAllocator  sorted list of gaps, O(gaps) per allocation or released block
MemoryAllocator    segment tree over gap starts: allocate and free_block cost
                   O(log n), and free costs O(log n) per released block
BestFitAllocator   the same interface with a best-fit policy
AlignedAllocator   aligned block starts and automatic block ids (run_queries)
run_operations     batch driver for a list of operations
"""

from __future__ import annotations

from bisect import bisect_left, insort
from typing import Iterable, Sequence, Union

OwnerId = Union[int, str]


def _require_int(value: object, name: str, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


def _require_owner(owner: object) -> None:
    if isinstance(owner, bool) or not isinstance(owner, (int, str)):
        raise ValueError(f"id must be an integer or a string, got {owner!r}")


class BasicMemoryAllocator:
    """First fit over a list of free gaps sorted by start."""

    def __init__(self, n: int) -> None:
        _require_int(n, "n", 0)
        self._gaps: list[tuple[int, int]] = [(0, n)] if n > 0 else []
        self._blocks: dict[OwnerId, list[tuple[int, int]]] = {}

    def allocate(self, size: int, owner: OwnerId) -> int:
        """Reserve the leftmost run of `size` units and return its start, or -1."""
        _require_int(size, "size", 1)
        _require_owner(owner)
        for index, (start, end) in enumerate(self._gaps):
            if end - start < size:
                continue
            if end - start == size:
                self._gaps.pop(index)
            else:
                self._gaps[index] = (start + size, end)
            self._blocks.setdefault(owner, []).append((start, start + size))
            return start
        return -1

    def free(self, owner: OwnerId) -> int:
        """Release every block of the id and return the number of units."""
        _require_owner(owner)
        released = 0
        for start, end in self._blocks.pop(owner, []):
            self._release(start, end)
            released += end - start
        return released

    def _release(self, start: int, end: int) -> None:
        """Return [start, end) to the gap list and merge it with its neighbors."""
        gaps = self._gaps
        index = bisect_left(gaps, (start, end))
        if index > 0 and gaps[index - 1][1] == start:
            gaps[index - 1] = (gaps[index - 1][0], end)
        elif index < len(gaps) and gaps[index][0] == end:
            gaps[index] = (start, gaps[index][1])
        else:
            gaps.insert(index, (start, end))


class _GapStore:
    """Free gaps that can be found from either end in O(1).

    Subclasses add the search structure through _index and _unindex.
    """

    def __init__(self) -> None:
        self._end_of: dict[int, int] = {}
        self._start_of: dict[int, int] = {}

    def _index(self, start: int, end: int) -> None:
        raise NotImplementedError

    def _unindex(self, start: int, end: int) -> None:
        raise NotImplementedError

    def _add(self, start: int, end: int) -> None:
        self._end_of[start] = end
        self._start_of[end] = start
        self._index(start, end)

    def _discard(self, start: int) -> int:
        end = self._end_of.pop(start)
        del self._start_of[end]
        self._unindex(start, end)
        return end

    def release(self, start: int, end: int) -> None:
        """Return [start, end) to free memory and merge it with its neighbors."""
        left = self._start_of.get(start)
        if left is not None:
            self._discard(left)
            start = left
        if end in self._end_of:
            end = self._discard(end)
        self._add(start, end)


class _FirstFitStore(_GapStore):
    """Leftmost fit through a sparse max segment tree indexed by gap start.

    A leaf holds the usable length of its gap, counted from the first multiple
    of `alignment` inside it. Only nonzero nodes are stored.
    """

    def __init__(self, n: int, alignment: int = 1) -> None:
        super().__init__()
        self._alignment = alignment
        self._width = 1
        while self._width < n:
            self._width *= 2
        self._tree: dict[int, int] = {}

    def _aligned(self, position: int) -> int:
        return (position + self._alignment - 1) // self._alignment * self._alignment

    def _write(self, position: int, length: int) -> None:
        node = self._width + position
        tree = self._tree
        while node >= 1:
            if length:
                tree[node] = length
            else:
                tree.pop(node, None)
            length = max(length, tree.get(node ^ 1, 0))
            node //= 2

    def _index(self, start: int, end: int) -> None:
        self._write(start, max(0, end - self._aligned(start)))

    def _unindex(self, start: int, end: int) -> None:
        self._write(start, 0)

    def take(self, size: int) -> int:
        """Reserve the leftmost aligned run of `size` units, or return -1."""
        tree = self._tree
        if tree.get(1, 0) < size:
            return -1
        node = 1
        while node < self._width:
            node *= 2
            if tree.get(node, 0) < size:
                node += 1
        gap_start = node - self._width
        gap_end = self._discard(gap_start)
        start = self._aligned(gap_start)
        if gap_start < start:
            self._add(gap_start, start)
        if start + size < gap_end:
            self._add(start + size, gap_end)
        return start


class _BestFitStore(_GapStore):
    """Smallest sufficient gap, with the gaps grouped by length.

    `_lengths` is the sorted list of distinct gap lengths, and `_by_length`
    maps each length to the starts of the gaps that have it.
    """

    def __init__(self, n: int) -> None:
        super().__init__()
        self._lengths: list[int] = []
        self._by_length: dict[int, dict[int, None]] = {}

    def _index(self, start: int, end: int) -> None:
        length = end - start
        if length not in self._by_length:
            self._by_length[length] = {}
            insort(self._lengths, length)
        self._by_length[length][start] = None

    def _unindex(self, start: int, end: int) -> None:
        length = end - start
        group = self._by_length[length]
        del group[start]
        if not group:
            del self._by_length[length]
            del self._lengths[bisect_left(self._lengths, length)]

    def take(self, size: int) -> int:
        """Reserve `size` units at the front of the best-fitting gap, or return -1."""
        index = bisect_left(self._lengths, size)
        if index == len(self._lengths):
            return -1
        start = next(iter(self._by_length[self._lengths[index]]))
        end = self._discard(start)
        if start + size < end:
            self._add(start + size, end)
        return start


class MemoryAllocator:
    """First-fit allocator whose blocks can be released by id or by start."""

    _store_type: type = _FirstFitStore

    def __init__(self, n: int) -> None:
        _require_int(n, "n", 0)
        self._n = n
        self._gaps = self._store_type(n)
        if n > 0:
            self._gaps.release(0, n)
        self._blocks: dict[OwnerId, dict[int, int]] = {}  # id -> {start: size}

    def allocate(self, size: int, owner: OwnerId) -> int:
        """Reserve `size` consecutive units and return the first index, or -1."""
        _require_int(size, "size", 1)
        _require_owner(owner)
        start = self._gaps.take(size)
        if start != -1:
            self._blocks.setdefault(owner, {})[start] = size
        return start

    def free(self, owner: OwnerId) -> int:
        """Release every block of the id and return the number of units."""
        _require_owner(owner)
        blocks = self._blocks.pop(owner, {})
        for start, size in blocks.items():
            self._gaps.release(start, start + size)
        return sum(blocks.values())

    def free_block(self, start: int) -> int:
        """Release the block that begins at `start` and return its size, or 0."""
        _require_int(start, "start", 0)
        if start >= self._n:
            raise ValueError(f"start must be below {self._n}, got {start}")
        for owner, blocks in self._blocks.items():
            if start in blocks:
                size = blocks.pop(start)
                if not blocks:
                    del self._blocks[owner]
                self._gaps.release(start, start + size)
                return size
        return 0


class BestFitAllocator(MemoryAllocator):
    """MemoryAllocator that places each block in the shortest gap that fits."""

    _store_type = _BestFitStore


class AlignedAllocator:
    """Allocator with aligned block starts and block ids 1, 2, 3, ...

    `memory` gives the initial state, where 0 is free and 1 is occupied.
    """

    def __init__(self, memory: Sequence[int], alignment: int = 8) -> None:
        _require_int(alignment, "alignment", 1)
        for unit in memory:
            if isinstance(unit, bool) or unit not in (0, 1):
                raise ValueError(f"memory units must be 0 or 1, got {unit!r}")
        self._gaps = _FirstFitStore(len(memory), alignment)
        run_start = 0
        for index, unit in enumerate(memory):
            if unit == 1:
                if run_start < index:
                    self._gaps.release(run_start, index)
                run_start = index + 1
        if run_start < len(memory):
            self._gaps.release(run_start, len(memory))
        self._blocks: dict[int, tuple[int, int]] = {}  # block id -> (start, size)
        self._next_id = 1

    def alloc(self, size: int) -> int:
        """Reserve an aligned block and return its first index, or -1."""
        _require_int(size, "size", 1)
        start = self._gaps.take(size)
        if start != -1:
            self._blocks[self._next_id] = (start, size)
            self._next_id += 1
        return start

    def erase(self, block_id: int) -> int:
        """Release one block and return its size, or 0 when it is not live."""
        _require_int(block_id, "block_id", 1)
        block = self._blocks.pop(block_id, None)
        if block is None:
            return 0
        start, size = block
        self._gaps.release(start, start + size)
        return size


def run_queries(
    memory: Sequence[int], queries: Iterable[Sequence], alignment: int = 8
) -> list[int]:
    """Run ("alloc", x) and ("erase", id) entries and collect the results."""
    allocator = AlignedAllocator(memory, alignment)
    results: list[int] = []
    for query in queries:
        name, *arguments = query if query else (None,)
        if name == "alloc" and len(arguments) == 1:
            results.append(allocator.alloc(*arguments))
        elif name == "erase" and len(arguments) == 1:
            results.append(allocator.erase(*arguments))
        else:
            raise ValueError(f"unknown query: {query!r}")
    return results


def run_operations(n: int, operations: Iterable[Sequence]) -> list[int]:
    """Run ("allocate", size, id) and ("free", id) entries and collect the results."""
    allocator = MemoryAllocator(n)
    results: list[int] = []
    for operation in operations:
        name, *arguments = operation if operation else (None,)
        if name == "allocate" and len(arguments) == 2:
            results.append(allocator.allocate(*arguments))
        elif name == "free" and len(arguments) == 1:
            results.append(allocator.free(*arguments))
        else:
            raise ValueError(f"unknown operation: {operation!r}")
    return results
