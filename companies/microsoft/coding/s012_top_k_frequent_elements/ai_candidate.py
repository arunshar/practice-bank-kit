"""Top K frequent elements: batch, JSON, words, stream, window and servers.

Every function ranks by count, highest first, and then by value, smallest first.
The two batch builds return the chosen values in ascending order.
"""

from __future__ import annotations

import heapq
import json
from collections import Counter, deque
from typing import Iterable, Sequence, TypeVar

T = TypeVar("T", int, str)

MIN_VALUE = -10_000
MAX_VALUE = 10_000


def _check_size(size: int, name: str) -> None:
    """Raise ValueError unless size is an integer of at least 1."""
    if isinstance(size, bool) or not isinstance(size, int) or size < 1:
        raise ValueError(f"{name} must be a positive integer, got {size!r}")


def _check_value(value: int) -> None:
    """Raise ValueError unless value is an integer in the allowed range."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"expected an integer, got {value!r}")
    if not MIN_VALUE <= value <= MAX_VALUE:
        raise ValueError(f"value out of range: {value}")


def _count_values(nums: Sequence[int], k: int) -> dict[int, int]:
    """Validate the input and return the count of every distinct value."""
    _check_size(k, "k")
    counts: dict[int, int] = {}
    for value in nums:
        _check_value(value)
        counts[value] = counts.get(value, 0) + 1
    if k > len(counts):
        raise ValueError("k exceeds the number of distinct values")
    return counts


def _rank(counts: Iterable[tuple[T, int]], k: int) -> list[tuple[T, int]]:
    """Return the k best (value, count) pairs, best first."""
    return heapq.nsmallest(k, counts, key=lambda pair: (-pair[1], pair[0]))


def top_k_frequent(nums: Sequence[int], k: int) -> list[int]:
    """Return the k most frequent values in ascending order, using buckets."""
    counts = _count_values(nums, k)

    # buckets[c] holds the values that occur exactly c times.
    buckets: list[list[int]] = [[] for _ in range(len(nums) + 1)]
    for value, count in counts.items():
        buckets[count].append(value)

    chosen: set[int] = set()
    for count in range(len(nums), 0, -1):
        free = k - len(chosen)
        if free == 0:
            break
        bucket = buckets[count]
        chosen.update(bucket if len(bucket) <= free else heapq.nsmallest(free, bucket))

    # The value range is small, so a scan replaces the final sort.
    return [v for v in range(min(chosen), max(chosen) + 1) if v in chosen]


def top_k_frequent_alternative(nums: Sequence[int], k: int) -> list[int]:
    """Return the same result as top_k_frequent, using a min-heap of size k."""
    counts = _count_values(nums, k)

    # The weakest of the current k candidates sits at the top of the heap.
    heap: list[tuple[int, int]] = []
    for value, count in counts.items():
        if len(heap) < k:
            heapq.heappush(heap, (count, value))
        else:
            heapq.heappushpop(heap, (count, value))
    return sorted(value for _, value in heap)


def answer_json(text: str) -> str:
    """Read a JSON object with nums and k, and return the answer as JSON text."""
    try:
        data = json.loads(text)
    except RecursionError:
        raise ValueError("JSON is nested too deeply") from None
    if not isinstance(data, dict) or "nums" not in data or "k" not in data:
        raise ValueError("expected a JSON object with the keys nums and k")
    if not isinstance(data["nums"], list):
        raise ValueError("nums must be a JSON array")
    return json.dumps(top_k_frequent(data["nums"], data["k"]))


def top_k_words(words: Iterable[str], k: int) -> list[str]:
    """Return up to k words, highest count first, ties in code point order."""
    _check_size(k, "k")
    return [word for word, _ in _rank(Counter(words).items(), k)]


class TopKStream:
    """Track the k most frequent values of a growing stream."""

    def __init__(self, k: int) -> None:
        _check_size(k, "k")
        self._k = k
        self._counts: dict[int, int] = {}
        self._best: set[int] = set()
        self._heap: list[tuple[int, int]] = []  # (count, -value), may hold stale entries

    def add(self, num: int) -> None:
        """Add one number in amortized O(log k) time."""
        _check_value(num)
        self._counts[num] = self._counts.get(num, 0) + 1
        entry = (self._counts[num], -num)

        if num not in self._best and len(self._best) == self._k:
            # Discard stale entries until the true weakest member is on top.
            while self._counts[-self._heap[0][1]] != self._heap[0][0]:
                heapq.heappop(self._heap)
            if entry < self._heap[0]:
                return
            _, negated = heapq.heappop(self._heap)
            self._best.remove(-negated)

        self._best.add(num)
        heapq.heappush(self._heap, entry)
        if len(self._heap) > 2 * self._k:
            # Compact the heap so that its size stays proportional to k.
            self._heap = [(self._counts[value], -value) for value in self._best]
            heapq.heapify(self._heap)

    def top_k(self) -> list[int]:
        """Return up to k values, best first."""
        return sorted(self._best, key=lambda value: (-self._counts[value], value))


class SlidingTopK:
    """Track the k most frequent values among the last window numbers."""

    def __init__(self, k: int, window: int) -> None:
        _check_size(k, "k")
        _check_size(window, "window")
        self._k = k
        self._window = window
        self._recent: deque[int] = deque()
        self._counts: dict[int, int] = {}

    def add(self, num: int) -> None:
        """Add one number and expire the one that leaves the window."""
        self._recent.append(num)
        self._counts[num] = self._counts.get(num, 0) + 1
        if len(self._recent) > self._window:
            expired = self._recent.popleft()
            self._counts[expired] -= 1
            if self._counts[expired] == 0:
                del self._counts[expired]

    def top_k(self) -> list[int]:
        """Return up to k values, best first."""
        return [value for value, _ in _rank(self._counts.items(), self._k)]


def top_k_from_servers(server_values: Sequence[Sequence[int]], k: int) -> list[int]:
    """Return the k most frequent values over all servers, best first.

    Each server sends only its k best (value, count) pairs, so the
    coordinator receives at most k pairs per server.
    """
    _check_size(k, "k")
    totals: Counter[int] = Counter()
    for values in server_values:
        for value, count in _rank(Counter(values).items(), k):
            totals[value] += count
    return [value for value, _ in _rank(totals.items(), k)]
