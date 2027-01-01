"""g126: running median of a stream, and the k-th smallest value of a stream."""

from __future__ import annotations

import heapq
import math
import random
from bisect import bisect_left
from collections.abc import Iterable
from typing import Union

Number = Union[int, float]


def _require_number(value: object) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"value must be an int or a float, got {value!r}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"value must be finite, got {value!r}")


def _require_int(name: str, value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int, got {value!r}")


def _require_range(low: object, high: object) -> None:
    _require_int("low", low)
    _require_int("high", high)
    if low > high:
        raise ValueError(f"low {low} is above high {high}")


def _require_k(k: object, count: int) -> None:
    _require_int("k", k)
    if not 1 <= k <= count:
        raise ValueError(f"k must be from 1 to {count}, got {k}")


# ---------------------------------------------------------------- base problem

class MedianStream:
    """Base problem. Any numbers may arrive."""

    # Two heaps. Two facts hold after every add:
    #   order: every value in the lower half <= every value in the upper half
    #   size:  the lower half has as many values as the upper half, or one more

    def __init__(self) -> None:
        self._lower: list[Number] = []  # max-heap, stored as negated values
        self._upper: list[Number] = []  # min-heap

    def add(self, value: Number) -> None:
        """Record one number."""
        _require_number(value)
        if len(self._lower) == len(self._upper):
            # The lower half must grow. Pass the value through the upper half,
            # so the smallest candidate is the one that moves down.
            smallest = heapq.heappushpop(self._upper, value)
            heapq.heappush(self._lower, -smallest)
        else:
            # The upper half must grow, so the largest candidate moves up.
            largest = -heapq.heappushpop(self._lower, -value)
            heapq.heappush(self._upper, largest)

    def median(self) -> float:
        """Return the median of all numbers recorded so far."""
        if not self._lower:
            raise ValueError("no numbers have been recorded")
        if len(self._lower) > len(self._upper):
            return float(-self._lower[0])
        return (-self._lower[0] + self._upper[0]) / 2

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        return len(self._lower) + len(self._upper)


# ---------------------------------------------------------------- follow-up 1

class BoundedMedianStream:
    """Follow-up 1. Every value is an int from low to high, and the range is small."""

    def __init__(self, low: int, high: int) -> None:
        _require_range(low, high)
        self._low = low
        self._high = high
        self._amounts = [0] * (high - low + 1)  # how often each value arrived
        self._total = 0

    def add(self, value: int) -> None:
        """Record one number."""
        _require_int("value", value)
        # Without this test, a value just under low would give a negative
        # index and silently change the counter at the far end.
        if not self._low <= value <= self._high:
            raise ValueError(f"value {value} is outside [{self._low}, {self._high}]")
        self._amounts[value - self._low] += 1
        self._total += 1

    def kth_smallest(self, k: int) -> int:
        """Return the k-th smallest recorded number, where k = 1 is the smallest."""
        _require_k(k, self._total)
        for offset, amount in enumerate(self._amounts):
            if k <= amount:
                return self._low + offset
            k -= amount
        raise AssertionError("unreachable: the amounts add up to the total")

    def median(self) -> float:
        """Return the median of all numbers recorded so far."""
        if self._total == 0:
            raise ValueError("no numbers have been recorded")
        # For an odd total, both positions are the middle one.
        left = self.kth_smallest((self._total + 1) // 2)
        right = self.kth_smallest(self._total // 2 + 1)
        return (left + right) / 2

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        return self._total


# ---------------------------------------------------------------- follow-up 2

class _Node:
    __slots__ = ("value", "priority", "size", "left", "right")

    def __init__(self, value: Number) -> None:
        self.value = value
        self.priority = random.random()
        self.size = 1  # the number of nodes in this subtree
        self.left: _Node | None = None
        self.right: _Node | None = None


def _size(node: _Node | None) -> int:
    return node.size if node else 0


def _split(node: _Node | None, value: Number) -> tuple[_Node | None, _Node | None]:
    """Cut a subtree into the values <= value and the values > value."""
    if node is None:
        return None, None
    if node.value <= value:
        node.right, rest = _split(node.right, value)
        node.size = 1 + _size(node.left) + _size(node.right)
        return node, rest
    rest, node.left = _split(node.left, value)
    node.size = 1 + _size(node.left) + _size(node.right)
    return rest, node


class KthSmallestStream:
    """Follow-up 2. Any numbers may arrive, and k can differ in each query."""

    # A treap: a binary search tree by value that is also a heap by a random
    # priority. The random priorities keep the expected depth at O(log n) for
    # every order of arrival. Each node stores the size of its subtree.

    def __init__(self) -> None:
        self._root: _Node | None = None

    def add(self, value: Number) -> None:
        """Record one number."""
        _require_number(value)
        new = _Node(value)
        parent, node = None, self._root
        # Walk down past every node that must stay above the new one.
        while node is not None and node.priority >= new.priority:
            node.size += 1
            parent = node
            node = node.left if value < node.value else node.right
        new.left, new.right = _split(node, value)
        new.size = 1 + _size(new.left) + _size(new.right)
        if parent is None:
            self._root = new
        elif value < parent.value:
            parent.left = new
        else:
            parent.right = new

    def kth_smallest(self, k: int) -> Number:
        """Return the k-th smallest recorded number, where k = 1 is the smallest."""
        _require_k(k, self.count())
        node = self._root
        while True:
            smaller = _size(node.left)
            if k <= smaller:
                node = node.left
            elif k == smaller + 1:
                return node.value
            else:
                k -= smaller + 1
                node = node.right

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        return _size(self._root)


class _Fenwick:
    """Counters for the offsets 0 to size - 1, with a search by rank."""

    def __init__(self, size: int) -> None:
        self._tree = [0] * (size + 1)
        self._top = 1 << (size.bit_length() - 1) if size else 0

    def add(self, offset: int) -> None:
        index = offset + 1
        while index < len(self._tree):
            self._tree[index] += 1
            index += index & -index

    def kth(self, k: int) -> int:
        """Return the smallest offset with at least k arrivals up to it."""
        index, step = 0, self._top
        while step:
            ahead = index + step
            # Skip a block only when it holds fewer than k arrivals. With
            # "<=", the search would pass the offset that it looks for.
            if ahead < len(self._tree) and self._tree[ahead] < k:
                index = ahead
                k -= self._tree[ahead]
            step //= 2
        return index


class BoundedKthStream:
    """Follow-up 2, when every value is an int from low to high."""

    def __init__(self, low: int, high: int) -> None:
        _require_range(low, high)
        self._low = low
        self._high = high
        self._counts = _Fenwick(high - low + 1)
        self._total = 0

    def add(self, value: int) -> None:
        """Record one number."""
        _require_int("value", value)
        if not self._low <= value <= self._high:
            raise ValueError(f"value {value} is outside [{self._low}, {self._high}]")
        self._counts.add(value - self._low)
        self._total += 1

    def kth_smallest(self, k: int) -> int:
        """Return the k-th smallest recorded number, where k = 1 is the smallest."""
        _require_k(k, self._total)
        return self._low + self._counts.kth(k)

    def count(self) -> int:
        """Return how many numbers have been recorded."""
        return self._total


def answer_kth_calls(calls: Iterable[tuple[str, Number]]) -> list[Number]:
    """Follow-up 2, when the whole list of calls is known in advance.

    A call is ("add", value) or ("kth", k). Return the answers of the "kth"
    calls in order. Raise ValueError for a bad call.
    """
    calls = list(calls)
    for name, argument in calls:
        if name not in ("add", "kth"):
            raise ValueError(f"unknown call: {name!r}")
        if name == "add":
            _require_number(argument)
    domain = sorted({value for name, value in calls if name == "add"})
    counts = _Fenwick(len(domain))
    total = 0
    answers = []
    for name, argument in calls:
        if name == "add":
            counts.add(bisect_left(domain, argument))
            total += 1
        else:
            _require_k(argument, total)
            answers.append(domain[counts.kth(argument)])
    return answers
