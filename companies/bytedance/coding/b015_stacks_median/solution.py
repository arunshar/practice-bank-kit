"""b015: min stack, max stack and running median, with the coded follow-ups.

Base problem:  MinStack, MaxStack, MedianFinder
Variants:      MinStackTwoStacks, PopMaxStack, running_medians, running_medians_json
Follow-ups:    RemovableMedian, MedianMaxStack, BoundedMedian, ReservoirQuantile,
               PublishedMedian

Shared rules: values are Python ints (bool is rejected with TypeError), an empty stack
raises IndexError, and a median or quantile of nothing raises ValueError.
"""
from __future__ import annotations

import heapq
import json
import math
import random
import threading
from typing import Iterable, Optional


def _check_int(value: int) -> int:
    """Return value unchanged, or raise TypeError when it is not a plain int."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"expected an int, got {value!r}")
    return value


# ---------------------------------------------------------------------------
# Part 1 and part 2: stacks that remember their extreme value
# ---------------------------------------------------------------------------


class MinStack:
    """Stack of ints. Every operation is O(1). For push it is amortized, because a list can grow."""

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


class MinStackTwoStacks:
    """Same contract as MinStack, with a second stack that holds only running minimums."""

    def __init__(self) -> None:
        self._values: list[int] = []
        self._minimums: list[int] = []

    def push(self, value: int) -> None:
        """Put value on top."""
        _check_int(value)
        self._values.append(value)
        # "<=" matters: an equal value needs its own record, or the first pop loses it.
        if not self._minimums or value <= self._minimums[-1]:
            self._minimums.append(value)

    def pop(self) -> int:
        """Remove and return the top value. Raise IndexError when empty."""
        if not self._values:
            raise IndexError("pop from an empty stack")
        value = self._values.pop()
        if value == self._minimums[-1]:
            self._minimums.pop()
        return value

    def top(self) -> int:
        """Return the top value without removing it. Raise IndexError when empty."""
        if not self._values:
            raise IndexError("top of an empty stack")
        return self._values[-1]

    def getMin(self) -> int:
        """Return the smallest stored value. Raise IndexError when empty."""
        if not self._minimums:
            raise IndexError("minimum of an empty stack")
        return self._minimums[-1]


class MaxStack:
    """Stack of ints with an O(1) maximum. It has no popMax."""

    def __init__(self) -> None:
        # Each entry is (value, maximum of this entry and everything below it).
        self._items: list[tuple[int, int]] = []

    def push(self, value: int) -> None:
        """Put value on top."""
        _check_int(value)
        largest = max(value, self._items[-1][1]) if self._items else value
        self._items.append((value, largest))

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

    def getMax(self) -> int:
        """Return the largest stored value. Raise IndexError when empty."""
        if not self._items:
            raise IndexError("maximum of an empty stack")
        return self._items[-1][1]


class _Node:
    """One element of the doubly linked list inside PopMaxStack."""

    __slots__ = ("value", "prev", "next", "alive")

    def __init__(self, value: int) -> None:
        self.value = value
        self.prev: _Node = self
        self.next: _Node = self
        self.alive = True


class PopMaxStack:
    """Max stack that can also remove its maximum from the middle.

    top, peekMax and getMax take O(1). push, pop and popMax take amortized O(log n).
    When several copies of the maximum exist, popMax removes the one nearest the top.
    """

    def __init__(self) -> None:
        # The sentinel closes the list into a ring, so sentinel.prev is the stack top.
        self._sentinel = _Node(0)
        # Heap entries are (-value, -serial, node). A larger serial means closer to the top.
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
        heapq.heappush(self._heap, (-value, -self._serial, node))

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

    def peekMax(self) -> int:
        """Return the largest stored value. Raise IndexError when empty."""
        if not self._size:
            raise IndexError("maximum of an empty stack")
        return -self._heap[0][0]  # _remove keeps the heap top alive

    def getMax(self) -> int:
        """Return the same answer as peekMax."""
        return self.peekMax()

    def popMax(self) -> int:
        """Remove and return the largest value, nearest the top on a tie."""
        if not self._size:
            raise IndexError("popMax from an empty stack")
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
        # Rebuild when dead entries outnumber live ones, so memory stays O(live values).
        if len(heap) > 2 * self._size + 16:
            self._heap = [entry for entry in heap if entry[2].alive]
            heapq.heapify(self._heap)
        return node.value


# ---------------------------------------------------------------------------
# Part 3: running median
# ---------------------------------------------------------------------------


class MedianFinder:
    """Median of a growing collection of ints. addNum is O(log n), findMedian is O(1)."""

    def __init__(self) -> None:
        # Invariants: every value in _low <= every value in _high, and
        # len(_low) is len(_high) or len(_high) + 1.
        self._low: list[int] = []  # lower half, negated, because heapq is a min-heap
        self._high: list[int] = []  # upper half

    def addNum(self, num: int) -> None:
        """Add one value."""
        _check_int(num)
        # Pass the value through the lower half, so the larger side gets a correct value.
        heapq.heappush(self._high, -heapq.heappushpop(self._low, -num))
        if len(self._high) > len(self._low):
            heapq.heappush(self._low, -heapq.heappop(self._high))

    def findMedian(self) -> float:
        """Return the median of all values so far. Raise ValueError when there are none."""
        if not self._low:
            raise ValueError("median of no values")
        if len(self._low) > len(self._high):
            return float(-self._low[0])
        return (self._high[0] - self._low[0]) / 2


def running_medians(nums: Iterable[int]) -> list[float]:
    """Return the median after each value of nums. An empty input gives an empty list."""
    finder = MedianFinder()
    medians = []
    for num in nums:
        finder.addNum(num)
        medians.append(finder.findMedian())
    return medians


def running_medians_json(text: str) -> str:
    """Solve the practice form: '{"nums":[1,2,3]}' gives '[1.0,1.5,2.0]'."""
    return json.dumps(running_medians(json.loads(text)["nums"]), separators=(",", ":"))


# ---------------------------------------------------------------------------
# Follow-ups 1 and 4: removal, and a max stack that also knows its median
# ---------------------------------------------------------------------------


class RemovableMedian:
    """Median of a changing multiset. add and remove are amortized O(log n), findMedian O(1)."""

    def __init__(self) -> None:
        self._low: list[tuple[int, int]] = []  # (-value, id)
        self._high: list[tuple[int, int]] = []  # (value, id)
        self._in_low: dict[int, bool] = {}  # live id -> True when it is in the lower half
        self._ids: dict[int, list[int]] = {}  # value -> live ids that hold it
        self._low_live = 0  # live counts, which differ from the physical heap lengths
        self._high_live = 0
        self._next_id = 0

    def __len__(self) -> int:
        """Return the number of stored values."""
        return self._low_live + self._high_live

    def add(self, value: int) -> None:
        """Add one copy of value."""
        _check_int(value)
        ident = self._next_id
        self._next_id += 1
        self._ids.setdefault(value, []).append(ident)
        if not self._low_live or value <= -self._low[0][0]:
            heapq.heappush(self._low, (-value, ident))
            self._in_low[ident] = True
            self._low_live += 1
        else:
            heapq.heappush(self._high, (value, ident))
            self._in_low[ident] = False
            self._high_live += 1
        self._restore()

    def remove(self, value: int) -> None:
        """Remove one copy of value. Raise ValueError when no copy is stored."""
        _check_int(value)
        ids = self._ids.get(value)
        if not ids:
            raise ValueError(f"{value} is not stored")
        ident = ids.pop()
        if not ids:
            del self._ids[value]
        # Dropping the id marks the heap entry as stale. It is deleted later.
        if self._in_low.pop(ident):
            self._low_live -= 1
        else:
            self._high_live -= 1
        self._restore()

    def findMedian(self) -> float:
        """Return the median of the stored values. Raise ValueError when there are none."""
        # This is a pure read, because every write leaves live values on both heap tops.
        if not self._low_live:
            raise ValueError("median of no values")
        if self._low_live > self._high_live:
            return float(-self._low[0][0])
        return (self._high[0][0] - self._low[0][0]) / 2

    def _restore(self) -> None:
        """Make both tops live, balance the live counts, and bound the stale entries."""
        self._prune()
        if self._low_live > self._high_live + 1:
            negated, ident = heapq.heappop(self._low)
            heapq.heappush(self._high, (-negated, ident))
            self._in_low[ident] = False
            self._low_live -= 1
            self._high_live += 1
        elif self._high_live > self._low_live:
            value, ident = heapq.heappop(self._high)
            heapq.heappush(self._low, (-value, ident))
            self._in_low[ident] = True
            self._high_live -= 1
            self._low_live += 1
        self._prune()

    def _prune(self) -> None:
        for heap in (self._low, self._high):
            while heap and heap[0][1] not in self._in_low:
                heapq.heappop(heap)
        if len(self._low) + len(self._high) > 2 * len(self) + 16:
            for heap in (self._low, self._high):
                heap[:] = [entry for entry in heap if entry[1] in self._in_low]
                heapq.heapify(heap)


class MedianMaxStack:
    """Max stack that also reports the median of the values it holds now."""

    def __init__(self) -> None:
        # The stack is unchanged. A second structure sees every push and every removal.
        self._stack = PopMaxStack()
        self._median = RemovableMedian()

    def push(self, value: int) -> None:
        """Put value on top."""
        self._stack.push(value)
        self._median.add(value)

    def pop(self) -> int:
        """Remove and return the top value. Raise IndexError when empty."""
        value = self._stack.pop()
        self._median.remove(value)
        return value

    def popMax(self) -> int:
        """Remove and return the largest value, nearest the top on a tie."""
        value = self._stack.popMax()
        self._median.remove(value)
        return value

    def top(self) -> int:
        """Return the top value. Raise IndexError when empty."""
        return self._stack.top()

    def getMax(self) -> int:
        """Return the largest stored value. Raise IndexError when empty."""
        return self._stack.peekMax()

    def findMedian(self) -> float:
        """Return the median of the stored values. Raise ValueError when there are none."""
        return self._median.findMedian()


# ---------------------------------------------------------------------------
# Follow-up 2: a small fixed range of values
# ---------------------------------------------------------------------------


class BoundedMedian:
    """Median of ints from low to high, both included. Memory does not grow with the stream."""

    def __init__(self, low: int = 0, high: int = 100) -> None:
        if _check_int(low) > _check_int(high):
            raise ValueError("low must not exceed high")
        self._low = low
        self._counts = [0] * (high - low + 1)
        self._total = 0

    def add(self, value: int) -> None:
        """Add one copy of value. Raise ValueError when it is outside the range."""
        self._counts[self._index(value)] += 1
        self._total += 1

    def remove(self, value: int) -> None:
        """Remove one copy. Raise ValueError when outside the range or not stored."""
        index = self._index(value)
        if not self._counts[index]:
            raise ValueError(f"{value} is not stored")
        self._counts[index] -= 1
        self._total -= 1

    def findMedian(self) -> float:
        """Return the median. Raise ValueError when there are no values."""
        if not self._total:
            raise ValueError("median of no values")
        # The two middle ranks (from 1) are equal when the total is odd.
        return (self._kth((self._total + 1) // 2) + self._kth(self._total // 2 + 1)) / 2

    def _index(self, value: int) -> int:
        # Without this check, value low - 1 would silently use the last counter.
        index = _check_int(value) - self._low
        if not 0 <= index < len(self._counts):
            raise ValueError(f"{value} is outside the allowed range")
        return index

    def _kth(self, rank: int) -> int:
        seen = 0
        for index, count in enumerate(self._counts):
            seen += count
            if seen >= rank:
                return self._low + index
        raise AssertionError("rank exceeds the number of values")


# ---------------------------------------------------------------------------
# Follow-up 3: a stream that does not fit in memory
# ---------------------------------------------------------------------------


class ReservoirQuantile:
    """Approximate quantiles from a uniform random sample of at most capacity values."""

    def __init__(self, capacity: int, seed: Optional[int] = None) -> None:
        if _check_int(capacity) < 1:
            raise ValueError("capacity must be at least 1")
        self._capacity = capacity
        self._sample: list[int] = []
        self._seen = 0
        self._random = random.Random(seed)

    def add(self, value: int) -> None:
        """Offer one stream value to the sample in O(1)."""
        _check_int(value)
        self._seen += 1
        if len(self._sample) < self._capacity:
            self._sample.append(value)
            return
        # Value number t is kept with probability capacity / t.
        slot = self._random.randrange(self._seen)
        if slot < self._capacity:
            self._sample[slot] = value

    def quantile(self, fraction: float) -> int:
        """Return the sample value at rank ceil(fraction * size), and at least rank 1."""
        if not 0 <= fraction <= 1:
            raise ValueError("fraction must be between 0 and 1")
        if not self._sample:
            raise ValueError("quantile of no values")
        # In floats, 0.07 * 100 is slightly above 7. Rounding keeps the ceiling at 7.
        rank = max(1, math.ceil(round(fraction * len(self._sample), 9)))
        return sorted(self._sample)[rank - 1]


# ---------------------------------------------------------------------------
# Follow-up 5: many reader threads, few writer threads
# ---------------------------------------------------------------------------


class PublishedMedian:
    """Thread-safe median. Writers take a lock, and readers take no lock."""

    def __init__(self) -> None:
        self._write_lock = threading.Lock()
        self._finder = MedianFinder()
        # One immutable (count, median) pair, replaced as a whole by each writer.
        self._snapshot: tuple[int, Optional[float]] = (0, None)

    def addNum(self, num: int) -> None:
        """Add one value and publish the new median."""
        with self._write_lock:
            self._finder.addNum(num)
            self._snapshot = (self._snapshot[0] + 1, self._finder.findMedian())

    def snapshot(self) -> tuple[int, Optional[float]]:
        """Return a matching (count, median) pair. The median is None when count is 0."""
        return self._snapshot

    def findMedian(self) -> float:
        """Return the latest published median. Raise ValueError when there are no values."""
        median = self._snapshot[1]
        if median is None:
            raise ValueError("median of no values")
        return median
