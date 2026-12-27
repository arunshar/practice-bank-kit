"""Count events of one type inside a closed time range.

EventCounter keeps one sorted list of timestamps per event type and answers a range
query with two binary searches. OutOfOrderEventCounter accepts timestamps in any order
by storing them in small sorted blocks. RecentKeyWindow answers questions about the
last few records of a (timestamp, key) stream.
"""
from __future__ import annotations

from bisect import bisect_left, bisect_right, insort
from collections import Counter, deque
from typing import Deque, Dict, List, Optional, Tuple


def _require_int(value: int, name: str) -> int:
    """Return value, or raise ValueError when it is not a plain integer."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    return value


def _require_text(value: str, name: str) -> str:
    """Return value, or raise ValueError when it is not a string."""
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string, got {value!r}")
    return value


class EventCounter:
    """Count events per type for a stream that arrives in time order."""

    def __init__(self) -> None:
        self._times: Dict[str, List[int]] = {}

    def receive(self, event_type: str, timestamp: int) -> None:
        """Record one event in O(1) amortized time.

        Raise ValueError when an argument has the wrong type or the timestamp goes back.
        """
        _require_text(event_type, "event_type")
        _require_int(timestamp, "timestamp")
        times = self._times.setdefault(event_type, [])
        if times and timestamp < times[-1]:
            raise ValueError("timestamps must not decrease")
        times.append(timestamp)

    def count(self, event_type: str, start_time: int, end_time: int) -> int:
        """Return how many events of this type lie in [start_time, end_time], in O(log n)."""
        _require_text(event_type, "event_type")
        _require_int(start_time, "start_time")
        _require_int(end_time, "end_time")
        times = self._times.get(event_type)
        if times is None or start_time > end_time:
            return 0
        return bisect_right(times, end_time) - bisect_left(times, start_time)


class _SortedBlocks:
    """A sorted multiset of integers, stored as consecutive sorted blocks of bounded size."""

    _MAX_BLOCK = 512

    def __init__(self) -> None:
        self._blocks: List[List[int]] = []
        self._firsts: List[int] = []  # the smallest value of each block

    def add(self, value: int) -> None:
        if not self._blocks:
            self._blocks.append([value])
            self._firsts.append(value)
            return
        index = max(0, bisect_right(self._firsts, value) - 1)
        block = self._blocks[index]
        insort(block, value)
        self._firsts[index] = block[0]
        if len(block) > self._MAX_BLOCK:
            middle = len(block) // 2
            upper = block[middle:]
            del block[middle:]
            self._blocks.insert(index + 1, upper)
            self._firsts.insert(index + 1, upper[0])

    def count_at_most(self, limit: int) -> int:
        """Return how many stored values are <= limit."""
        index = bisect_right(self._firsts, limit) - 1
        if index < 0:
            return 0
        full_blocks = sum(len(self._blocks[i]) for i in range(index))
        return full_blocks + bisect_right(self._blocks[index], limit)


class OutOfOrderEventCounter:
    """Count events per type for a stream whose timestamps arrive in any order."""

    def __init__(self) -> None:
        self._times: Dict[str, _SortedBlocks] = {}

    def receive(self, event_type: str, timestamp: int) -> None:
        """Record one event. Raise ValueError when an argument has the wrong type."""
        _require_text(event_type, "event_type")
        _require_int(timestamp, "timestamp")
        if event_type not in self._times:
            self._times[event_type] = _SortedBlocks()
        self._times[event_type].add(timestamp)

    def count(self, event_type: str, start_time: int, end_time: int) -> int:
        """Return how many events of this type lie in [start_time, end_time]."""
        _require_text(event_type, "event_type")
        _require_int(start_time, "start_time")
        _require_int(end_time, "end_time")
        times = self._times.get(event_type)
        if times is None or start_time > end_time:
            return 0
        return times.count_at_most(end_time) - times.count_at_most(start_time - 1)


class RecentKeyWindow:
    """Answer questions about the most recent records of a (timestamp, key) stream."""

    def __init__(self, capacity: int, inclusive: bool = False) -> None:
        """Keep the last capacity records. With inclusive=True, a record at the query time counts."""
        if _require_int(capacity, "capacity") < 1:
            raise ValueError("capacity must be at least 1")
        self._inclusive = inclusive
        self._records: Deque[Tuple[int, str]] = deque(maxlen=capacity)
        self._latest: Optional[int] = None

    def _advance_clock(self, timestamp: int) -> None:
        """Move the clock to timestamp. Raise ValueError when that would go back in time."""
        _require_int(timestamp, "timestamp")
        if self._latest is not None and timestamp < self._latest:
            raise ValueError("timestamps must not decrease")
        self._latest = timestamp

    def record(self, timestamp: int, key: str) -> None:
        """Record one key. The deque drops the oldest record once it is full."""
        self._advance_clock(timestamp)
        self._records.append((timestamp, _require_text(key, "key")))

    def _counts_before(self, query_time: int) -> Counter[str]:
        """Return the frequency of each key among the records before query_time."""
        _require_int(query_time, "query_time")
        cutoff = query_time + 1 if self._inclusive else query_time
        return Counter(key for timestamp, key in self._records if timestamp < cutoff)

    def count_unique_before(self, query_time: int) -> int:
        """Return the number of different keys among the records before query_time."""
        return len(self._counts_before(query_time))

    def most_frequent_before(self, query_time: int) -> Optional[str]:
        """Return the most frequent key before query_time, or None when there is no record."""
        counts = self._counts_before(query_time)
        if not counts:
            return None
        return counts.most_common(1)[0][0]
