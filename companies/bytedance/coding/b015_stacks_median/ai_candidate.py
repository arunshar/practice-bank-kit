"""Min stack, max stack and running median, with the variants and follow-ups.

The stacks store the running extreme next to each value, so every query is O(1).
The median structures split the values into a lower max-heap and an upper min-heap.
Values are plain ints. Empty stacks raise IndexError and empty medians raise ValueError.
"""
from __future__ import annotations

import heapq
import json
import math
import random
import threading
from typing import Iterable, Optional


def _require_int(value: int) -> int:
    """Return value, or raise TypeError when it is not a plain int."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"expected an int, got {value!r}")
    return value


class MinStack:
    """Stack with an O(1) minimum, stored as (value, running minimum) pairs."""

    def __init__(self) -> None:
        self._entries: list[tuple[int, int]] = []

    def push(self, value: int) -> None:
        """Put value on top."""
        _require_int(value)
        minimum = min(value, self._entries[-1][1]) if self._entries else value
        self._entries.append((value, minimum))

    def pop(self) -> int:
        """Remove and return the top value."""
        self._require_items()
        return self._entries.pop()[0]

    def top(self) -> int:
        """Return the top value."""
        self._require_items()
        return self._entries[-1][0]

    def getMin(self) -> int:
        """Return the smallest value in the stack."""
        self._require_items()
        return self._entries[-1][1]

    def _require_items(self) -> None:
        if not self._entries:
            raise IndexError("the stack is empty")


class MinStackTwoStacks:
    """MinStack variant with a separate stack of running minimums."""

    def __init__(self) -> None:
        self._values: list[int] = []
        self._mins: list[int] = []

    def push(self, value: int) -> None:
        """Put value on top."""
        _require_int(value)
        self._values.append(value)
        if not self._mins or value <= self._mins[-1]:
            self._mins.append(value)

    def pop(self) -> int:
        """Remove and return the top value."""
        self._require_items()
        value = self._values.pop()
        if value == self._mins[-1]:
            self._mins.pop()
        return value

    def top(self) -> int:
        """Return the top value."""
        self._require_items()
        return self._values[-1]

    def getMin(self) -> int:
        """Return the smallest value in the stack."""
        self._require_items()
        return self._mins[-1]

    def _require_items(self) -> None:
        if not self._values:
            raise IndexError("the stack is empty")


class MaxStack:
    """Stack with an O(1) maximum, stored as (value, running maximum) pairs."""

    def __init__(self) -> None:
        self._entries: list[tuple[int, int]] = []

    def push(self, value: int) -> None:
        """Put value on top."""
        _require_int(value)
        maximum = max(value, self._entries[-1][1]) if self._entries else value
        self._entries.append((value, maximum))

    def pop(self) -> int:
        """Remove and return the top value."""
        self._require_items()
        return self._entries.pop()[0]

    def top(self) -> int:
        """Return the top value."""
        self._require_items()
        return self._entries[-1][0]

    def getMax(self) -> int:
        """Return the largest value in the stack."""
        self._require_items()
        return self._entries[-1][1]

    def _require_items(self) -> None:
        if not self._entries:
            raise IndexError("the stack is empty")


class _Node:
    """Doubly linked list node used by PopMaxStack."""

    __slots__ = ("value", "prev", "next", "removed")

    def __init__(self, value: int) -> None:
        self.value = value
        self.prev: Optional[_Node] = None
        self.next: Optional[_Node] = None
        self.removed = False


class PopMaxStack:
    """Max stack with popMax, built from a linked list and a lazily cleaned max-heap.

    push, pop and popMax are amortized O(log n). top, peekMax and getMax are O(1).
    popMax removes the copy of the maximum that is nearest the top.
    """

    def __init__(self) -> None:
        self._head = _Node(0)
        self._tail = self._head
        self._heap: list[tuple[int, int, _Node]] = []  # (-value, -push order, node)
        self._pushes = 0
        self._size = 0

    def __len__(self) -> int:
        """Return the number of values in the stack."""
        return self._size

    def push(self, value: int) -> None:
        """Put value on top."""
        _require_int(value)
        node = _Node(value)
        node.prev = self._tail
        self._tail.next = node
        self._tail = node
        self._pushes += 1
        self._size += 1
        heapq.heappush(self._heap, (-value, -self._pushes, node))

    def pop(self) -> int:
        """Remove and return the top value."""
        self._require_items()
        return self._detach(self._tail)

    def top(self) -> int:
        """Return the top value."""
        self._require_items()
        return self._tail.value

    def peekMax(self) -> int:
        """Return the largest value in the stack."""
        self._require_items()
        return -self._heap[0][0]

    def getMax(self) -> int:
        """Alias of peekMax, for parity with MaxStack."""
        return self.peekMax()

    def popMax(self) -> int:
        """Remove and return the largest value."""
        self._require_items()
        return self._detach(self._heap[0][2])

    def _require_items(self) -> None:
        if not self._size:
            raise IndexError("the stack is empty")

    def _detach(self, node: _Node) -> int:
        """Unlink node from the list and drop removed entries from the heap."""
        node.prev.next = node.next
        if node.next is None:
            self._tail = node.prev
        else:
            node.next.prev = node.prev
        node.prev = node.next = None
        node.removed = True
        self._size -= 1
        while self._heap and self._heap[0][2].removed:
            heapq.heappop(self._heap)
        if len(self._heap) - self._size > 16:
            self._heap = [entry for entry in self._heap if not entry[2].removed]
            heapq.heapify(self._heap)
        return node.value


class MedianFinder:
    """Running median with two balanced heaps. addNum is O(log n), findMedian is O(1)."""

    def __init__(self) -> None:
        self._lower: list[int] = []  # negated values, so the largest is on top
        self._upper: list[int] = []

    def addNum(self, num: int) -> None:
        """Record one value."""
        _require_int(num)
        if not self._lower or num <= -self._lower[0]:
            heapq.heappush(self._lower, -num)
        else:
            heapq.heappush(self._upper, num)
        if len(self._lower) > len(self._upper) + 1:
            heapq.heappush(self._upper, -heapq.heappop(self._lower))
        elif len(self._upper) > len(self._lower):
            heapq.heappush(self._lower, -heapq.heappop(self._upper))

    def findMedian(self) -> float:
        """Return the median of every value recorded so far."""
        if not self._lower:
            raise ValueError("no values recorded")
        if len(self._lower) > len(self._upper):
            return float(-self._lower[0])
        return (self._upper[0] - self._lower[0]) / 2


def running_medians(nums: Iterable[int]) -> list[float]:
    """Return the median after each insertion."""
    finder = MedianFinder()
    result: list[float] = []
    for num in nums:
        finder.addNum(num)
        result.append(finder.findMedian())
    return result


def running_medians_json(text: str) -> str:
    """Read '{"nums":[...]}' and return the running medians as a compact JSON array."""
    nums = json.loads(text)["nums"]
    return json.dumps(running_medians(nums), separators=(",", ":"))


class RemovableMedian:
    """Two-heap median with lazy deletion.

    add and remove are amortized O(log n), and findMedian is O(1). Every stored copy has
    its own id. A removed id stays in its heap until it reaches the top or a cleanup runs.
    """

    def __init__(self) -> None:
        self._lower: list[tuple[int, int]] = []  # (-value, id)
        self._upper: list[tuple[int, int]] = []  # (value, id)
        self._live: set[int] = set()
        self._ids_by_value: dict[int, list[int]] = {}
        self._lower_size = 0  # live entries only
        self._upper_size = 0
        self._next_id = 0

    def __len__(self) -> int:
        """Return the number of stored values."""
        return self._lower_size + self._upper_size

    def add(self, value: int) -> None:
        """Store one copy of value."""
        _require_int(value)
        ident = self._next_id
        self._next_id += 1
        self._live.add(ident)
        self._ids_by_value.setdefault(value, []).append(ident)
        if self._belongs_to_lower(value):
            heapq.heappush(self._lower, (-value, ident))
            self._lower_size += 1
        else:
            heapq.heappush(self._upper, (value, ident))
            self._upper_size += 1
        self._rebalance()

    def remove(self, value: int) -> None:
        """Remove one copy of value, or raise ValueError when none is stored."""
        _require_int(value)
        idents = self._ids_by_value.get(value)
        if not idents:
            raise ValueError(f"{value} is not stored")
        self._live.remove(idents.pop())
        if not idents:
            del self._ids_by_value[value]
        if self._belongs_to_lower(value):
            self._lower_size -= 1
        else:
            self._upper_size -= 1
        self._rebalance()

    def findMedian(self) -> float:
        """Return the median of the stored values."""
        if not len(self):
            raise ValueError("no values stored")
        if self._lower_size > self._upper_size:
            return float(-self._lower[0][0])
        return (self._upper[0][0] - self._lower[0][0]) / 2

    def _belongs_to_lower(self, value: int) -> bool:
        return not self._lower_size or value <= -self._lower[0][0]

    def _rebalance(self) -> None:
        """Restore the size rule on live counts and leave a live entry on both tops."""
        self._drop_removed()
        if self._lower_size > self._upper_size + 1:
            negated, ident = heapq.heappop(self._lower)
            heapq.heappush(self._upper, (-negated, ident))
            self._lower_size -= 1
            self._upper_size += 1
        elif self._upper_size > self._lower_size:
            value, ident = heapq.heappop(self._upper)
            heapq.heappush(self._lower, (-value, ident))
            self._upper_size -= 1
            self._lower_size += 1
        self._drop_removed()

    def _drop_removed(self) -> None:
        for heap in (self._lower, self._upper):
            while heap and heap[0][1] not in self._live:
                heapq.heappop(heap)
        if len(self._lower) + len(self._upper) > 2 * len(self._live) + 16:
            for heap in (self._lower, self._upper):
                heap[:] = [entry for entry in heap if entry[1] in self._live]
                heapq.heapify(heap)


class MedianMaxStack:
    """Max stack that also reports the median of the values it holds now."""

    def __init__(self) -> None:
        self._stack = PopMaxStack()
        self._values = RemovableMedian()

    def push(self, value: int) -> None:
        """Put value on top."""
        self._stack.push(value)
        self._values.add(value)

    def pop(self) -> int:
        """Remove and return the top value."""
        value = self._stack.pop()
        self._values.remove(value)
        return value

    def popMax(self) -> int:
        """Remove and return the largest value."""
        value = self._stack.popMax()
        self._values.remove(value)
        return value

    def top(self) -> int:
        """Return the top value."""
        return self._stack.top()

    def getMax(self) -> int:
        """Return the largest value in the stack."""
        return self._stack.getMax()

    def findMedian(self) -> float:
        """Return the median of the values in the stack."""
        return self._values.findMedian()


class BoundedMedian:
    """Median of ints in the closed range [low, high], kept as one counter per value."""

    def __init__(self, low: int = 0, high: int = 100) -> None:
        _require_int(low)
        _require_int(high)
        if low > high:
            raise ValueError("low must not exceed high")
        self._low = low
        self._high = high
        self._counts = [0] * (high - low + 1)
        self._total = 0

    def add(self, value: int) -> None:
        """Store one copy of value."""
        self._counts[self._slot(value)] += 1
        self._total += 1

    def remove(self, value: int) -> None:
        """Remove one copy of value, or raise ValueError when none is stored."""
        slot = self._slot(value)
        if self._counts[slot] == 0:
            raise ValueError(f"{value} is not stored")
        self._counts[slot] -= 1
        self._total -= 1

    def findMedian(self) -> float:
        """Return the median of the stored values."""
        if self._total == 0:
            raise ValueError("no values stored")
        lower = self._at((self._total - 1) // 2)
        upper = self._at(self._total // 2)
        return (lower + upper) / 2

    def _slot(self, value: int) -> int:
        _require_int(value)
        if not self._low <= value <= self._high:
            raise ValueError(f"{value} is outside [{self._low}, {self._high}]")
        return value - self._low

    def _at(self, position: int) -> int:
        """Return the value at a 0-based position in sorted order."""
        seen = 0
        for slot, count in enumerate(self._counts):
            seen += count
            if position < seen:
                return self._low + slot
        raise IndexError("position is out of range")


class ReservoirQuantile:
    """Approximate quantiles from a uniform reservoir sample of the stream."""

    def __init__(self, capacity: int, seed: Optional[int] = None) -> None:
        _require_int(capacity)
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self._capacity = capacity
        self._sample: list[int] = []
        self._seen = 0
        self._rng = random.Random(seed)

    def add(self, value: int) -> None:
        """Offer one stream value to the reservoir in O(1)."""
        _require_int(value)
        self._seen += 1
        if len(self._sample) < self._capacity:
            self._sample.append(value)
            return
        slot = self._rng.randint(0, self._seen)
        if slot < self._capacity:
            self._sample[slot] = value

    def quantile(self, fraction: float) -> int:
        """Return the sample value at rank max(1, ceil(fraction * size))."""
        if not 0 <= fraction <= 1:
            raise ValueError("fraction must be between 0 and 1")
        if not self._sample:
            raise ValueError("no values sampled")
        rank = max(1, math.ceil(round(fraction * len(self._sample), 9)))
        return sorted(self._sample)[rank - 1]


class PublishedMedian:
    """Thread-safe running median. Writers share a lock, and readers never block."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._finder = MedianFinder()
        self._published: tuple[int, Optional[float]] = (0, None)

    def addNum(self, num: int) -> None:
        """Record one value and publish the new (count, median) pair."""
        with self._lock:
            self._finder.addNum(num)
            count = self._published[0] + 1
            self._published = (count, self._finder.findMedian())

    def snapshot(self) -> tuple[int, Optional[float]]:
        """Return the latest (count, median) pair."""
        return self._published

    def findMedian(self) -> float:
        """Return the latest published median."""
        median = self._published[1]
        if median is None:
            raise ValueError("no values recorded")
        return median
