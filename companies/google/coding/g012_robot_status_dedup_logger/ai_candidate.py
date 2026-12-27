"""Robot status deduplication and an out-of-order logger rate limiter.

RobotStatusFilter hides a status message that was already shown in the last
window. BoundedRobotFilter applies the same rule but forgets messages that can
no longer block anything, so memory stays small on an endless stream.
OutOfOrderLogger answers shouldPrintMessage calls whose timestamps may arrive
in any order. process_logger_input reads the "Q, then Q lines" input format.
"""

from __future__ import annotations

import bisect
from typing import Dict, Iterable, List, Optional, Tuple

WINDOW = 10


class RobotStatusFilter:
    """Show an event unless the same message appeared within the last window.

    By default an event exactly `window` seconds after the previous one is
    shown. Pass block_boundary=True to hide that event as well.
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
        self._last_shown[message] = time
        if last is None:
            return True
        gap = time - last
        if self.block_boundary:
            return gap > self.window
        return gap >= self.window


def filter_stream(
    events: Iterable[Tuple[int, str]], window: int = WINDOW, block_boundary: bool = False
) -> List[bool]:
    """Run a RobotStatusFilter over the stream and return one flag per event."""
    f = RobotStatusFilter(window, block_boundary)
    return [f.should_show(t, m) for t, m in events]


class BoundedRobotFilter(RobotStatusFilter):
    """RobotStatusFilter that drops messages whose window has expired.

    Before each call it removes every message whose last display is too old to
    hide anything, so memory holds only messages shown in the last window.
    """

    def _evict(self, now: int) -> None:
        limit = self.window if self.block_boundary else self.window - 1
        stale = [msg for msg, s in self._last_shown.items() if now - s > limit]
        for msg in stale:
            del self._last_shown[msg]

    def should_show(self, time: int, message: str) -> bool:
        if self._latest_time is not None and time < self._latest_time:
            raise ValueError("BoundedRobotFilter expects non-decreasing times")
        self._evict(time)
        return super().should_show(time, message)

    def tracked_messages(self) -> int:
        """Number of messages currently held in memory."""
        return len(self._last_shown)


class _BucketedSortedList:
    """A sorted multiset of ints kept as a list of short sorted buckets.

    Searching costs O(log k) and an insert moves about O(sqrt k) items, which
    avoids the O(k) front insert of one big Python list.
    """

    LOAD = 256

    def __init__(self) -> None:
        self._buckets: List[List[int]] = []
        self._maxes: List[int] = []

    def first_at_least(self, x: int) -> Optional[int]:
        """Return the smallest stored value >= x, or None."""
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

    A call (t, m) is allowed when no earlier allowed record of m lies in
    [t - window, t). Later timestamps never block earlier ones, and only
    allowed calls are stored. Each call does one O(log k) search.
    """

    def __init__(self, window: int = WINDOW) -> None:
        self.window = window
        self._allowed: Dict[str, _BucketedSortedList] = {}

    def should_print_message(self, timestamp: int, message: str) -> bool:
        times = self._allowed.get(message)
        if times is None:
            times = self._allowed[message] = _BucketedSortedList()
        s = times.first_at_least(timestamp - self.window)
        if s is not None and s < timestamp:
            return False
        times.insert(timestamp)
        return True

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
