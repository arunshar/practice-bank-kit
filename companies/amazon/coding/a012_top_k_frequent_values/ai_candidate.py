"""Top K frequent values: batch solvers, a hand-written priority queue, and streaming trackers.

Batch solvers count with a hash map and then select the winners with buckets, a full sort
or a heap of size k. The streaming classes keep their counts up to date on every add, so a
query never has to look at the whole history.
"""
from __future__ import annotations

from collections import Counter, deque
from hashlib import blake2b
from heapq import nlargest
from typing import Any, Hashable, Iterable, Sequence


def _require_positive_int(name: str, number: int) -> None:
    """Raise ValueError unless number is an int (not a bool) of at least 1."""
    if isinstance(number, bool) or not isinstance(number, int) or number < 1:
        raise ValueError(f"{name} must be a positive integer, got {number!r}")


def _checked_counts(values: Iterable[Hashable], k: int) -> Counter:
    """Count the values and make sure that k of them can be returned."""
    _require_positive_int("k", k)
    counts = Counter(values)
    if k > len(counts):
        raise ValueError(f"k={k} is larger than the {len(counts)} distinct values")
    return counts


# --------------------------------------------------------------------------- batch

def top_k_frequent(values: Sequence[Hashable], k: int) -> list[Any]:
    """Return the k most frequent values with a bucket per count, in O(n) expected time."""
    counts = _checked_counts(values, k)
    highest = max(counts.values())
    buckets: list[list[Any]] = [[] for _ in range(highest + 1)]
    for value, count in counts.items():
        buckets[count].append(value)

    result: list[Any] = []
    for bucket in reversed(buckets):
        result.extend(bucket[:k - len(result)])
        if len(result) == k:
            break
    return result


def top_k_frequent_baseline(values: Sequence[Hashable], k: int) -> list[Any]:
    """Return the k most frequent values by sorting all m distinct values, in O(n + m log m)."""
    counts = _checked_counts(values, k)
    return sorted(counts, key=counts.__getitem__, reverse=True)[:k]


def top_k_frequent_small_k(values: Sequence[Hashable], k: int) -> list[Any]:
    """Return the k most frequent values with a min-heap of size k, in O(n + m log k)."""
    counts = _checked_counts(values, k)
    heap = SmallestFirst()
    for serial, (value, count) in enumerate(counts.items()):
        if len(heap) < k:
            heap.push((count, serial, value))
        elif count > heap.peek()[0]:
            heap.pop()
            heap.push((count, serial, value))
    return [heap.pop()[2] for _ in range(k)]


def top_k_frequent_ranked(values: Sequence[Any], k: int) -> list[Any]:
    """Return the k most frequent values in ranked order, in O(n + m log k)."""
    counts = _checked_counts(values, k)
    ranked = nlargest(k, counts.items(), key=lambda item: (item[1], item[0]))
    return [value for value, _ in ranked]


def _parse_positive(token: str) -> int:
    """Parse a positive integer written with ASCII digits only."""
    if not (token.isascii() and token.isdigit()) or int(token) < 1:
        raise ValueError(f"expected a positive integer, got {token!r}")
    return int(token)


def top_k_request_ids(text: str) -> str:
    """Read "n k" followed by n request IDs, and return the top k IDs separated by spaces."""
    tokens = text.split()
    if len(tokens) < 2:
        raise ValueError("the input must start with n and k")
    n, k = _parse_positive(tokens[0]), _parse_positive(tokens[1])
    request_ids = tokens[2:]
    if len(request_ids) != n:
        raise ValueError(f"expected {n} request IDs, got {len(request_ids)}")
    return " ".join(top_k_frequent_small_k(request_ids, k))


class SmallestFirst:
    """A binary min-heap stored in one list. Push and pop are O(log s) for s items."""

    def __init__(self) -> None:
        self._heap: list[Any] = []

    def __len__(self) -> int:
        """Return the number of items held."""
        return len(self._heap)

    def peek(self) -> Any:
        """Return the smallest item without removing it."""
        if not self._heap:
            raise IndexError("peek from an empty priority queue")
        return self._heap[0]

    def push(self, item: Any) -> None:
        """Add an item."""
        heap = self._heap
        heap.append(item)
        i = len(heap) - 1
        while i > 0:
            parent = (i - 1) // 2
            if not item < heap[parent]:
                break
            heap[i] = heap[parent]
            i = parent
        heap[i] = item

    def pop(self) -> Any:
        """Remove and return the smallest item."""
        heap = self._heap
        if not heap:
            raise IndexError("pop from an empty priority queue")
        smallest, last = heap[0], heap.pop()
        if not heap:
            return smallest
        size, i = len(heap), 0
        while 2 * i + 1 < size:
            child = 2 * i + 1
            if child + 1 < size and heap[child + 1] < heap[child]:
                child += 1
            if not heap[child] < last:
                break
            heap[i] = heap[child]
            i = child
        heap[i] = last
        return smallest


# ----------------------------------------------------------------------- streaming

class _CountOrder:
    """All values in one list by falling count, with O(1) updates.

    Values with the same count form one block, stored as [start, end) positions. Changing a
    count by one swaps the value to the edge of its block and moves that edge.
    """

    def __init__(self) -> None:
        self._order: list[Any] = []
        self._position: dict[Any, int] = {}
        self._count: dict[Any, int] = {}
        self._blocks: dict[int, list[int]] = {}

    def head(self, k: int) -> list[Any]:
        """Return the first k values, or all of them if there are fewer."""
        return self._order[:k]

    def _move(self, value: Any, target: int) -> None:
        source, other = self._position[value], self._order[target]
        self._order[source], self._order[target] = other, value
        self._position[other] = source
        self._position[value] = target

    def _drop_if_empty(self, count: int) -> None:
        start, end = self._blocks[count]
        if start == end:
            del self._blocks[count]

    def increment(self, value: Any) -> None:
        """Raise the count of value by one, starting from zero for a new value."""
        count = self._count.get(value, 0)
        if count == 0:
            spot = len(self._order)
            self._order.append(value)
            self._position[value] = spot
        else:
            spot = self._blocks[count][0]
            self._move(value, spot)
            self._blocks[count][0] += 1
            self._drop_if_empty(count)
        self._count[value] = count + 1
        self._blocks.setdefault(count + 1, [spot, spot])[1] = spot + 1

    def decrement(self, value: Any) -> None:
        """Lower the count of value by one, and forget the value when it reaches zero."""
        count = self._count[value]
        spot = self._blocks[count][1] - 1
        self._move(value, spot)
        self._blocks[count][1] -= 1
        self._drop_if_empty(count)
        if count == 1:
            self._order.pop()
            del self._position[value], self._count[value]
        else:
            self._count[value] = count - 1
            self._blocks.setdefault(count - 1, [spot, spot + 1])[0] = spot


class LiveTopK:
    """Exact top k over an endless stream. An add is O(1) and a query is O(k)."""

    def __init__(self, k: int) -> None:
        _require_positive_int("k", k)
        self._k = k
        self._ranking = _CountOrder()

    def add(self, value: Hashable) -> None:
        """Record one occurrence of value."""
        self._ranking.increment(value)

    def top_k(self) -> list[Any]:
        """Return up to k values, highest count first."""
        return self._ranking.head(self._k)


class RecentTopK:
    """Exact top k over a sliding window of the latest `size` values."""

    def __init__(self, k: int, size: int) -> None:
        _require_positive_int("k", k)
        _require_positive_int("size", size)
        self._k = k
        self._size = size
        self._window: deque[Any] = deque()
        self._ranking = _CountOrder()

    def add(self, value: Hashable) -> None:
        """Slide the window forward by one value in O(1)."""
        if len(self._window) > self._size:
            self._ranking.decrement(self._window.popleft())
        self._window.append(value)
        self._ranking.increment(value)

    def top_k(self) -> list[Any]:
        """Return up to k values from the window, highest count first."""
        return self._ranking.head(self._k)


class BoundedTopK:
    """Approximate top k in fixed memory with the Space-Saving algorithm.

    At most `capacity` values are tracked. A new value that finds the table full replaces the
    value with the smallest counter and inherits that counter as its possible overcount. The
    heap holds one entry per tracked value. An entry may lag behind its counter and is
    refreshed when it reaches the root, so an add is O(log capacity) amortized.
    """

    def __init__(self, k: int, capacity: int) -> None:
        _require_positive_int("k", k)
        _require_positive_int("capacity", capacity)
        if capacity < k:
            raise ValueError("capacity must be at least k")
        self._k = k
        self._capacity = capacity
        self._high: dict[Any, int] = {}
        self._overcount: dict[Any, int] = {}
        self._heap = SmallestFirst()

    def add(self, value: Hashable) -> None:
        """Record one occurrence of value."""
        if value in self._high:
            self._high[value] += 1
            return
        inherited = self._evict_smallest() if len(self._high) == self._capacity else 0
        self._high[value] = inherited + 1
        self._overcount[value] = inherited
        self._heap.push((inherited + 1, value))

    def _evict_smallest(self) -> int:
        """Stop tracking a value with the smallest counter and return that counter."""
        while True:
            count, value = self._heap.pop()
            current = self._high[value]
            if count == current:
                del self._high[value], self._overcount[value]
                return count
            self._heap.push((current, value))

    def top_k(self) -> list[tuple[Any, int, int]]:
        """Return up to k tuples (value, low, high), largest high first."""
        best = nlargest(self._k, self._high, key=self._high.__getitem__)
        return [(value, self._high[value] - self._overcount[value], self._high[value])
                for value in best]


class CountEstimator:
    """Count-Min Sketch for strings: fixed memory, and estimates are never too low."""

    def __init__(self, width: int, depth: int) -> None:
        _require_positive_int("width", width)
        _require_positive_int("depth", depth)
        self._width = width
        self._table = [[0] * width for _ in range(depth)]

    def _cells(self, value: str) -> list[tuple[list[int], int]]:
        """Return the (row, column) pair of value in every row, with one salted hash per row."""
        data = value.encode("utf-8", "surrogatepass")
        cells = []
        for number, row in enumerate(self._table):
            digest = blake2b(data, digest_size=8, salt=number.to_bytes(8, "big")).digest()
            cells.append((row, int.from_bytes(digest, "big") % self._width))
        return cells

    def add(self, value: str) -> None:
        """Record one occurrence of value."""
        for row, column in self._cells(value):
            row[column] += 1

    def estimate(self, value: str) -> int:
        """Return an upper estimate of how often value occurred."""
        return min(row[column] for row, column in self._cells(value))
