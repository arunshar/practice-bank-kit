"""Reference solution for f009: count events of one type inside a time range."""
from __future__ import annotations

import random
from bisect import bisect_left, bisect_right
from collections import Counter, deque
from typing import Deque, Dict, List, Optional, Tuple


def _check_time(value: int, name: str) -> None:
    """Raise ValueError unless value is a plain int."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def _check_text(value: str, name: str) -> None:
    """Raise ValueError unless value is a string."""
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")


class EventCounter:
    """Count events per type in a time range, for a stream whose timestamps never decrease."""

    def __init__(self) -> None:
        # Each list is sorted without any work, because events arrive in time order.
        self._times: Dict[str, List[int]] = {}
        self._latest: Optional[int] = None  # newest timestamp over all types

    def receive(self, event_type: str, timestamp: int) -> None:
        """Record one event of event_type at timestamp.

        Raise ValueError, and record nothing, when event_type is not a string, when
        timestamp is not an integer, or when timestamp is smaller than the timestamp
        of the previous recorded event of any type.
        """
        _check_text(event_type, "event_type")
        _check_time(timestamp, "timestamp")
        if self._latest is not None and timestamp < self._latest:
            raise ValueError("timestamps must not decrease")
        self._latest = timestamp
        self._times.setdefault(event_type, []).append(timestamp)

    def count(self, event_type: str, start_time: int, end_time: int) -> int:
        """Return the number of event_type events t with start_time <= t <= end_time.

        Return 0 for an unknown type and when start_time > end_time. Raise ValueError
        when event_type is not a string or when a time is not an integer.
        """
        _check_text(event_type, "event_type")
        _check_time(start_time, "start_time")
        _check_time(end_time, "end_time")
        # get() is deliberate: a defaultdict lookup would store every unknown type.
        times = self._times.get(event_type)
        if times is None or start_time > end_time:
            return 0
        # (events at or before the end) minus (events strictly before the start)
        return bisect_right(times, end_time) - bisect_left(times, start_time)


class _Node:
    """One event in a treap. size is the number of events in this subtree."""

    __slots__ = ("time", "priority", "size", "left", "right")

    def __init__(self, time: int, priority: float) -> None:
        self.time = time
        self.priority = priority
        self.size = 1
        self.left: Optional[_Node] = None
        self.right: Optional[_Node] = None


def _size(node: Optional[_Node]) -> int:
    return 0 if node is None else node.size


class _OrderedTimes:
    """A multiset of times: a search tree on time and a max-heap on random priority.

    The random priorities keep the expected depth logarithmic for every arrival order.
    All methods use loops, so the recursion limit does not matter.
    """

    def __init__(self, rng: random.Random) -> None:
        self._rng = rng
        self._root: Optional[_Node] = None

    def add(self, time: int) -> None:
        new = _Node(time, self._rng.random())

        # 1. Walk down past every node that outranks the new one. Each gains one event.
        parent: Optional[_Node] = None
        current = self._root
        while current is not None and current.priority >= new.priority:
            current.size += 1
            parent = current
            current = current.right if time >= current.time else current.left

        # 2. Put the new node here.
        if parent is None:
            self._root = new
        elif time >= parent.time:
            parent.right = new
        else:
            parent.left = new

        # 3. Split the displaced subtree: times <= time go left, later times go right.
        cut_path: List[_Node] = []
        left_tail, right_tail = new, new  # where the next left or right piece attaches
        while current is not None:
            cut_path.append(current)
            if current.time <= time:
                if left_tail is new:
                    new.left = current
                else:
                    left_tail.right = current
                left_tail, current = current, current.right
            else:
                if right_tail is new:
                    new.right = current
                else:
                    right_tail.left = current
                right_tail, current = current, current.left
        if left_tail is not new:
            left_tail.right = None
        if right_tail is not new:
            right_tail.left = None

        # 4. Repair the sizes from the bottom of the cut up to the new node.
        for node in reversed(cut_path):
            node.size = 1 + _size(node.left) + _size(node.right)
        new.size = 1 + _size(new.left) + _size(new.right)

    def count_at_most(self, limit: int) -> int:
        """Return how many stored times are <= limit."""
        total = 0
        node = self._root
        while node is not None:
            if node.time <= limit:
                total += _size(node.left) + 1  # this node and its whole left subtree
                node = node.right
            else:
                node = node.left
        return total


class OutOfOrderEventCounter:
    """Count events per type in a time range, for events that arrive in any time order."""

    def __init__(self) -> None:
        self._rng = random.Random()
        self._times: Dict[str, _OrderedTimes] = {}

    def receive(self, event_type: str, timestamp: int) -> None:
        """Record one event of event_type at timestamp. Any order of timestamps is valid.

        Raise ValueError, and record nothing, when event_type is not a string or when
        timestamp is not an integer.
        """
        _check_text(event_type, "event_type")
        _check_time(timestamp, "timestamp")
        if event_type not in self._times:
            self._times[event_type] = _OrderedTimes(self._rng)
        self._times[event_type].add(timestamp)

    def count(self, event_type: str, start_time: int, end_time: int) -> int:
        """Return the number of event_type events t with start_time <= t <= end_time.

        Return 0 for an unknown type and when start_time > end_time. Raise ValueError
        when event_type is not a string or when a time is not an integer.
        """
        _check_text(event_type, "event_type")
        _check_time(start_time, "start_time")
        _check_time(end_time, "end_time")
        times = self._times.get(event_type)
        if times is None or start_time > end_time:
            return 0
        # Times are integers, so "before the start" means "at most start - 1".
        return times.count_at_most(end_time) - times.count_at_most(start_time - 1)


class RecentKeyWindow:
    """Answer questions about the most recent records of a (timestamp, key) stream."""

    def __init__(self, capacity: int, inclusive: bool = False) -> None:
        """Keep only the last capacity records.

        A record at time t is before query_time when t < query_time. With inclusive=True
        it is also before query_time when t == query_time. Raise ValueError unless
        capacity is an integer of at least 1.
        """
        _check_time(capacity, "capacity")
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self._capacity = capacity
        self._inclusive = inclusive
        self._records: Deque[Tuple[int, str]] = deque()

    def record(self, timestamp: int, key: str) -> None:
        """Record one event. Forget the oldest record when more than capacity are held.

        Raise ValueError, and record nothing, when key is not a string, when timestamp
        is not an integer, or when timestamp is smaller than that of the previous record.
        """
        _check_time(timestamp, "timestamp")
        _check_text(key, "key")
        # The newest record is never evicted by itself, so the last item is the latest time.
        if self._records and timestamp < self._records[-1][0]:
            raise ValueError("timestamps must not decrease")
        self._records.append((timestamp, key))
        if len(self._records) > self._capacity:
            self._records.popleft()

    def _frequencies_before(self, query_time: int) -> Counter[str]:
        """Count each key over the kept records that pass the cutoff."""
        _check_time(query_time, "query_time")
        counts: Counter[str] = Counter()
        for timestamp, key in self._records:
            passes = timestamp <= query_time if self._inclusive else timestamp < query_time
            if not passes:
                break  # Records are in time order, so no later one can pass.
            counts[key] += 1
        return counts

    def count_unique_before(self, query_time: int) -> int:
        """Return the number of different keys among the kept records before query_time.

        Raise ValueError when query_time is not an integer.
        """
        return len(self._frequencies_before(query_time))

    def most_frequent_before(self, query_time: int) -> Optional[str]:
        """Return the key with the most kept records before query_time.

        The smallest key in string order wins a tie. Return None when no kept record is
        before query_time. Raise ValueError when query_time is not an integer.
        """
        counts = self._frequencies_before(query_time)
        if not counts:
            return None
        return min(counts, key=lambda key: (-counts[key], key))
