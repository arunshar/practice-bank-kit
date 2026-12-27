"""Metric store with range queries over time (p096).

Public names:
    Aggregate, MetricStore, format_aggregate, answer_all_at_once, run_program
"""

from __future__ import annotations

import random
from bisect import bisect_left, bisect_right
from typing import NamedTuple, Optional, Sequence

_INT_MIN, _INT_MAX = -(2**31), 2**31 - 1
_MAX_OPERATIONS = 10**5
_RULES = ("all", "exact", "first", "last", "min", "max", "sum")
_DIGITS = frozenset("0123456789")


class Aggregate(NamedTuple):
    """Summary of the readings in a range: how many, their sum, smallest and largest."""

    count: int
    total: int
    smallest: int
    largest: int

    @property
    def average(self) -> float:
        """Return the sum divided by the count."""
        return self.total / self.count


def _combine(a: Optional[Aggregate], b: Optional[Aggregate]) -> Optional[Aggregate]:
    """Summary of two disjoint groups of readings. None means an empty group."""
    if a is None:
        return b
    if b is None:
        return a
    return Aggregate(a.count + b.count, a.total + b.total,
                     min(a.smallest, b.smallest), max(a.largest, b.largest))


def _single(value: int) -> Aggregate:
    return Aggregate(1, value, value, value)


def _merge_report(own: Aggregate, value: int, rule: str) -> Aggregate:
    """New summary of one instant after another report arrives for it."""
    if rule in ("all", "exact"):  # exact repeats were filtered out earlier
        return _combine(own, _single(value))
    old = own.total  # under the other rules an instant holds one reading
    if rule == "first":
        return own
    if rule == "last":
        return _single(value)
    if rule == "min":
        return _single(min(old, value))
    if rule == "max":
        return _single(max(old, value))
    return _single(old + value)


def _check_int(number: object) -> None:
    if type(number) is not int or not _INT_MIN <= number <= _INT_MAX:
        raise ValueError(f"not a 32-bit integer: {number!r}")


def _check_key(key: object) -> None:
    if not isinstance(key, str) or key.split() != [key]:
        raise ValueError(f"bad key: {key!r}")


# A treap: a search tree on time, kept shallow by random priorities.
class _Node:
    __slots__ = ("time", "priority", "own", "whole", "first", "last", "left", "right")

    def __init__(self, time: int, value: int, priority: float) -> None:
        self.time = time
        self.priority = priority
        self.own = _single(value)    # readings at exactly this time
        self.whole = self.own        # readings in this whole subtree
        self.first = self.last = time
        self.left: Optional[_Node] = None
        self.right: Optional[_Node] = None

    def refresh(self) -> None:
        """Rebuild the cached subtree fields from the two children."""
        whole = self.own
        self.first = self.last = self.time
        if self.left is not None:
            whole = _combine(self.left.whole, whole)
            self.first = self.left.first
        if self.right is not None:
            whole = _combine(whole, self.right.whole)
            self.last = self.right.last
        self.whole = whole


def _rotate_right(node: _Node) -> _Node:
    top = node.left
    node.left, top.right = top.right, node
    node.refresh()
    top.refresh()
    return top


def _rotate_left(node: _Node) -> _Node:
    top = node.right
    node.right, top.left = top.left, node
    node.refresh()
    top.refresh()
    return top


# Recursion depth equals the tree height, which is O(log m) in expectation.
def _insert(node: Optional[_Node], time: int, value: int,
            rule: str, rng: random.Random) -> _Node:
    if node is None:
        return _Node(time, value, rng.random())
    if time == node.time:
        node.own = _merge_report(node.own, value, rule)
    elif time < node.time:
        node.left = _insert(node.left, time, value, rule, rng)
        if node.left.priority > node.priority:
            return _rotate_right(node)
    else:
        node.right = _insert(node.right, time, value, rule, rng)
        if node.right.priority > node.priority:
            return _rotate_left(node)
    node.refresh()
    return node


def _query(node: Optional[_Node], start: int, end: int) -> Optional[Aggregate]:
    if node is None or node.last < start or node.first > end:
        return None
    if start <= node.first and node.last <= end:
        return node.whole  # the whole subtree is inside, so stop here
    result = _query(node.left, start, end)
    if start <= node.time <= end:
        result = _combine(result, node.own)
    return _combine(result, _query(node.right, start, end))


class MetricStore:
    """Timestamped integer readings for named metrics."""

    def __init__(self, duplicates: str = "all") -> None:
        """Create an empty store.

        duplicates says what repeated reports of one key at one time mean:
        "all" keeps every report, "exact" ignores a repeated (key, time, value),
        "first" and "last" keep one report, and "min", "max" and "sum" keep one
        reading built from all of them. Any other string raises ValueError.
        """
        if duplicates not in _RULES:
            raise ValueError(f"unknown duplicate rule: {duplicates!r}")
        self._rule = duplicates
        self._roots: dict[str, _Node] = {}
        self._seen: set[tuple[str, int, int]] = set()
        self._rng = random.Random()

    def add(self, key: str, timestamp: int, value: int) -> None:
        """Record one report. Raise ValueError for a bad key or number."""
        _check_key(key)
        _check_int(timestamp)
        _check_int(value)
        if self._rule == "exact":
            if (key, timestamp, value) in self._seen:
                return
            self._seen.add((key, timestamp, value))
        self._roots[key] = _insert(self._roots.get(key), timestamp, value,
                                   self._rule, self._rng)

    def aggregate(self, key: str, start: int, end: int) -> Optional[Aggregate]:
        """Summarize the readings of key with start <= time <= end, or return None."""
        _check_key(key)
        _check_int(start)
        _check_int(end)
        if start > end:
            return None
        return _query(self._roots.get(key), start, end)


def format_aggregate(result: Optional[Aggregate]) -> str:
    """Return "count sum min max avg" with two decimals in avg, or "EMPTY".

    A half in the third decimal rounds away from zero.
    """
    if result is None:
        return "EMPTY"
    # Integer arithmetic avoids binary floating point surprises at exact halves.
    hundredths, rest = divmod(abs(result.total) * 100, result.count)
    if 2 * rest >= result.count:
        hundredths += 1
    sign = "-" if result.total < 0 and hundredths else ""
    avg = f"{sign}{hundredths // 100}.{hundredths % 100:02d}"
    return (f"{result.count} {result.total} {result.smallest} "
            f"{result.largest} {avg}")


def answer_all_at_once(operations: Sequence[tuple]) -> list[Optional[Aggregate]]:
    """Return the answer to each "AGG" operation, in order.

    Each operation is ("ADD", key, timestamp, value) or ("AGG", key, start, end).
    An "AGG" sees only the "ADD" operations listed before it, and every "ADD"
    counts as its own reading.
    """
    times: dict[str, set[int]] = {}
    for name, key, first, second in operations:
        if name not in ("ADD", "AGG"):
            raise ValueError(f"unknown operation: {name!r}")
        _check_key(key)
        _check_int(first)
        _check_int(second)
        if name == "ADD":
            times.setdefault(key, set()).add(first)

    # One bottom-up segment tree per key, over that key's sorted times.
    order = {key: sorted(found) for key, found in times.items()}
    trees: dict[str, list] = {key: [None] * (2 * len(t)) for key, t in order.items()}
    answers = []
    for name, key, first, second in operations:
        sorted_times = order.get(key, [])
        tree = trees.get(key, [])
        size = len(sorted_times)
        if name == "ADD":
            i = size + bisect_left(sorted_times, first)
            while i:
                tree[i] = _combine(tree[i], _single(second))
                i //= 2
            continue
        low = size + bisect_left(sorted_times, first)
        high = size + bisect_right(sorted_times, second)
        result = None
        while low < high:
            if low & 1:
                result = _combine(result, tree[low])
                low += 1
            if high & 1:
                high -= 1
                result = _combine(result, tree[high])
            low //= 2
            high //= 2
        answers.append(result)
    return answers


def _parse_int(token: str) -> int:
    body = token[1:] if token.startswith("-") else token
    if not body or not set(body) <= _DIGITS:
        raise ValueError(f"not an integer: {token!r}")
    return int(token)


def run_program(text: str) -> list[str]:
    """Run the program form and return one output line per "AGG" operation.

    Raise ValueError when the text does not follow the format.
    """
    lines = text.rstrip().split("\n")
    count = _parse_int(lines[0].strip())
    if not 1 <= count <= _MAX_OPERATIONS or len(lines) != count + 1:
        raise ValueError("operation count is out of range or does not match")
    store = MetricStore()
    output = []
    for line in lines[1:]:
        parts = line.split()
        if len(parts) != 4 or parts[0] not in ("ADD", "AGG"):
            raise ValueError(f"bad operation: {line!r}")
        name, key = parts[0], parts[1]
        first, second = _parse_int(parts[2]), _parse_int(parts[3])
        if name == "ADD":
            store.add(key, first, second)
        else:
            output.append(format_aggregate(store.aggregate(key, first, second)))
    return output


if __name__ == "__main__":
    import sys

    print("\n".join(run_program(sys.stdin.read())))
