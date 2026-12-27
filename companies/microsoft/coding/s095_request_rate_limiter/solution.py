"""s095: Rate limiter over a moving time window."""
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


def _require_int(name: str, value: object, minimum: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _require_user(user_id: object) -> None:
    if not isinstance(user_id, str) or not user_id:
        raise ValueError(f"user_id must be a nonempty string, got {user_id!r}")


class Limiter:
    """The interface that every limiting rule shares."""

    def __init__(self) -> None:
        self._now = 0  # the latest timestamp seen, over all users

    def _advance(self, timestamp: int) -> None:
        """Validate the timestamp, then move the limiter's clock to it."""
        _require_int("timestamp", timestamp, 0)
        if timestamp < self._now:
            raise ValueError(f"timestamp {timestamp} is earlier than {self._now}")
        self._now = timestamp

    def _begin(self, user_id: str, timestamp: int) -> None:
        # The user is checked first, so an invalid call leaves the clock alone.
        _require_user(user_id)
        self._advance(timestamp)

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        raise NotImplementedError

    def allow(self, user_id: str, timestamp: int) -> bool:
        """Return True when the request is accepted."""
        return self.check(user_id, timestamp).allowed


# ---------------------------------------------------------------- base problem

class RateLimiter(Limiter):
    """Base problem. At most `limit` accepted requests per user in (t - window, t]."""

    # Sliding window log: a deque of accepted timestamps for each user.

    def __init__(self, window: int, limit: int) -> None:
        super().__init__()
        _require_int("window", window, 1)
        _require_int("limit", limit, 0)
        self._window = window
        self._limit = limit
        self._accepted: dict[str, deque[int]] = {}

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._begin(user_id, timestamp)
        if self._limit == 0:
            return RateLimitResult(False, 0, None)
        times = self._accepted.setdefault(user_id, deque())
        cutoff = timestamp - self._window
        while times and times[0] <= cutoff:  # outside (t - window, t]
            times.popleft()
        if len(times) < self._limit:
            times.append(timestamp)
            return RateLimitResult(True, self._limit - len(times), 0)
        # The user is full, so the next free slot opens when the oldest entry expires.
        return RateLimitResult(False, 0, times[0] + self._window - timestamp)

    def forget_idle(self, now: int) -> int:
        """Return the number of users whose state was removed."""
        self._advance(now)  # a later call may not go back before this moment
        cutoff = now - self._window
        # The newest entry is last, so one comparison settles each user.
        idle = [user for user, times in self._accepted.items() if times[-1] <= cutoff]
        for user in idle:
            del self._accepted[user]
        return len(idle)

    def tracked_users(self) -> int:
        """Return the number of users with stored state."""
        return len(self._accepted)


def decide_requests(
    window: int, limit: int, requests: Sequence[Sequence[object]]
) -> list[bool]:
    """Return one decision per [timestamp, user_id] pair."""
    limiter = RateLimiter(window, limit)
    decisions: list[bool] = []
    for request in requests:
        if not isinstance(request, (list, tuple)) or len(request) != 2:
            raise ValueError(f"a request must be a [timestamp, user_id] pair, got {request!r}")
        timestamp, user_id = request
        decisions.append(limiter.allow(user_id, timestamp))
    return decisions


def solve_json(text: str) -> str:
    """Return the decisions as a JSON array of booleans."""
    data = json.loads(text)
    return json.dumps(
        decide_requests(data["window"], data["limit"], data["requests"]),
        separators=(",", ":"),
    )


# ---------------------------------------------------------------- follow-ups on the container

class ReplacementRateLimiter:
    """Follow-up 1. The same decisions as RateLimiter."""

    # A circular array holds the last `limit` accepted timestamps of each user.

    def __init__(self, window: int, limit: int) -> None:
        self._base = Limiter()
        _require_int("window", window, 1)
        _require_int("limit", limit, 0)
        self._window = window
        self._limit = limit
        self._slots: dict[str, list[int]] = {}
        self._oldest: dict[str, int] = {}  # index of the oldest slot once the array is full

    def allow(self, user_id: str, timestamp: int) -> bool:
        """Return True when the request is accepted."""
        self._base._begin(user_id, timestamp)
        if self._limit == 0:
            return False
        slots = self._slots.setdefault(user_id, [])
        if len(slots) < self._limit:  # fewer than `limit` acceptances so far
            slots.append(timestamp)
            return True
        i = self._oldest.get(user_id, 0)
        # The user is full exactly when the limit-th most recent acceptance still counts.
        if slots[i] > timestamp - self._window:
            return False
        slots[i] = timestamp
        self._oldest[user_id] = (i + 1) % self._limit
        return True


class SelfCleaningRateLimiter(Limiter):
    """Follow-up 2. The same decisions as RateLimiter, with no cleanup call."""

    # One shared expiry queue covers all users, so every call removes stale users.

    def __init__(self, window: int, limit: int) -> None:
        super().__init__()
        _require_int("window", window, 1)
        _require_int("limit", limit, 0)
        self._window = window
        self._limit = limit
        self._accepted: dict[str, deque[int]] = {}
        self._expiry: deque[tuple[int, str]] = deque()  # all acceptances, oldest first

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._begin(user_id, timestamp)
        cutoff = timestamp - self._window
        while self._expiry and self._expiry[0][0] <= cutoff:
            _, stale_user = self._expiry.popleft()
            times = self._accepted[stale_user]
            times.popleft()  # the shared order and the user's own order agree
            if not times:
                del self._accepted[stale_user]
        if self._limit == 0:
            return RateLimitResult(False, 0, None)
        times = self._accepted.setdefault(user_id, deque())
        if len(times) < self._limit:
            times.append(timestamp)
            self._expiry.append((timestamp, user_id))
            return RateLimitResult(True, self._limit - len(times), 0)
        return RateLimitResult(False, 0, times[0] + self._window - timestamp)

    def tracked_users(self) -> int:
        """Return the number of users with stored state."""
        return len(self._accepted)


# ---------------------------------------------------------------- other limiting rules

class CalendarRateLimiter(Limiter):
    """Variant 1. At most `limit` accepted requests per user in each aligned block."""

    # Fixed window counter: one block number and one count per user.

    def __init__(self, window: int, limit: int) -> None:
        super().__init__()
        _require_int("window", window, 1)
        _require_int("limit", limit, 0)
        self._window = window
        self._limit = limit
        self._counts: dict[str, tuple[int, int]] = {}  # user -> (block, accepted in it)

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._begin(user_id, timestamp)
        if self._limit == 0:
            return RateLimitResult(False, 0, None)
        block = timestamp // self._window
        stored_block, count = self._counts.get(user_id, (block, 0))
        if stored_block != block:
            count = 0
        if count < self._limit:
            self._counts[user_id] = (block, count + 1)
            return RateLimitResult(True, self._limit - count - 1, 0)
        return RateLimitResult(False, 0, (block + 1) * self._window - timestamp)


class EstimatingRateLimiter(Limiter):
    """Variant 2. The weighted estimate from question.md decides each request."""

    # Sliding window counter, in exact integer arithmetic.

    def __init__(self, window: int, limit: int) -> None:
        super().__init__()
        _require_int("window", window, 1)
        _require_int("limit", limit, 0)
        self._window = window
        self._limit = limit
        self._counts: dict[str, tuple[int, int, int]] = {}  # (block, previous, current)

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._begin(user_id, timestamp)
        if self._limit == 0:
            return RateLimitResult(False, 0, None)
        block, elapsed = divmod(timestamp, self._window)
        stored, previous, current = self._counts.get(user_id, (block, 0, 0))
        if stored == block - 1:
            previous, current = current, 0
        elif stored < block - 1:
            previous, current = 0, 0
        # Both sides of "estimate + 1 <= limit" are multiplied by window to avoid floats.
        used = previous * (self._window - elapsed) + current * self._window
        spare = (self._limit * self._window - used) // self._window
        if spare >= 1:
            self._counts[user_id] = (block, previous, current + 1)
            return RateLimitResult(True, spare - 1, 0)
        ready = self._ready_time(block * self._window, previous, current)
        return RateLimitResult(False, 0, ready - timestamp)

    def _ready_time(self, start: int, previous: int, current: int) -> int:
        """Earliest moment from `start` on when a request fits, with no other traffic."""
        window = self._window
        for prev, cur, begin in ((previous, current, start), (current, 0, start + window)):
            room = (self._limit - cur - 1) * window
            if room < 0:
                continue  # the current count alone fills the limit
            elapsed = max(0, window - room // prev) if prev else 0
            if elapsed < window:
                return begin + elapsed
        return start + 2 * window  # both counts have left by then


class BurstRateLimiter(Limiter):
    """Variant 3. A set burst per user with a steady refill."""

    # Token bucket. Credit is counted in units of 1 / interval of a token.

    def __init__(self, capacity: int, interval: int) -> None:
        super().__init__()
        _require_int("capacity", capacity, 1)
        _require_int("interval", interval, 1)
        self._interval = interval
        self._full = capacity * interval
        self._state: dict[str, tuple[int, int]] = {}  # user -> (credit, last update)

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._begin(user_id, timestamp)
        credit, last = self._state.get(user_id, (self._full, timestamp))
        credit = min(self._full, credit + timestamp - last)
        if credit < self._interval:
            # Nothing is stored, because the next call recomputes the same refill.
            return RateLimitResult(False, 0, self._interval - credit)
        credit -= self._interval
        self._state[user_id] = (credit, timestamp)
        return RateLimitResult(True, credit // self._interval, 0)


class CompactBurstRateLimiter(Limiter):
    """Variant 4. The same decisions as BurstRateLimiter."""

    # GCRA: one theoretical arrival time (TAT) per user.

    def __init__(self, capacity: int, interval: int) -> None:
        super().__init__()
        _require_int("capacity", capacity, 1)
        _require_int("interval", interval, 1)
        self._interval = interval
        self._tolerance = capacity * interval
        self._tat: dict[str, int] = {}

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._begin(user_id, timestamp)
        new_tat = max(timestamp, self._tat.get(user_id, 0)) + self._interval
        slack = self._tolerance - (new_tat - timestamp)
        if slack < 0:
            return RateLimitResult(False, 0, -slack)
        self._tat[user_id] = new_tat  # stored only on acceptance
        return RateLimitResult(True, slack // self._interval, 0)


class PacedScheduler:
    """Variant 5. Starts for one user are at least `interval` apart."""

    # Leaky bucket used as a queue: requests leave at a steady rate.

    def __init__(self, interval: int, max_wait: int) -> None:
        self._base = Limiter()
        _require_int("interval", interval, 1)
        _require_int("max_wait", max_wait, 0)
        self._interval = interval
        self._max_wait = max_wait
        self._next_free: dict[str, int] = {}

    def schedule(self, user_id: str, timestamp: int) -> Optional[int]:
        """Return the start moment of the request, or None when it is denied."""
        self._base._begin(user_id, timestamp)
        start = max(timestamp, self._next_free.get(user_id, 0))
        if start - timestamp > self._max_wait:
            return None
        self._next_free[user_id] = start + self._interval
        return start


# ---------------------------------------------------------------- single-node design

class RequestGate:
    """Variant 6. Serves many threads with any limiting rule."""

    # Lock striping: each shard owns one lock and one limiter.
    _SHARD_COUNT = 16

    def __init__(self, make_limiter: Callable[[], Limiter], clock: Callable[[], int]) -> None:
        self._clock = clock
        self._shards = [(threading.Lock(), make_limiter()) for _ in range(self._SHARD_COUNT)]

    def check(self, user_id: str) -> RateLimitResult:
        """Return the full decision for one request made now."""
        _require_user(user_id)
        lock, limiter = self._shards[hash(user_id) % len(self._shards)]
        with lock:
            # The clock is read inside the lock, so a shard sees time in order.
            return limiter.check(user_id, self._clock())

    def allow(self, user_id: str) -> bool:
        """Return True when the request is accepted."""
        return self.check(user_id).allowed
