"""s012: the most frequent values of a list, a stream or several servers.

Ranking rule everywhere: higher count first, then smaller value first.
"""

from __future__ import annotations

import heapq
import json
from collections import Counter, deque
from typing import Iterable, Sequence, TypeVar

T = TypeVar("T", int, str)

MIN_VALUE = -10_000  # smallest value allowed in the base problem
MAX_VALUE = 10_000  # largest value allowed in the base problem


# --------------------------------------------------------------------------
# Shared private helpers
# --------------------------------------------------------------------------

def _is_int(value: object) -> bool:
    # True and False are integers in Python, but they are not valid numbers here.
    return isinstance(value, int) and not isinstance(value, bool)


def _require_positive_int(value: int, name: str) -> None:
    if not _is_int(value) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1")


def _best_first(counts: Iterable[tuple[T, int]], k: int) -> list[tuple[T, int]]:
    """The k best (value, count) pairs in ranking order, with a heap of size k."""
    return heapq.nsmallest(k, counts, key=lambda item: (-item[1], item[0]))


def _count_and_check(nums: Sequence[int], k: int) -> dict[int, int]:
    _require_positive_int(k, "k")
    counts: dict[int, int] = {}
    for value in nums:
        # Check before counting, because True and 1 are the same dictionary key.
        if not _is_int(value) or not MIN_VALUE <= value <= MAX_VALUE:
            raise ValueError(f"not an integer in the allowed range: {value!r}")
        counts[value] = counts.get(value, 0) + 1
    if k > len(counts):
        raise ValueError("k is larger than the number of distinct values")
    return counts


# --------------------------------------------------------------------------
# Base problem
# --------------------------------------------------------------------------

def top_k_frequent(nums: Sequence[int], k: int) -> list[int]:
    """Return the k values that appear most often in nums, in ascending order.

    If values tie for the last place, the smaller value is chosen.
    Raise ValueError unless 1 <= k <= number of distinct values, and unless
    every value is an integer from MIN_VALUE to MAX_VALUE.
    """
    counts = _count_and_check(nums, k)

    # buckets[c] holds every value that appears exactly c times. No count can
    # exceed len(nums), so len(nums) + 1 buckets are enough.
    buckets: list[list[int]] = [[] for _ in range(len(nums) + 1)]
    for value, count in counts.items():
        buckets[count].append(value)

    chosen: set[int] = set()
    for bucket in reversed(buckets):
        missing = k - len(chosen)
        if len(bucket) > missing:
            # This only happens when the uniqueness promise is broken.
            bucket = heapq.nsmallest(missing, bucket)
        chosen.update(bucket)
        if len(chosen) == k:
            break

    # Walk the small value range, so ascending order needs no comparison sort.
    return [v for v in range(min(chosen), max(chosen) + 1) if v in chosen]


# --------------------------------------------------------------------------
# Variant 1: a second build
# --------------------------------------------------------------------------

def top_k_frequent_alternative(nums: Sequence[int], k: int) -> list[int]:
    """Return exactly what top_k_frequent returns, for the same inputs.

    Raise ValueError in the same cases as top_k_frequent.
    """
    counts = _count_and_check(nums, k)

    # Min-heap of the k best values so far, with the weakest one on top.
    # Negating the value makes the larger value the weaker one in a tie.
    heap: list[tuple[int, int]] = []
    for value, count in counts.items():
        entry = (count, -value)
        if len(heap) < k:
            heapq.heappush(heap, entry)
        elif entry > heap[0]:
            heapq.heapreplace(heap, entry)
    return sorted(-negated for _, negated in heap)


# --------------------------------------------------------------------------
# Variant 2: JSON in, JSON out
# --------------------------------------------------------------------------

def answer_json(text: str) -> str:
    """Return the answer as JSON text for one JSON object with nums and k.

    The result is a JSON array in ascending order, such as "[1, 2]".
    Raise ValueError if text is not valid JSON, if it is not an object with a
    list nums and a value k, or if top_k_frequent rejects the values.
    """
    try:
        data = json.loads(text)  # JSONDecodeError is a ValueError
    except RecursionError:
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(data, dict) or "nums" not in data or "k" not in data:
        raise ValueError("expected one object with nums and k")
    if not isinstance(data["nums"], list):
        raise ValueError("nums must be a list")
    return json.dumps(top_k_frequent(data["nums"], data["k"]))


# --------------------------------------------------------------------------
# Variant 3: words
# --------------------------------------------------------------------------

def top_k_words(words: Iterable[str], k: int) -> list[str]:
    """Return the k most frequent words, highest count first.

    Equal counts are ordered by the text of the word, compared by code point.
    Return all distinct words if there are fewer than k.
    Raise ValueError if k is not an integer of at least 1.
    """
    _require_positive_int(k, "k")
    return [word for word, _ in _best_first(Counter(words).items(), k)]


# --------------------------------------------------------------------------
# Variant 4: a stream that only grows
# --------------------------------------------------------------------------

class TopKStream:
    """Report the k most frequent values of everything added so far.

    Raise ValueError if k is not an integer of at least 1.
    """

    def __init__(self, k: int) -> None:
        _require_positive_int(k, "k")
        self._k = k
        self._counts: dict[int, int] = {}
        self._members: set[int] = set()  # the k best values right now
        self._heap: list[tuple[int, int]] = []  # (count, -value), some outdated

    def add(self, num: int) -> None:
        """Take in the next number of the stream."""
        count = self._counts.get(num, 0) + 1
        self._counts[num] = count
        entry = (count, -num)
        if num not in self._members and len(self._members) == self._k:
            self._drop_outdated_top()
            if entry < self._heap[0]:
                return
            _, negated = heapq.heappop(self._heap)
            self._members.remove(-negated)
        self._members.add(num)
        heapq.heappush(self._heap, entry)
        if len(self._heap) > 2 * self._k:
            # Rebuild from the members, so the heap keeps at most 2k entries.
            self._heap = [(self._counts[v], -v) for v in self._members]
            heapq.heapify(self._heap)

    def _drop_outdated_top(self) -> None:
        # Every entry belongs to a member. When a value is evicted, its older
        # entries have lower counts, so they were already popped before it.
        while self._counts[-self._heap[0][1]] != self._heap[0][0]:
            heapq.heappop(self._heap)

    def top_k(self) -> list[int]:
        """Return the k most frequent values, best first, or all if fewer."""
        return sorted(self._members, key=lambda v: (-self._counts[v], v))


# --------------------------------------------------------------------------
# Variant 5: sliding window
# --------------------------------------------------------------------------

class SlidingTopK:
    """Report the k most frequent values among the last window numbers.

    Raise ValueError if k or window is not an integer of at least 1.
    """

    def __init__(self, k: int, window: int) -> None:
        _require_positive_int(k, "k")
        _require_positive_int(window, "window")
        self._k = k
        self._window = window
        self._recent: deque[int] = deque()
        self._counts: dict[int, int] = {}

    def add(self, num: int) -> None:
        """Take in the next number of the stream."""
        self._recent.append(num)
        self._counts[num] = self._counts.get(num, 0) + 1
        if len(self._recent) > self._window:
            old = self._recent.popleft()
            self._counts[old] -= 1
            if self._counts[old] == 0:
                del self._counts[old]  # memory stays bounded by the window

    def top_k(self) -> list[int]:
        """Return the k most frequent values, best first, or all if fewer."""
        return [value for value, _ in _best_first(self._counts.items(), self._k)]


# --------------------------------------------------------------------------
# Variant 6: several servers
# --------------------------------------------------------------------------

def top_k_from_servers(server_values: Sequence[Sequence[int]], k: int) -> list[int]:
    """Return the k most frequent values over all servers, best first.

    server_values holds one sequence of integers per server. Return all
    distinct values if there are fewer than k.
    Raise ValueError if k is not an integer of at least 1.
    """
    _require_positive_int(k, "k")
    if not server_values:
        return []
    owners: list[Counter[int]] = [Counter() for _ in server_values]
    for values in server_values:
        for value, count in Counter(values).items():  # each server counts locally
            # One owner per value receives all partial counts of that value.
            owners[hash(value) % len(owners)][value] += count
    finalists = [pair for owner in owners for pair in _best_first(owner.items(), k)]
    return [value for value, _ in _best_first(finalists, k)]
