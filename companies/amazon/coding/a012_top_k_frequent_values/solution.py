"""Reference solution for a012: Top K frequent values with a streaming follow-up."""
from __future__ import annotations

from collections import Counter, deque
from hashlib import blake2b
from heapq import nsmallest
from typing import Any, Hashable, Iterable, Sequence


def _check_positive(name: str, number: int) -> None:
    """Reject anything that is not a positive int. A bool is rejected too."""
    if isinstance(number, bool) or not isinstance(number, int) or number < 1:
        raise ValueError(f"{name} must be a positive integer, got {number!r}")


def _count_and_check(values: Iterable[Hashable], k: int) -> Counter:
    """Count every value and check that 1 <= k <= number of distinct values."""
    _check_positive("k", k)
    counts = Counter(values)
    if k > len(counts):
        raise ValueError(f"k is {k}, but there are only {len(counts)} distinct values")
    return counts


def _group_by_count(counts: Counter, n: int) -> list[list[Any]]:
    """Slot c holds the values that occur exactly c times. Slot 0 stays empty."""
    buckets: list[list[Any]] = [[] for _ in range(n + 1)]  # a count is at most n
    for value, count in counts.items():
        buckets[count].append(value)
    return buckets


# ---------------------------------------------------------------- batch versions

def top_k_frequent(values: Sequence[Hashable], k: int) -> list[Any]:
    """Return k distinct values such that no value left out occurs more often than a returned one."""
    counts = _count_and_check(values, k)
    buckets = _group_by_count(counts, len(values))
    result: list[Any] = []
    for count in range(len(values), 0, -1):
        for value in buckets[count]:
            result.append(value)
            if len(result) == k:
                return result
    raise AssertionError("not reached, because k <= number of distinct values")


def top_k_frequent_baseline(values: Sequence[Hashable], k: int) -> list[Any]:
    """Return the same kind of answer as top_k_frequent, by the simplest correct method."""
    counts = _count_and_check(values, k)
    return sorted(counts, key=counts.__getitem__, reverse=True)[:k]


def top_k_frequent_small_k(values: Sequence[Hashable], k: int) -> list[Any]:
    """Return the same kind of answer as top_k_frequent, for k far below the number of distinct values."""
    counts = _count_and_check(values, k)
    kept = SmallestFirst()  # the k best values so far, weakest on top
    # The serial number is unique, so two entries never compare their values.
    for serial, (value, count) in enumerate(counts.items()):
        if len(kept) < k:
            kept.push((count, serial, value))
        elif count > kept.peek()[0]:
            kept.pop()
            kept.push((count, serial, value))
    return [kept.pop()[2] for _ in range(k)][::-1]


def top_k_frequent_ranked(values: Sequence[Any], k: int) -> list[Any]:
    """Return the k values by falling count, with the smaller value first when counts tie."""
    counts = _count_and_check(values, k)
    buckets = _group_by_count(counts, len(values))
    result: list[Any] = []
    for count in range(len(values), 0, -1):
        if buckets[count]:
            result.extend(nsmallest(k - len(result), buckets[count]))
            if len(result) == k:
                break
    return result


def _parse_positive(token: str) -> int:
    if not all(ch in "0123456789" for ch in token) or int(token) < 1:
        raise ValueError(f"expected a positive decimal integer, got {token!r}")
    return int(token)


def top_k_request_ids(text: str) -> str:
    """Return k most frequent request IDs joined by single spaces, for input "n k" and then n IDs."""
    tokens = text.split()
    if len(tokens) < 2:
        raise ValueError("the input must start with n and k")
    n, k = _parse_positive(tokens[0]), _parse_positive(tokens[1])
    request_ids = tokens[2:]
    if len(request_ids) != n:
        raise ValueError(f"expected {n} request IDs, got {len(request_ids)}")
    return " ".join(top_k_frequent_small_k(request_ids, k))


class SmallestFirst:
    """Hold comparable items and give back the smallest one first."""

    def __init__(self) -> None:
        self._items: list[Any] = []

    def __len__(self) -> int:
        """Return how many items are held."""
        return len(self._items)

    def peek(self) -> Any:
        """Return the smallest item without removing it, or raise IndexError when empty."""
        if not self._items:
            raise IndexError("peek on an empty container")
        return self._items[0]

    def push(self, item: Any) -> None:
        """Add one item. Equal items are all kept."""
        items = self._items
        items.append(item)
        child = len(items) - 1
        while child > 0:  # move the new item up while it is smaller than its parent
            parent = (child - 1) // 2
            if not items[child] < items[parent]:
                break
            items[child], items[parent] = items[parent], items[child]
            child = parent

    def pop(self) -> Any:
        """Return the smallest item and remove it, or raise IndexError when empty."""
        if not self._items:
            raise IndexError("pop on an empty container")
        items = self._items
        items[0], items[-1] = items[-1], items[0]
        smallest = items.pop()
        parent = 0
        while True:  # move the new root down while a child is smaller
            best = parent
            for child in (2 * parent + 1, 2 * parent + 2):
                if child < len(items) and items[child] < items[best]:
                    best = child
            if best == parent:
                return smallest
            items[parent], items[best] = items[best], items[parent]
            parent = best


# ------------------------------------------------------------- streaming versions

class _RankedCounts:
    """Every value in one list, sorted by falling count, repaired in O(1) per change.

    Values with equal counts form one contiguous group. For each count we keep the
    index of the group's first member and the group's size. A count changes by one, so
    the value only has to swap with the edge of its group and then join the next group.
    """

    def __init__(self) -> None:
        self.order: list[Any] = []
        self.index: dict[Any, int] = {}
        self.count: dict[Any, int] = {}
        self.first: dict[int, int] = {}  # count -> index of the first group member
        self.size: dict[int, int] = {}   # count -> number of group members

    def _swap(self, i: int, j: int) -> None:
        order = self.order
        order[i], order[j] = order[j], order[i]
        self.index[order[i]] = i
        self.index[order[j]] = j

    def _shrink(self, count: int) -> None:
        self.size[count] -= 1
        if self.size[count] == 0:
            del self.size[count], self.first[count]

    def increment(self, value: Any) -> None:
        old = self.count.get(value, 0)
        if old == 0:
            spot = len(self.order)  # a new value starts at the end
            self.order.append(value)
            self.index[value] = spot
        else:
            spot = self.first[old]  # the front edge touches the group above
            self._swap(self.index[value], spot)
            self.first[old] = spot + 1
            self._shrink(old)
        self.count[value] = old + 1
        self.first.setdefault(old + 1, spot)
        self.size[old + 1] = self.size.get(old + 1, 0) + 1

    def decrement(self, value: Any) -> None:
        old = self.count[value]
        spot = self.first[old] + self.size[old] - 1  # the back edge touches the group below
        self._swap(self.index[value], spot)
        self._shrink(old)
        if old == 1:  # count 1 is the lowest group, so the spot is the end of the list
            self.order.pop()
            del self.index[value], self.count[value]
            return
        self.count[value] = old - 1
        self.first[old - 1] = spot
        self.size[old - 1] = self.size.get(old - 1, 0) + 1

    def replace_last(self, value: Any) -> tuple[Any, int]:
        """Hand the slot and count of the last value to a new value. Return the old pair."""
        spot = len(self.order) - 1
        old_value = self.order[spot]
        count = self.count.pop(old_value)
        del self.index[old_value]
        self.order[spot] = value
        self.index[value] = spot
        self.count[value] = count
        return old_value, count


class LiveTopK:
    """Take values one at a time and report the current k most frequent ones on demand."""

    def __init__(self, k: int) -> None:
        _check_positive("k", k)
        self._k = k
        self._ranked = _RankedCounts()

    def add(self, value: Hashable) -> None:
        """Record one more occurrence of value."""
        self._ranked.increment(value)

    def top_k(self) -> list[Any]:
        """Return the k most frequent values so far, highest count first, or all of them if fewer exist."""
        return self._ranked.order[:self._k]


class RecentTopK:
    """Like LiveTopK, but only the latest `size` values count."""

    def __init__(self, k: int, size: int) -> None:
        _check_positive("k", k)
        _check_positive("size", size)
        self._k = k
        self._size = size
        self._recent: deque[Any] = deque()
        self._ranked = _RankedCounts()

    def add(self, value: Hashable) -> None:
        """Record value, and forget the oldest one when more than `size` are held."""
        self._ranked.increment(value)
        self._recent.append(value)
        if len(self._recent) > self._size:
            self._ranked.decrement(self._recent.popleft())

    def top_k(self) -> list[Any]:
        """Return the k most frequent of the latest `size` values, highest count first, or all if fewer."""
        return self._ranked.order[:self._k]


class BoundedTopK:
    """Report likely top values of a stream while never tracking more than `capacity` of them."""

    def __init__(self, k: int, capacity: int) -> None:
        _check_positive("k", k)
        _check_positive("capacity", capacity)
        if capacity < k:
            raise ValueError("capacity must be at least k")
        self._k = k
        self._capacity = capacity
        self._ranked = _RankedCounts()
        self._excess: dict[Any, int] = {}  # value -> largest possible overcount

    def add(self, value: Hashable) -> None:
        """Record one more occurrence of value."""
        ranked = self._ranked
        if value not in ranked.count:
            if len(ranked.order) < self._capacity:
                self._excess[value] = 0
            else:  # the newcomer inherits the smallest counter
                evicted, inherited = ranked.replace_last(value)
                del self._excess[evicted]
                self._excess[value] = inherited
        ranked.increment(value)

    def top_k(self) -> list[tuple[Any, int, int]]:
        """Return up to k tuples (value, low, high) with low <= true count <= high, largest high first."""
        ranked = self._ranked
        return [(value, ranked.count[value] - self._excess[value], ranked.count[value])
                for value in ranked.order[:self._k]]


class CountEstimator:
    """Estimate how often a string occurred, in a table of fixed size."""

    def __init__(self, width: int, depth: int) -> None:
        _check_positive("width", width)
        _check_positive("depth", depth)
        self._width = width
        self._rows = [[0] * width for _ in range(depth)]

    def _columns(self, value: str) -> list[int]:
        # One differently salted hash per row. blake2b gives the same result in every run,
        # while the built-in hash of a string changes between Python processes.
        data = value.encode("utf-8", "surrogatepass")
        return [int.from_bytes(blake2b(data, digest_size=8, salt=row.to_bytes(8, "big")).digest(), "big")
                % self._width for row in range(len(self._rows))]

    def add(self, value: str) -> None:
        """Record one more occurrence of value."""
        for row, column in zip(self._rows, self._columns(value)):
            row[column] += 1

    def estimate(self, value: str) -> int:
        """Return a number that is never below the true count of value."""
        return min(row[column] for row, column in zip(self._rows, self._columns(value)))
