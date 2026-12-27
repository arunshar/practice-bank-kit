"""g012: robot status deduplication and an out-of-order logger rate limiter.

Three classes and one helper live here.

RobotStatusFilter: base version. Events arrive in time order, and the filter keeps
    one last-display time per message. Each call is O(1) expected time.
BoundedRobotFilter: the same rule with memory bounded by the messages shown in the
    last window. It evicts stale entries with a queue (follow-up 2).
OutOfOrderLogger: the logger variant. It keeps a sorted list of allowed timestamps
    per message and answers each call with one binary search.
process_logger_input: parses the "Q, then Q lines" input format of the logger page.
"""

from __future__ import annotations

import bisect
from collections import deque
from typing import Deque, Dict, Iterable, List, Optional, Tuple

WINDOW = 10


class RobotStatusFilter:
    """Hide a message when the same message was displayed in the last window.

    The filter stores the last display time per message. A hidden event changes
    nothing, so it never restarts the window.

    With block_boundary=False (the default), a gap of exactly `window` seconds is
    shown. With block_boundary=True, that gap is hidden too.
    """

    def __init__(self, window: int = WINDOW, block_boundary: bool = False) -> None:
        self.window = window
        self.block_boundary = block_boundary
        self._last_shown: Dict[str, int] = {}
        self._latest_time: Optional[int] = None

    def should_show(self, time: int, message: str) -> bool:
        if self._latest_time is not None and time < self._latest_time:
            raise ValueError("RobotStatusFilter expects non-decreasing times")
        self._latest_time = time

        last = self._last_shown.get(message)
        if last is not None:
            gap = time - last
            hidden = gap <= self.window if self.block_boundary else gap < self.window
            if hidden:
                return False
        # Only a displayed event updates state.
        self._last_shown[message] = time
        return True


def filter_stream(
    events: Iterable[Tuple[int, str]], window: int = WINDOW, block_boundary: bool = False
) -> List[bool]:
    """Run RobotStatusFilter over a whole stream and return one flag per event."""
    f = RobotStatusFilter(window, block_boundary)
    return [f.should_show(t, m) for t, m in events]


class BoundedRobotFilter(RobotStatusFilter):
    """RobotStatusFilter whose memory holds only messages shown in the last window.

    Every display is pushed onto a FIFO queue. Before each call, entries older than
    the window are popped, and a message is deleted from the map when the popped
    entry is still its latest display. Each display is pushed and popped once, so
    the extra cost is O(1) amortized per call.
    """

    def __init__(self, window: int = WINDOW, block_boundary: bool = False) -> None:
        super().__init__(window, block_boundary)
        self._queue: Deque[Tuple[int, str]] = deque()

    def _evict(self, now: int) -> None:
        # An entry at time s can still hide an event at `now` only while
        # now - s < window (or <= window under the strict rule).
        limit = self.window if self.block_boundary else self.window - 1
        while self._queue and now - self._queue[0][0] > limit:
            s, msg = self._queue.popleft()
            if self._last_shown.get(msg) == s:
                del self._last_shown[msg]

    def should_show(self, time: int, message: str) -> bool:
        if self._latest_time is not None and time < self._latest_time:
            raise ValueError("BoundedRobotFilter expects non-decreasing times")
        self._evict(time)
        shown = super().should_show(time, message)
        if shown:
            self._queue.append((time, message))
        return shown

    def tracked_messages(self) -> int:
        """Number of messages currently held in memory."""
        return len(self._last_shown)


class _BucketedSortedList:
    """A sorted multiset of ints stored as a list of short sorted buckets.

    A plain sorted Python list needs an O(k) memory move for every insert at
    the front, and a strictly decreasing stream of 2 * 10^5 calls then takes
    several seconds. Buckets of at most 2 * LOAD items cap each move at
    O(LOAD + k / LOAD), which is about O(sqrt k) and fast in practice. A
    balanced search tree would give O(log k) in a language that has one.
    """

    LOAD = 256

    def __init__(self) -> None:
        self._buckets: List[List[int]] = []
        self._maxes: List[int] = []

    def first_at_least(self, x: int) -> Optional[int]:
        """Smallest stored value >= x, or None. O(log k)."""
        bi = bisect.bisect_left(self._maxes, x)
        if bi == len(self._maxes):
            return None
        bucket = self._buckets[bi]
        return bucket[bisect.bisect_left(bucket, x)]

    def insert(self, x: int) -> None:
        if not self._buckets:
            self._buckets.append([x])
            self._maxes.append(x)
            return
        bi = bisect.bisect_left(self._maxes, x)
        if bi == len(self._maxes):
            bi -= 1
        bucket = self._buckets[bi]
        bisect.insort(bucket, x)
        self._maxes[bi] = bucket[-1]
        if len(bucket) > 2 * self.LOAD:
            half = len(bucket) // 2
            right = bucket[half:]
            del bucket[half:]
            self._buckets.insert(bi + 1, right)
            self._maxes[bi] = bucket[-1]
            self._maxes.insert(bi + 1, right[-1])

    def __len__(self) -> int:
        return sum(len(b) for b in self._buckets)

    def to_list(self) -> List[int]:
        return [v for b in self._buckets for v in b]


class OutOfOrderLogger:
    """Logger rate limiter that accepts timestamps in any order.

    A call (t, m) returns True when no earlier allowed record of m has a
    timestamp s with t - window <= s <= t. The range [t - window, t) comes from the
    contract, and s == t is included because the first allowed call at a given
    timestamp wins. A later timestamp never blocks an earlier one. Only allowed
    calls are stored.

    Per call: one O(log k) search for the smallest stored record >= t - window,
    where k is the number of stored records of that message, plus one insert
    into a bucketed sorted list. The insert moves at most O(sqrt k) items, so a
    strictly decreasing stream of 2 * 10^5 calls stays fast. A balanced tree
    would make the insert O(log k).
    """

    def __init__(self, window: int = WINDOW) -> None:
        self.window = window
        self._allowed: Dict[str, _BucketedSortedList] = {}

    def should_print_message(self, timestamp: int, message: str) -> bool:
        times = self._allowed.get(message)
        if times is None:
            times = self._allowed[message] = _BucketedSortedList()
        # Smallest stored timestamp that is >= timestamp - window.
        s = times.first_at_least(timestamp - self.window)
        if s is not None and s <= timestamp:
            return False
        times.insert(timestamp)
        return True

    # LeetCode-style alias.
    shouldPrintMessage = should_print_message


def process_logger_input(text: str, window: int = WINDOW) -> str:
    """Parse "Q, then Q lines of 'timestamp message'" and return the output lines."""
    tokens = text.split()
    if not tokens:
        return ""
    q = int(tokens[0])
    logger = OutOfOrderLogger(window)
    out: List[str] = []
    for k in range(q):
        ts = int(tokens[1 + 2 * k])
        msg = tokens[2 + 2 * k]
        out.append("true" if logger.should_print_message(ts, msg) else "false")
    return "\n".join(out)


if __name__ == "__main__":
    import sys

    sys.stdout.write(process_logger_input(sys.stdin.read()) + "\n")
