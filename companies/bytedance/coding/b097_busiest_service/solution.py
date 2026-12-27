"""b097: busiest service in a rolling time window.

The window that ends at time ``now`` is (now - window, now]. An event exactly
at ``now`` counts, and an event exactly ``window`` old does not.
"""

from __future__ import annotations

import heapq
from collections import deque
from typing import Iterable, Optional, Sequence

Event = tuple[int, str]        # (timestamp, service)
Answer = Optional[tuple[str, int]]  # (service, count), or None when empty


def _check_int(value: object, label: str) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer, got {value!r}")


def _check_positive(value: object, label: str) -> None:
    _check_int(value, label)
    if value < 1:  # type: ignore[operator]
        raise ValueError(f"{label} must be at least 1, got {value!r}")


def _check_event(timestamp: object, service: object) -> None:
    _check_int(timestamp, "timestamp")
    if not isinstance(service, str) or not service:
        raise ValueError(f"service must be a non-empty string, got {service!r}")


class _HeapCounts:
    """Counts per service, with the best one found through a lazy heap.

    Invariant: a service with count c has an entry for each of 1, 2, ..., c.
    An entry (level, name) is stale when level is above the current count.
    Entries are pushed only when a count rises, so ``remove`` never pushes.
    """

    def __init__(self) -> None:
        self.by_service: dict[str, int] = {}
        self._total = 0
        self._heap: list[tuple[int, str]] = []  # (-level, service)

    def add(self, service: str) -> None:
        level = self.by_service.get(service, 0) + 1
        self.by_service[service] = level
        self._total += 1
        heapq.heappush(self._heap, (-level, service))

    def remove(self, service: str) -> None:
        level = self.by_service[service] - 1
        if level:
            self.by_service[service] = level
        else:
            del self.by_service[service]
        self._total -= 1
        # Without this step, a stream with no queries would grow the heap
        # forever. The live entries number exactly self._total.
        if len(self._heap) > 2 * self._total + 16:
            self._heap = [
                (-lvl, name)
                for name, count in self.by_service.items()
                for lvl in range(1, count + 1)
            ]
            heapq.heapify(self._heap)

    def best(self) -> Answer:
        while self._heap:
            negative_level, service = self._heap[0]
            if -negative_level <= self.by_service.get(service, 0):
                return service, -negative_level
            heapq.heappop(self._heap)  # stale
        return None


class _BucketCounts:
    """Counts per service, with an O(1) best when any tied winner is fine.

    ``_buckets[c]`` lists the services whose count is c. A service sits in one
    bucket, and ``_place`` holds its index there, so removal is one swap.
    """

    def __init__(self) -> None:
        self.by_service: dict[str, int] = {}
        self._buckets: dict[int, list[str]] = {}
        self._place: dict[str, int] = {}
        self._highest = 0

    def _leave(self, service: str, count: int) -> None:
        bucket = self._buckets[count]
        index = self._place.pop(service)
        last = bucket.pop()
        if last != service:
            bucket[index] = last
            self._place[last] = index
        if not bucket:
            del self._buckets[count]

    def _enter(self, service: str, count: int) -> None:
        bucket = self._buckets.setdefault(count, [])
        self._place[service] = len(bucket)
        bucket.append(service)
        self.by_service[service] = count

    def add(self, service: str) -> None:
        count = self.by_service.get(service, 0)
        if count:
            self._leave(service, count)
        self._enter(service, count + 1)
        self._highest = max(self._highest, count + 1)

    def remove(self, service: str) -> None:
        count = self.by_service.pop(service)
        self._leave(service, count)
        if count > 1:
            self._enter(service, count - 1)
        # If the top bucket emptied, this service now leads with count - 1.
        if count == self._highest and count not in self._buckets:
            self._highest = count - 1

    def best(self) -> Answer:
        if not self._highest:
            return None
        return self._buckets[self._highest][-1], self._highest


class BusiestServiceTracker:
    """Base problem: events arrive in time order, ties go to the first name."""

    _counts_type: type = _HeapCounts

    def __init__(self, window: int) -> None:
        _check_positive(window, "window")
        self._window = window
        self._clock: Optional[int] = None      # latest time seen in any call
        self._events: deque[Event] = deque()   # oldest event on the left
        self._counts = self._counts_type()

    def _advance(self, now: int) -> None:
        """Move the clock to now and forget the events that left the window."""
        if self._clock is not None and now < self._clock:
            raise ValueError(f"time moved backward from {self._clock} to {now}")
        self._clock = now
        while self._events and self._events[0][0] <= now - self._window:
            _, service = self._events.popleft()
            self._counts.remove(service)

    def record(self, timestamp: int, service: str) -> None:
        _check_event(timestamp, service)
        self._advance(timestamp)
        self._events.append((timestamp, service))
        self._counts.add(service)

    def busiest(self, now: int) -> Answer:
        _check_int(now, "now")
        self._advance(now)
        return self._counts.best()

    def top_k(self, now: int, k: int) -> list[tuple[str, int]]:
        """Variant 2: scan the active services with a heap of size k."""
        _check_int(now, "now")
        _check_positive(k, "k")
        self._advance(now)
        return heapq.nsmallest(
            k, self._counts.by_service.items(), key=lambda item: (-item[1], item[0])
        )


class AnyTieTracker(BusiestServiceTracker):
    """Variant 1: O(1) amortized calls, and any tied winner may be returned."""

    _counts_type = _BucketCounts


class LateEventTracker:
    """Variant 3: events may arrive late, so expiry order needs a heap."""

    def __init__(self, window: int) -> None:
        _check_positive(window, "window")
        self._window = window
        self._clock: Optional[int] = None
        self._events: list[Event] = []  # min-heap by timestamp
        self._counts = _HeapCounts()

    def _advance(self, now: int) -> None:
        self._clock = now
        while self._events and self._events[0][0] <= now - self._window:
            _, service = heapq.heappop(self._events)
            self._counts.remove(service)

    def record(self, timestamp: int, service: str) -> bool:
        """Return True if the event was counted, or False if it was too late."""
        _check_event(timestamp, service)
        if self._clock is None or timestamp > self._clock:
            self._advance(timestamp)
        elif timestamp <= self._clock - self._window:
            return False
        heapq.heappush(self._events, (timestamp, service))
        self._counts.add(service)
        return True

    def busiest(self, now: int) -> Answer:
        _check_int(now, "now")
        if self._clock is not None and now < self._clock:
            raise ValueError(f"time moved backward from {self._clock} to {now}")
        self._advance(now)
        return self._counts.best()


def _sorted_events(events: Iterable[Event]) -> list[Event]:
    checked = []
    for timestamp, service in events:
        _check_event(timestamp, service)
        checked.append((timestamp, service))
    checked.sort(key=lambda event: event[0])
    return checked


def busiest_at(
    events: Iterable[Event], window: int, query_times: Sequence[int]
) -> list[Answer]:
    """Variant 4: answer all queries on a finished log with one sweep."""
    tracker = BusiestServiceTracker(window)
    for query in query_times:
        _check_int(query, "query time")
    ordered = _sorted_events(events)
    answers: list[Answer] = [None] * len(query_times)
    next_event = 0
    for index in sorted(range(len(query_times)), key=lambda i: query_times[i]):
        now = query_times[index]
        while next_event < len(ordered) and ordered[next_event][0] <= now:
            tracker.record(*ordered[next_event])
            next_event += 1
        answers[index] = tracker.busiest(now)
    return answers


def peak_window(
    events: Iterable[Event], window: int
) -> Optional[tuple[str, int, int]]:
    """Variant 5: the highest count that any service reaches in any window.

    A best window can end at an event of its own service, so it is enough to
    check the window that ends at each event.
    """
    _check_positive(window, "window")
    recent: dict[str, deque[int]] = {}
    best: Optional[tuple[int, str, int]] = None  # (-count, service, end)
    for timestamp, service in _sorted_events(events):
        times = recent.setdefault(service, deque())
        times.append(timestamp)
        while times[0] <= timestamp - window:
            times.popleft()
        candidate = (-len(times), service, timestamp)
        if best is None or candidate < best:
            best = candidate
    if best is None:
        return None
    return best[1], -best[0], best[2]
