"""j042: Rate limiter per client key."""
from __future__ import annotations

import threading
from bisect import bisect_right
from collections import deque
from typing import Callable, NamedTuple, Optional, Protocol, Sequence


class RateLimitResult(NamedTuple):
    """One decision."""

    allowed: bool
    remaining: int
    retry_after: Optional[int]


def _require_int(name: str, value: object, minimum: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _require_key(key: object) -> None:
    if not isinstance(key, str) or not key:
        raise ValueError(f"the key must be a nonempty string, got {key!r}")


def _require_call(key: object, timestamp: object) -> None:
    _require_key(key)
    _require_int("timestamp", timestamp, 0)


# ---------------------------------------------------------------- parts 1 to 3

class RateLimiter:
    """Part 1: Tracks requests per key and says whether a key is under its limit."""

    # Each key owns a sorted deque of hit times. Only the newest max_requests times are
    # stored, because more of them can never change an answer.

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        _require_int("max_requests", max_requests, 0)
        _require_int("window_seconds", window_seconds, 1)
        self._limit = max_requests
        self._window = window_seconds
        self._hits: dict[str, deque[int]] = {}

    def _count(self, key: str, timestamp: int) -> int:
        """Drop the key's expired hits for good, and return how many stored hits are left."""
        times = self._hits.get(key)
        if times is None:
            return 0
        cutoff = timestamp - self._window
        while times and times[0] <= cutoff:
            times.popleft()
        if not times:
            del self._hits[key]  # an idle key must not keep an empty deque
        return len(times)

    def _record(self, key: str, timestamp: int) -> None:
        if self._limit == 0:
            return
        # Look the key up here, after the cleanup, because the cleanup may have deleted it.
        times = self._hits.get(key)
        if times is None:
            times = self._hits[key] = deque(maxlen=self._limit)
        newer: list[int] = []
        while times and times[-1] > timestamp:  # only a late hit enters this loop
            newer.append(times.pop())
        times.append(timestamp)  # a full deque drops its oldest entry by itself
        times.extend(reversed(newer))

    def hit(self, key: str, timestamp: int) -> None:
        """Record one request of this key, even when the key is over its limit."""
        _require_call(key, timestamp)
        self._count(key, timestamp)
        self._record(key, timestamp)

    def allowed(self, key: str, timestamp: int) -> bool:
        """Return True when the key has fewer than max_requests hits that still count."""
        _require_call(key, timestamp)
        return self._count(key, timestamp) < self._limit

    def check_and_hit(self, key: str, timestamp: int) -> bool:
        """Return True and record the request when it is allowed. Otherwise return False."""
        _require_call(key, timestamp)
        if self._count(key, timestamp) >= self._limit:
            return False
        self._record(key, timestamp)
        return True

    def remove_idle(self, now: int) -> int:
        """Return how many keys were removed because their newest hit no longer counts at now."""
        _require_int("now", now, 0)
        cutoff = now - self._window
        idle = [key for key, times in self._hits.items() if times[-1] <= cutoff]
        for key in idle:
            del self._hits[key]
        return len(idle)

    def tracked_keys(self) -> int:
        """Return the number of keys with stored hits."""
        return len(self._hits)


# ---------------------------------------------------------------- part 4

class ThreadSafeRateLimiter:
    """Part 4: The same answers as RateLimiter, for calls from many threads."""

    # Lock striping: a key always maps to the same shard, and each shard has one lock.
    _SHARD_COUNT = 16

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self._shards = [(threading.Lock(), RateLimiter(max_requests, window_seconds))
                        for _ in range(self._SHARD_COUNT)]

    def _shard(self, key: str) -> tuple[threading.Lock, RateLimiter]:
        _require_key(key)
        return self._shards[hash(key) % self._SHARD_COUNT]

    def hit(self, key: str, timestamp: int) -> None:
        """Record one request of this key, even when the key is over its limit."""
        lock, limiter = self._shard(key)
        with lock:
            limiter.hit(key, timestamp)

    def allowed(self, key: str, timestamp: int) -> bool:
        """Return True when the key has fewer than max_requests hits that still count."""
        lock, limiter = self._shard(key)
        with lock:
            return limiter.allowed(key, timestamp)

    def check_and_hit(self, key: str, timestamp: int) -> bool:
        """Return True and record the request when it is allowed. Otherwise return False."""
        lock, limiter = self._shard(key)
        with lock:  # the check and the record are one step for every other thread
            return limiter.check_and_hit(key, timestamp)

    def remove_idle(self, now: int) -> int:
        """Return how many keys were removed because their newest hit no longer counts at now."""
        removed = 0
        for lock, limiter in self._shards:  # one shard at a time, so most calls go on
            with lock:
                removed += limiter.remove_idle(now)
        return removed

    def tracked_keys(self) -> int:
        """Return the number of keys with stored hits."""
        total = 0
        for lock, limiter in self._shards:
            with lock:
                total += limiter.tracked_keys()
        return total


# ================================================================ practice versions
# This bank wrote everything below. One call decides and records at the same time.

class _Clock:
    """The latest timestamp seen by one limiter, over all keys. It never goes back."""

    def __init__(self) -> None:
        self._now = 0

    def advance(self, timestamp: int) -> None:
        """Validate the timestamp, then move the clock to it."""
        _require_int("timestamp", timestamp, 0)
        if timestamp < self._now:
            raise ValueError(f"timestamp {timestamp} is earlier than {self._now}")
        self._now = timestamp

    def begin(self, client_key: str, timestamp: int) -> None:
        """Start one request. The key is checked first, so an invalid call leaves the clock alone."""
        _require_key(client_key)
        self.advance(timestamp)



class OneCallRateLimiter:
    """Variant 1: At most `limit` accepted requests per key in (t - window, t]."""

    # Sliding window log: a deque of accepted timestamps for each key.

    def __init__(self, limit: int, window: int) -> None:
        self._clock = _Clock()
        _require_int("window", window, 1)
        _require_int("limit", limit, 0)
        self._window = window
        self._limit = limit
        self._accepted: dict[str, deque[int]] = {}

    def allow(self, client_key: str, timestamp: int) -> bool:
        """Return True when the request is accepted."""
        return self.check(client_key, timestamp).allowed

    def check(self, client_key: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._clock.begin(client_key, timestamp)
        if self._limit == 0:
            return RateLimitResult(False, 0, None)
        times = self._accepted.setdefault(client_key, deque())
        cutoff = timestamp - self._window
        while times and times[0] <= cutoff:  # outside (t - window, t]
            times.popleft()
        if len(times) < self._limit:
            times.append(timestamp)
            return RateLimitResult(True, self._limit - len(times), 0)
        # The key is full, so the next free slot opens when the oldest entry expires.
        return RateLimitResult(False, 0, times[0] + self._window - timestamp)

    def forget_idle(self, now: int) -> int:
        """Remove each key with nothing accepted in (now - window, now]. Return how many."""
        self._clock.advance(now)  # a later call may not go back before this moment
        cutoff = now - self._window
        # The newest entry is last, so one comparison settles each key.
        idle = [key for key, times in self._accepted.items() if times[-1] <= cutoff]
        for key in idle:
            del self._accepted[key]
        return len(idle)

    def tracked_keys(self) -> int:
        """Return the number of keys with stored state."""
        return len(self._accepted)


def decide_requests(
    limit: int, window: int, requests: Sequence[Sequence[object]]
) -> list[bool]:
    """Variant 1: Return one decision per [timestamp, client_key] pair."""
    limiter = OneCallRateLimiter(limit, window)
    decisions: list[bool] = []
    for request in requests:
        if not isinstance(request, (list, tuple)) or len(request) != 2:
            raise ValueError(f"a request must be a [timestamp, client_key] pair, got {request!r}")
        timestamp, client_key = request
        decisions.append(limiter.allow(client_key, timestamp))
    return decisions


class SelfCleaningRateLimiter:
    """Variant 2: The same decisions as OneCallRateLimiter, with no separate cleanup call."""

    # One shared expiry queue covers all keys, so every call removes stale keys.

    def __init__(self, limit: int, window: int) -> None:
        self._clock = _Clock()
        _require_int("window", window, 1)
        _require_int("limit", limit, 0)
        self._window = window
        self._limit = limit
        self._accepted: dict[str, deque[int]] = {}
        self._expiry: deque[tuple[int, str]] = deque()  # all acceptances, oldest first

    def allow(self, client_key: str, timestamp: int) -> bool:
        """Return True when the request is accepted."""
        return self.check(client_key, timestamp).allowed

    def check(self, client_key: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._clock.begin(client_key, timestamp)
        cutoff = timestamp - self._window
        while self._expiry and self._expiry[0][0] <= cutoff:
            _, stale_key = self._expiry.popleft()
            times = self._accepted[stale_key]
            times.popleft()  # the shared order and the key's own order agree
            if not times:
                del self._accepted[stale_key]
        if self._limit == 0:
            return RateLimitResult(False, 0, None)
        times = self._accepted.setdefault(client_key, deque())
        if len(times) < self._limit:
            times.append(timestamp)
            self._expiry.append((timestamp, client_key))
            return RateLimitResult(True, self._limit - len(times), 0)
        return RateLimitResult(False, 0, times[0] + self._window - timestamp)

    def tracked_keys(self) -> int:
        """Return the number of keys with stored state."""
        return len(self._accepted)


class LateRateLimiter:
    """Variant 3: Judges late requests by their own timestamps, up to `max_delay` behind the latest one."""

    # One sorted list of accepted timestamps per key.

    def __init__(self, limit: int, window: int, max_delay: int) -> None:
        _require_int("window", window, 1)
        _require_int("limit", limit, 0)
        _require_int("max_delay", max_delay, 0)
        self._window = window
        self._limit = limit
        self._max_delay = max_delay
        self._latest = 0  # the largest timestamp seen, over all keys
        self._accepted: dict[str, list[int]] = {}

    def _cutoff(self) -> int:
        # A future request has t >= latest - max_delay. An acceptance at or before this
        # cutoff is at least one window older than that, so it can never matter again.
        return self._latest - self._max_delay - self._window

    def _fits(self, times: list[int], place: int, timestamp: int) -> bool:
        """Would every group of limit + 1 neighbors still span at least one window?"""
        # Read the list as if timestamp already sat at index `place`.
        def at(i: int) -> int:
            if i == place:
                return timestamp
            return times[i] if i < place else times[i - 1]

        first = max(0, place - self._limit)
        last = min(place, len(times) - self._limit)
        return all(at(i + self._limit) - at(i) >= self._window for i in range(first, last + 1))

    def allow(self, client_key: str, timestamp: int) -> bool:
        """Return True when the request is accepted, and False when it is denied."""
        _require_key(client_key)
        _require_int("timestamp", timestamp, 0)
        self._latest = max(self._latest, timestamp)
        if timestamp < self._latest - self._max_delay or self._limit == 0:
            return False
        times = self._accepted.setdefault(client_key, [])
        del times[:bisect_right(times, self._cutoff())]
        place = bisect_right(times, timestamp)
        if not self._fits(times, place, timestamp):
            return False
        times.insert(place, timestamp)
        return True

    def forget_idle(self, now: int) -> int:
        """Remove each key whose state can never affect a later decision. Return how many."""
        _require_int("now", now, 0)
        self._latest = max(self._latest, now)
        cutoff = self._cutoff()
        idle = [key for key, times in self._accepted.items() if times[-1] <= cutoff]
        for key in idle:
            del self._accepted[key]
        return len(idle)

    def tracked_keys(self) -> int:
        """Return the number of keys with stored state."""
        return len(self._accepted)


class ArrivalOrderRateLimiter:
    """Variant 3: Treats a late request as if it were made at the latest timestamp seen so far."""

    def __init__(self, limit: int, window: int) -> None:
        self._limiter = OneCallRateLimiter(limit, window)
        self._latest = 0

    def allow(self, client_key: str, timestamp: int) -> bool:
        """Return True when the request is accepted, and False when it is denied."""
        _require_key(client_key)
        _require_int("timestamp", timestamp, 0)
        self._latest = max(self._latest, timestamp)
        return self._limiter.allow(client_key, self._latest)


class BurstRateLimiter:
    """Variant 4: A set burst per key with a steady refill."""

    # Token bucket. Credit is counted in units of 1 / interval of a token.

    def __init__(self, capacity: int, interval: int) -> None:
        self._clock = _Clock()
        _require_int("capacity", capacity, 1)
        _require_int("interval", interval, 1)
        self._interval = interval
        self._full = capacity * interval
        self._state: dict[str, tuple[int, int]] = {}  # key -> (credit, last update)

    def allow(self, client_key: str, timestamp: int) -> bool:
        """Return True when the request is accepted."""
        return self.check(client_key, timestamp).allowed

    def check(self, client_key: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._clock.begin(client_key, timestamp)
        credit, last = self._state.get(client_key, (self._full, timestamp))
        credit = min(self._full, credit + timestamp - last)
        if credit < self._interval:
            # Nothing is stored, because the next call recomputes the same refill.
            return RateLimitResult(False, 0, self._interval - credit)
        credit -= self._interval
        self._state[client_key] = (credit, timestamp)
        return RateLimitResult(True, credit // self._interval, 0)


class CalendarRateLimiter:
    """Variant 5: At most `limit` accepted requests per key in each aligned block."""

    # Fixed window counter: one block number and one count per key.

    def __init__(self, limit: int, window: int) -> None:
        self._clock = _Clock()
        _require_int("window", window, 1)
        _require_int("limit", limit, 0)
        self._window = window
        self._limit = limit
        self._counts: dict[str, tuple[int, int]] = {}  # key -> (block, accepted in it)

    def allow(self, client_key: str, timestamp: int) -> bool:
        """Return True when the request is accepted."""
        return self.check(client_key, timestamp).allowed

    def check(self, client_key: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._clock.begin(client_key, timestamp)
        if self._limit == 0:
            return RateLimitResult(False, 0, None)
        block = timestamp // self._window
        stored_block, count = self._counts.get(client_key, (block, 0))
        if stored_block != block:
            count = 0
        if count < self._limit:
            self._counts[client_key] = (block, count + 1)
            return RateLimitResult(True, self._limit - count - 1, 0)
        return RateLimitResult(False, 0, (block + 1) * self._window - timestamp)


class MultiRuleRateLimiter:
    """Variant 6: A request must satisfy every (limit, window) rule at once."""

    # One log per rule. All logs of a key receive the same accepted timestamps.

    def __init__(self, rules: Sequence[tuple[int, int]]) -> None:
        self._clock = _Clock()
        if not isinstance(rules, (list, tuple)) or not rules:
            raise ValueError("rules must be a nonempty list of (limit, window) pairs")
        for rule in rules:
            if not isinstance(rule, (list, tuple)) or len(rule) != 2:
                raise ValueError(f"a rule must be a (limit, window) pair, got {rule!r}")
            _require_int("limit", rule[0], 0)
            _require_int("window", rule[1], 1)
        self._rules = [(limit, window) for limit, window in rules]
        self._blocked = any(limit == 0 for limit, _ in self._rules)
        self._accepted: dict[str, list[deque[int]]] = {}

    def allow(self, client_key: str, timestamp: int) -> bool:
        """Return True when the request is accepted."""
        return self.check(client_key, timestamp).allowed

    def check(self, client_key: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._clock.begin(client_key, timestamp)
        if self._blocked:
            return RateLimitResult(False, 0, None)
        logs = self._accepted.setdefault(client_key, [deque() for _ in self._rules])
        wait = 0
        for (limit, window), times in zip(self._rules, logs):
            while times and times[0] <= timestamp - window:
                times.popleft()
            if len(times) >= limit:
                wait = max(wait, times[0] + window - timestamp)
        if wait > 0:
            return RateLimitResult(False, 0, wait)  # no rule is charged
        for times in logs:
            times.append(timestamp)
        spare = min(limit - len(times) for (limit, _), times in zip(self._rules, logs))
        return RateLimitResult(True, spare, 0)


class Limiter(Protocol):
    """Any class that has the check method."""

    def check(self, client_key: str, timestamp: int) -> RateLimitResult: ...


class RequestGate:
    """Variant 7: Serves many threads with any limiting rule."""

    # Lock striping: each shard owns one lock and one limiter.
    _SHARD_COUNT = 16

    def __init__(self, make_limiter: Callable[[], Limiter], clock: Callable[[], int]) -> None:
        self._clock = clock
        self._shards = [(threading.Lock(), make_limiter()) for _ in range(self._SHARD_COUNT)]

    def check(self, client_key: str) -> RateLimitResult:
        """Return the full decision for one request made now."""
        _require_key(client_key)
        lock, limiter = self._shards[hash(client_key) % len(self._shards)]
        with lock:
            # The clock is read inside the lock, so a shard sees time in order.
            return limiter.check(client_key, self._clock())

    def allow(self, client_key: str) -> bool:
        """Return True when the request is accepted."""
        return self.check(client_key).allowed
