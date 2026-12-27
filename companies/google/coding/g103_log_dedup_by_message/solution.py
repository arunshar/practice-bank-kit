"""Deduplicate (timestamp, message) logs, in batch and on a live stream."""

from __future__ import annotations

import heapq
from typing import Callable, Iterable, Optional

Log = tuple[int, str]
Normalize = Optional[Callable[[str], str]]

KEEP_FIRST = "first"
KEEP_LATEST = "latest"


def keep_first(logs: Iterable[Log], normalize: Normalize = None) -> list[Log]:
    """Return the first log (by input order) of each message.

    The result is ordered by timestamp, then by message text. Messages are equal
    when their normalized forms are equal (exact text when normalize is None).
    """
    kept: dict[str, Log] = {}
    for timestamp, message in logs:
        key = message if normalize is None else normalize(message)
        if key not in kept:
            kept[key] = (timestamp, message)
    # A log is (timestamp, message), so tuple order breaks time ties by text.
    return sorted(kept.values())


def keep_latest(logs: Iterable[Log], normalize: Normalize = None) -> list[Log]:
    """Return the log with the greatest timestamp of each message.

    Among equal timestamps of one message, the earliest arrival is returned.
    The result is ordered by timestamp, then by message text.
    """
    kept: dict[str, Log] = {}
    for timestamp, message in logs:
        key = message if normalize is None else normalize(message)
        if key not in kept or timestamp > kept[key][0]:
            kept[key] = (timestamp, message)
    return sorted(kept.values())


def merge_outputs(parts: Iterable[list[Log]]) -> list[Log]:
    """Combine ordered results from machines that hold disjoint messages."""
    return list(heapq.merge(*parts))


class LogStream:
    """Live version of the two batch functions.

    policy is KEEP_FIRST or KEEP_LATEST. A message that has been emitted by
    pop_next or drain is not accepted again until expire forgets it.
    """

    def __init__(self, policy: str = KEEP_LATEST, normalize: Normalize = None) -> None:
        """Create an empty stream. Raise ValueError for an unknown policy."""
        if policy not in (KEEP_FIRST, KEEP_LATEST):
            raise ValueError(f"unknown policy: {policy!r}")
        self._policy = policy
        self._normalize = normalize
        self._live: dict[str, Log] = {}              # key -> log still waiting
        self._done: dict[str, int] = {}              # key -> emitted timestamp
        self._heap: list[tuple[int, str, str]] = []  # may hold outdated items
        self._watermark: Optional[int] = None

    def _key(self, message: str) -> str:
        return message if self._normalize is None else self._normalize(message)

    def add(self, timestamp: int, message: str) -> bool:
        """Offer one log. Return True when it is now the kept log of its message."""
        if self._watermark is not None and timestamp < self._watermark:
            return False  # late: it breaks the promise made by the watermark
        key = self._key(message)
        if key in self._done:
            return False
        current = self._live.get(key)
        if current is not None:
            if self._policy == KEEP_FIRST or timestamp <= current[0]:
                return False
        self._live[key] = (timestamp, message)
        heapq.heappush(self._heap, (timestamp, message, key))
        self._compact()
        return True

    def get_next(self) -> Optional[Log]:
        """Return the kept log with the smallest timestamp, or None.

        The log stays in the stream.
        """
        while self._heap:
            timestamp, message, key = self._heap[0]
            if self._live.get(key) == (timestamp, message):
                return timestamp, message
            heapq.heappop(self._heap)  # outdated: replaced or removed
        return None

    def pop_next(self) -> Optional[Log]:
        """Like get_next, but also emit the log and remember its message."""
        log = self.get_next()
        if log is None:
            return None
        _, _, key = heapq.heappop(self._heap)
        del self._live[key]
        self._done[key] = log[0]
        self._compact()  # fewer live logs can leave outdated items in the majority
        return log

    def remove(self, message: str) -> bool:
        """Drop a waiting log. Return False when this message has none."""
        if self._live.pop(self._key(message), None) is None:
            return False
        self._compact()
        return True

    def drain(self, watermark: int, duplicate_span: int = 0) -> list[Log]:
        """Emit, in order, every log whose place in the output is settled.

        watermark: every later log has a timestamp of at least this value.
        duplicate_span: largest timestamp gap between two logs of one message.
        A waiting log is settled when timestamp + duplicate_span < watermark.
        Raise ValueError if the watermark moves backward or the span is negative.
        """
        if duplicate_span < 0:
            raise ValueError("duplicate_span must not be negative")
        if self._watermark is not None and watermark < self._watermark:
            raise ValueError("watermark must not move backward")
        self._watermark = watermark
        released: list[Log] = []
        while True:
            log = self.get_next()
            if log is None or log[0] + duplicate_span >= watermark:
                return released
            released.append(self.pop_next())

    def expire(self, cutoff: int) -> int:
        """Forget emitted messages with a timestamp below cutoff. Return the count."""
        old = [key for key, timestamp in self._done.items() if timestamp < cutoff]
        for key in old:
            del self._done[key]
        return len(old)

    def pending_count(self) -> int:
        """Return the number of logs still waiting."""
        return len(self._live)

    def stored_entries(self) -> int:
        """Return the number of internal entries held for waiting logs."""
        return len(self._heap)

    def _compact(self) -> None:
        # Rebuild once outdated items outnumber live ones (plus a small slack).
        if len(self._heap) > 2 * len(self._live) + 16:
            self._heap = [(t, m, k) for k, (t, m) in self._live.items()]
            heapq.heapify(self._heap)
