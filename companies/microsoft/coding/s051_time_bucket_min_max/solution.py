"""s051: minimum and maximum per fixed time bucket in an event stream.

bucket_min_max: the base question, for events in any order.
stream_bucket_min_max: variant 1, ordered events and an unbounded stream.
bucket_min_max_with_gaps: variant 2, empty buckets reported.
bucket_time_range: variant 3, events that carry no value.
LateBucketAggregator: variant 4, late events.
sliding_min_max: variant 5, a window that ends at each event.
session_min_max: variant 6, sessions split by inactivity.
merge_bucket_maps: variant 7, partial results from several machines.
"""

from __future__ import annotations

import heapq
from collections import deque
from typing import Deque, Dict, Iterable, Iterator, List, Optional, Tuple, Union

Number = Union[int, float]
Event = Tuple[int, Number]
Pair = Tuple[Number, Number]
Bucket = Tuple[int, Number, Number]


def _check_int(name: str, x: object, minimum: Optional[int] = None) -> None:
    """Raise ValueError unless x is a real integer that is at least minimum."""
    if isinstance(x, bool) or not isinstance(x, int):
        raise ValueError(f"{name} must be an integer")
    if minimum is not None and x < minimum:
        raise ValueError(f"{name} must be at least {minimum}")


def _check_event(timestamp: object, value: object) -> None:
    """Raise ValueError for a bad timestamp or a value that cannot be ordered."""
    _check_int("timestamp", timestamp)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("value must be a number")
    if value != value:  # Only NaN differs from itself.
        raise ValueError("value must not be NaN")


def _ordered(events: Iterable[Event]) -> Iterator[Event]:
    """Yield checked events, and raise ValueError when time goes backward."""
    previous: Optional[int] = None
    for timestamp, value in events:
        _check_event(timestamp, value)
        if previous is not None and timestamp < previous:
            raise ValueError("timestamps must never decrease")
        previous = timestamp
        yield timestamp, value


def _widen(table: Dict[int, Pair], start: int, low: Number, high: Number) -> None:
    """Extend the pair stored for one bucket so that it covers low and high."""
    pair = table.get(start)
    if pair is None:
        table[start] = (low, high)
    else:
        table[start] = (min(pair[0], low), max(pair[1], high))


def bucket_min_max(events: Iterable[Event], width: int) -> Dict[int, Pair]:
    """Return a dict from each non-empty bucket's start to its (minimum, maximum).

    Raise ValueError for a width below 1 or an invalid event.
    """
    _check_int("width", width, 1)
    table: Dict[int, Pair] = {}
    for timestamp, value in events:
        _check_event(timestamp, value)
        # Python's // rounds down, so negative timestamps also land correctly.
        _widen(table, timestamp // width * width, value, value)
    return table


def stream_bucket_min_max(events: Iterable[Event], width: int) -> Iterator[Bucket]:
    """Return an iterator of (start, minimum, maximum), one per non-empty bucket.

    Raise ValueError at the call for a bad width, and during iteration for an
    invalid event or a timestamp that decreases.
    """
    # The check sits outside the generator, so it runs at the call.
    _check_int("width", width, 1)
    return _stream_buckets(events, width)


def _stream_buckets(events: Iterable[Event], width: int) -> Iterator[Bucket]:
    """Yield each bucket when a later one begins, then yield the last one."""
    current: Optional[Bucket] = None
    for timestamp, value in _ordered(events):
        start = timestamp // width * width
        if current is not None and current[0] == start:
            current = (start, min(current[1], value), max(current[2], value))
        else:
            if current is not None:
                yield current
            current = (start, value, value)
    if current is not None:
        yield current


def bucket_min_max_with_gaps(
    events: Iterable[Event], width: int
) -> List[Tuple[int, Optional[Pair]]]:
    """Return (start, pair) for every bucket from the earliest to the latest.

    The pair is None for an empty bucket. Raise ValueError as bucket_min_max does.
    """
    table = bucket_min_max(events, width)
    if not table:
        return []
    # A range over the span avoids a sort of the starts.
    return [(s, table.get(s)) for s in range(min(table), max(table) + 1, width)]


def bucket_time_range(timestamps: Iterable[int], width: int) -> Dict[int, Tuple[int, int]]:
    """Return a dict from each non-empty bucket's start to its (earliest, latest) time.

    Raise ValueError for a width below 1 or a timestamp that is not an integer.
    """
    return bucket_min_max(((t, t) for t in timestamps), width)  # type: ignore[return-value]


class LateBucketAggregator:
    """Report each bucket once, while accepting events that are slightly late."""

    def __init__(self, width: int, allowed_lateness: int) -> None:
        _check_int("width", width, 1)
        _check_int("allowed_lateness", allowed_lateness, 0)
        self.dropped = 0
        self._width = width
        self._lateness = allowed_lateness
        self._latest: Optional[int] = None  # Largest timestamp seen so far.
        self._table: Dict[int, Pair] = {}  # Open buckets only.
        self._starts: List[int] = []  # Min-heap of the open bucket starts.
        self._finished = False

    def add(self, timestamp: int, value: Number) -> List[Bucket]:
        """Return the buckets that this event closes, in rising order of start.

        Raise ValueError for an invalid event or after flush.
        """
        if self._finished:
            raise ValueError("the stream has ended")
        _check_event(timestamp, value)
        if self._latest is None or timestamp > self._latest:
            self._latest = timestamp
        watermark = self._latest - self._lateness
        start = timestamp // self._width * self._width
        if start + self._width <= watermark:
            self.dropped += 1
            return []  # An old event never moves the watermark.
        if start not in self._table:
            heapq.heappush(self._starts, start)
        _widen(self._table, start, value, value)
        closed: List[Bucket] = []
        while self._starts[0] + self._width <= watermark:
            closed.append(self._pop())
        return closed

    def flush(self) -> List[Bucket]:
        """Return the buckets that are still open, in rising order, and end the stream.

        Raise ValueError when the stream has already ended.
        """
        if self._finished:
            raise ValueError("the stream has ended")
        self._finished = True
        return [self._pop() for _ in range(len(self._starts))]

    def _pop(self) -> Bucket:
        """Remove the earliest open bucket and return its result."""
        start = heapq.heappop(self._starts)
        low, high = self._table.pop(start)
        return start, low, high


def sliding_min_max(events: Iterable[Event], width: int) -> List[Pair]:
    """Return, for each event at time t, the pair over times in (t - width, t].

    Only events up to and including the current one count. Raise ValueError for
    a bad width, an invalid event or a timestamp that decreases.
    """
    _check_int("width", width, 1)
    lows: Deque[Event] = deque()  # Values rise from left to right.
    highs: Deque[Event] = deque()  # Values fall from left to right.
    result: List[Pair] = []
    for timestamp, value in _ordered(events):
        # A newer value that is at least as extreme outlives the older one.
        while lows and lows[-1][1] >= value:
            lows.pop()
        lows.append((timestamp, value))
        while highs and highs[-1][1] <= value:
            highs.pop()
        highs.append((timestamp, value))
        # The newest event is always inside, so neither deque becomes empty.
        while lows[0][0] <= timestamp - width:
            lows.popleft()
        while highs[0][0] <= timestamp - width:
            highs.popleft()
        result.append((lows[0][1], highs[0][1]))
    return result


def session_min_max(
    events: Iterable[Event], gap: int
) -> List[Tuple[int, int, Number, Number]]:
    """Return (first_time, last_time, minimum, maximum) for each session in order.

    A new session starts when an event comes more than gap after the previous
    one. Raise ValueError for a negative gap, an invalid event or a timestamp
    that decreases.
    """
    _check_int("gap", gap, 0)
    sessions: List[Tuple[int, int, Number, Number]] = []
    for timestamp, value in _ordered(events):
        if sessions and timestamp - sessions[-1][1] <= gap:
            first, _, low, high = sessions[-1]
            sessions[-1] = (first, timestamp, min(low, value), max(high, value))
        else:
            sessions.append((timestamp, timestamp, value, value))
    return sessions


def merge_bucket_maps(parts: Iterable[Dict[int, Pair]]) -> Dict[int, Pair]:
    """Return one dict that covers the events behind all the given dicts.

    Every part must come from bucket_min_max with the same width. The inputs
    are left unchanged.
    """
    merged: Dict[int, Pair] = {}
    for part in parts:
        for start, (low, high) in part.items():
            _widen(merged, start, low, high)
    return merged
