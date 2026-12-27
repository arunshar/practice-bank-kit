"""g069: temperature monitor with a moving average and an O(1) maximum.

Base problem: a count window of the last N readings.
Variant: a day window that keeps readings from the last N days.
Extension: the same idea with a second deque gives an O(1) minimum.
"""

from __future__ import annotations

from collections import deque
from typing import Deque, List, Optional, Tuple


class TemperatureMonitor:
    """Keeps the last n readings with O(1) average, max and min queries."""

    def __init__(self, n: int) -> None:
        if n < 1:
            raise ValueError("window size must be at least 1")
        self.n = n
        self._window: Deque[int] = deque()  # the readings, oldest first
        self._sum = 0  # Python ints never overflow, but C++ or Java needs 64 bits
        self._index = 0  # index of the next reading
        # Each deque holds (index, value). Values are non-increasing in
        # _maxq and non-decreasing in _minq, so the front is the answer.
        self._maxq: Deque[Tuple[int, int]] = deque()
        self._minq: Deque[Tuple[int, int]] = deque()

    def insert(self, t: int) -> None:
        """Add a reading. Amortized O(1) because each index is popped once."""
        i = self._index
        self._index += 1
        self._window.append(t)
        self._sum += t
        if len(self._window) > self.n:
            self._sum -= self._window.popleft()
        oldest = i - self.n + 1  # smallest index still in the window
        # Drop smaller or equal values from the back: they can never be the max
        # again, because t is newer and at least as large.
        while self._maxq and self._maxq[-1][1] <= t:
            self._maxq.pop()
        self._maxq.append((i, t))
        while self._maxq[0][0] < oldest:
            self._maxq.popleft()
        while self._minq and self._minq[-1][1] >= t:
            self._minq.pop()
        self._minq.append((i, t))
        while self._minq[0][0] < oldest:
            self._minq.popleft()

    def _check(self) -> None:
        if not self._window:
            raise ValueError("no readings yet")

    def get_moving_average(self) -> float:
        """Mean of the readings in the window, in O(1)."""
        self._check()
        return self._sum / len(self._window)

    def get_max_temp(self) -> int:
        """Largest reading in the window, in O(1)."""
        self._check()
        return self._maxq[0][1]

    def get_min_temp(self) -> int:
        """Smallest reading in the window, in O(1) (follow-up extension)."""
        self._check()
        return self._minq[0][1]


class DayWindowMonitor:
    """Variant: keeps readings whose timestamp s satisfies s > now - days.

    Timestamps must be non-decreasing. Expiry happens on insert and on any
    query that passes a later `now`. Each reading is popped at most once from
    each deque, so every operation is amortized O(1).
    """

    def __init__(self, days: int) -> None:
        if days < 1:
            raise ValueError("days must be at least 1")
        self.days = days
        self._now: Optional[int] = None
        self._window: Deque[Tuple[int, int]] = deque()  # (timestamp, value)
        self._sum = 0
        self._maxq: Deque[Tuple[int, int]] = deque()  # (timestamp, value)

    def _advance(self, now: Optional[int]) -> None:
        if now is not None:
            if self._now is not None and now < self._now:
                raise ValueError("time must not go backwards")
            self._now = now
        if self._now is None:
            return
        cutoff = self._now - self.days  # readings at or before this expire
        while self._window and self._window[0][0] <= cutoff:
            self._sum -= self._window.popleft()[1]
        while self._maxq and self._maxq[0][0] <= cutoff:
            self._maxq.popleft()

    def insert(self, timestamp: int, t: int) -> None:
        """Add a reading taken at `timestamp` (in days)."""
        self._advance(timestamp)
        self._window.append((timestamp, t))
        self._sum += t
        while self._maxq and self._maxq[-1][1] <= t:
            self._maxq.pop()
        self._maxq.append((timestamp, t))

    def get_moving_average(self, now: Optional[int] = None) -> float:
        self._advance(now)
        if not self._window:
            raise ValueError("no readings in the window")
        return self._sum / len(self._window)

    def get_max_temp(self, now: Optional[int] = None) -> int:
        self._advance(now)
        if not self._maxq:
            raise ValueError("no readings in the window")
        return self._maxq[0][1]


def run_ops(text: str) -> List[str]:
    """Text driver for the practice format: 'N Q' then Q operation lines."""
    tokens = text.split()
    n, q = int(tokens[0]), int(tokens[1])
    mon = TemperatureMonitor(n)
    out: List[str] = []
    pos = 2
    for _ in range(q):
        op = tokens[pos]
        pos += 1
        if op == "insert":
            mon.insert(int(tokens[pos]))
            pos += 1
        elif op == "avg":
            out.append(f"{mon.get_moving_average():.2f}")
        elif op == "max":
            out.append(str(mon.get_max_temp()))
        else:
            raise ValueError(f"unknown operation: {op}")
    return out


if __name__ == "__main__":
    import sys

    print("\n".join(run_ops(sys.stdin.read())))
