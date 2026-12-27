"""Per-user rate limiting.

The module holds an exact sliding window limiter, several alternative limiting
rules behind one `Limiter` interface, and a thread-safe gate for a single node.
All arithmetic uses integers, so large timestamps stay exact.
"""
from __future__ import annotations

import json
import threading
from collections import deque
from typing import Callable, NamedTuple, Optional, Sequence


class RateLimitResult(NamedTuple):
    """One decision."""

    allowed: bool
    remaining: int
    retry_after: Optional[int]


DENIED_FOREVER = RateLimitResult(False, 0, None)


def _check_int(name: str, value: object, minimum: int) -> None:
    """Raise ValueError unless `value` is a real integer of at least `minimum`."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}, got {value}")


class _Timeline:
    """Validates calls and enforces timestamps that never decrease."""

    def __init__(self) -> None:
        self._latest = 0

    def advance(self, timestamp: int) -> None:
        _check_int("timestamp", timestamp, 0)
        if timestamp < self._latest:
            raise ValueError(f"timestamp {timestamp} is before {self._latest}")
        self._latest = timestamp

    def accept_call(self, user_id: str, timestamp: int) -> None:
        if not isinstance(user_id, str) or not user_id:
            raise ValueError(f"user_id must be a nonempty string, got {user_id!r}")
        self.advance(timestamp)


class Limiter:
    """Common interface of every limiting rule."""

    def __init__(self) -> None:
        self._timeline = _Timeline()

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        raise NotImplementedError

    def allow(self, user_id: str, timestamp: int) -> bool:
        """Return True when the request is accepted."""
        return self.check(user_id, timestamp).allowed


class _WindowLimiter(Limiter):
    """Shared settings of the rules that take a window and a limit."""

    def __init__(self, window: int, limit: int) -> None:
        super().__init__()
        _check_int("window", window, 1)
        _check_int("limit", limit, 0)
        self._window = window
        self._limit = limit


class RateLimiter(_WindowLimiter):
    """Exact sliding window log with one deque of accepted timestamps per user."""

    def __init__(self, window: int, limit: int) -> None:
        super().__init__(window, limit)
        self._log: dict[str, deque[int]] = {}

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._timeline.accept_call(user_id, timestamp)
        if self._limit == 0:
            return DENIED_FOREVER
        log = self._log.setdefault(user_id, deque())
        while log and log[0] + self._window <= timestamp:
            log.popleft()
        if len(log) >= self._limit:
            return RateLimitResult(False, 0, log[0] + self._window - timestamp)
        log.append(timestamp)
        return RateLimitResult(True, self._limit - len(log), 0)

    def forget_idle(self, now: int) -> int:
        """Drop users whose requests have expired and return how many were dropped."""
        self._timeline.advance(now)
        expired = [
            user for user, log in self._log.items() if log[0] + self._window <= now
        ]
        for user in expired:
            del self._log[user]
        return len(expired)

    def tracked_users(self) -> int:
        """Return the number of users with stored state."""
        return len(self._log)


def decide_requests(
    window: int, limit: int, requests: Sequence[Sequence[object]]
) -> list[bool]:
    """Return one decision per [timestamp, user_id] pair."""
    limiter = RateLimiter(window, limit)
    decisions: list[bool] = []
    for pair in requests:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError(f"expected a [timestamp, user_id] pair, got {pair!r}")
        timestamp, user_id = pair
        decisions.append(limiter.allow(user_id, timestamp))
    return decisions


def solve_json(text: str) -> str:
    """Return the decisions as a JSON array of booleans."""
    payload = json.loads(text)
    decisions = decide_requests(payload["window"], payload["limit"], payload["requests"])
    return json.dumps(decisions, separators=(",", ":"))


class ReplacementRateLimiter:
    """The exact sliding window rule with a plain list in place of the deque."""

    def __init__(self, window: int, limit: int) -> None:
        _check_int("window", window, 1)
        _check_int("limit", limit, 0)
        self._timeline = _Timeline()
        self._window = window
        self._limit = limit
        self._recent: dict[str, list[int]] = {}

    def allow(self, user_id: str, timestamp: int) -> bool:
        """Return True when the request is accepted."""
        self._timeline.accept_call(user_id, timestamp)
        if self._limit == 0:
            return False
        cutoff = timestamp - self._window
        recent = [t for t in self._recent.get(user_id, []) if t > cutoff]
        allowed = len(recent) < self._limit
        if allowed:
            recent.append(timestamp)
        self._recent[user_id] = recent
        return allowed


class SelfCleaningRateLimiter(_WindowLimiter):
    """Exact sliding window log that removes stale users during normal calls."""

    def __init__(self, window: int, limit: int) -> None:
        super().__init__(window, limit)
        self._log: dict[str, deque[int]] = {}
        self._expiry: deque[tuple[int, str]] = deque()

    def _evict(self, timestamp: int) -> None:
        """Remove every accepted request that has left the window, for all users."""
        while self._expiry and self._expiry[0][0] <= timestamp:
            _, user = self._expiry.popleft()
            log = self._log[user]
            log.popleft()
            if not log:
                del self._log[user]

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._timeline.accept_call(user_id, timestamp)
        if self._limit == 0:
            return DENIED_FOREVER
        self._evict(timestamp)
        log = self._log.setdefault(user_id, deque())
        if len(log) >= self._limit:
            return RateLimitResult(False, 0, log[0] + self._window - timestamp)
        log.append(timestamp)
        self._expiry.append((timestamp + self._window, user_id))
        return RateLimitResult(True, self._limit - len(log), 0)

    def tracked_users(self) -> int:
        """Return the number of users with stored state."""
        return len(self._log)


class CalendarRateLimiter(_WindowLimiter):
    """Fixed window counter over the blocks [0, window), [window, 2 * window), ..."""

    def __init__(self, window: int, limit: int) -> None:
        super().__init__(window, limit)
        self._blocks: dict[str, tuple[int, int]] = {}

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._timeline.accept_call(user_id, timestamp)
        if self._limit == 0:
            return DENIED_FOREVER
        block, elapsed = divmod(timestamp, self._window)
        last_block, used = self._blocks.get(user_id, (block, 0))
        if last_block != block:
            used = 0
        if used >= self._limit:
            return RateLimitResult(False, 0, self._window - elapsed)
        self._blocks[user_id] = (block, used + 1)
        return RateLimitResult(True, self._limit - used - 1, 0)


class EstimatingRateLimiter(_WindowLimiter):
    """Sliding window counter that keeps two counts per user."""

    def __init__(self, window: int, limit: int) -> None:
        super().__init__(window, limit)
        self._counts: dict[str, tuple[int, int, int]] = {}

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._timeline.accept_call(user_id, timestamp)
        if self._limit == 0:
            return DENIED_FOREVER
        window = self._window
        block, elapsed = divmod(timestamp, window)
        last_block, previous, current = self._counts.get(user_id, (block, 0, 0))
        if last_block != block:
            previous, current = current, 0
        # The estimate is scaled by the window, which keeps the comparison exact.
        scaled = previous * (window - elapsed) + current * window
        free = (self._limit * window - scaled) // window
        if free < 1:
            wait = self._next_fit(previous, current) - elapsed
            return RateLimitResult(False, 0, wait)
        self._counts[user_id] = (block, previous, current + 1)
        return RateLimitResult(True, free - 1, 0)

    def _next_fit(self, previous: int, current: int) -> int:
        """Return the first offset from the block start at which a request fits."""
        window = self._window
        for offset, older, newer in ((0, previous, current), (window, current, 0)):
            room = (self._limit - newer - 1) * window
            if room < 0:
                continue
            if older == 0:
                return offset
            # The smallest e with older * (window - e) <= room.
            elapsed = max(0, window - room // older)
            if elapsed < window:
                return offset + elapsed
        return 2 * window


class BurstRateLimiter(Limiter):
    """Token bucket. Credit is stored in units of 1 / interval of a token."""

    def __init__(self, capacity: int, interval: int) -> None:
        super().__init__()
        _check_int("capacity", capacity, 1)
        _check_int("interval", interval, 1)
        self._interval = interval
        self._max_credit = capacity * interval
        self._buckets: dict[str, tuple[int, int]] = {}

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._timeline.accept_call(user_id, timestamp)
        credit, updated = self._buckets.get(user_id, (self._max_credit, timestamp))
        credit = min(self._max_credit, credit + (timestamp - updated))
        allowed = credit >= self._interval
        if allowed:
            credit -= self._interval
        self._buckets[user_id] = (credit, timestamp)
        if not allowed:
            return RateLimitResult(False, 0, self._interval - credit)
        return RateLimitResult(True, credit // self._interval, 0)


class CompactBurstRateLimiter(Limiter):
    """GCRA. One theoretical arrival time per user replaces the token bucket."""

    def __init__(self, capacity: int, interval: int) -> None:
        super().__init__()
        _check_int("capacity", capacity, 1)
        _check_int("interval", interval, 1)
        self._interval = interval
        self._burst = capacity * interval
        self._arrival: dict[str, int] = {}

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._timeline.accept_call(user_id, timestamp)
        arrival = max(self._arrival.get(user_id, timestamp), timestamp) + self._interval
        ahead = arrival - timestamp
        if ahead > self._burst:
            return RateLimitResult(False, 0, ahead - self._burst)
        self._arrival[user_id] = arrival
        return RateLimitResult(True, (self._burst - ahead) // self._interval, 0)


class PacedScheduler:
    """Leaky bucket used as a queue, so each user's requests start at a steady rate."""

    def __init__(self, interval: int, max_wait: int) -> None:
        _check_int("interval", interval, 1)
        _check_int("max_wait", max_wait, 0)
        self._timeline = _Timeline()
        self._interval = interval
        self._max_wait = max_wait
        self._next_start: dict[str, int] = {}

    def schedule(self, user_id: str, timestamp: int) -> Optional[int]:
        """Return the start time of the request, or None when it is denied."""
        self._timeline.accept_call(user_id, timestamp)
        start = max(timestamp, self._next_start.get(user_id, timestamp))
        if start - timestamp > self._max_wait:
            return None
        self._next_start[user_id] = start + self._interval
        return start


class RequestGate:
    """Thread-safe front of any limiting rule, with one lock per shard of users."""

    _SHARDS = 16

    def __init__(self, make_limiter: Callable[[], Limiter], clock: Callable[[], int]) -> None:
        self._clock = clock
        self._shards = [(threading.Lock(), make_limiter()) for _ in range(self._SHARDS)]

    def check(self, user_id: str) -> RateLimitResult:
        """Return the full decision for one request made now."""
        if not isinstance(user_id, str) or not user_id:
            raise ValueError(f"user_id must be a nonempty string, got {user_id!r}")
        lock, limiter = self._shards[hash(user_id) % len(self._shards)]
        with lock:
            return limiter.check(user_id, self._clock())

    def allow(self, user_id: str) -> bool:
        """Return True when the request is accepted."""
        return self.check(user_id).allowed
