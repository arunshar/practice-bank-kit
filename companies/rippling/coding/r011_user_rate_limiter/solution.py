"""r011: Rate limiter with a separate limit for each user."""
from __future__ import annotations

import sys
import threading
from collections import deque
from typing import Callable, Mapping, NamedTuple, Optional, Sequence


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
        """Return True when the request is allowed."""
        return self.check(user_id, timestamp).allowed


# ---------------------------------------------------------------- base problem

class RateLimiter(Limiter):
    """Base problem. At most `limit` allowed requests per user in [t - window + 1, t]."""

    # Sliding window log: a deque of accepted timestamps for each user.

    def __init__(self, limit: int, window: int) -> None:
        super().__init__()
        _require_int("limit", limit, 0)
        _require_int("window", window, 1)
        self._limit = limit
        self._window = window
        self._accepted: dict[str, deque[int]] = {}

    def _limit_for(self, user_id: str) -> int:
        # Variant 1 overrides this one method.
        return self._limit

    def check(self, user_id: str, timestamp: int) -> RateLimitResult:
        """Return the full decision for one request."""
        self._begin(user_id, timestamp)
        limit = self._limit_for(user_id)
        if limit == 0:
            return RateLimitResult(False, 0, None)
        times = self._accepted.setdefault(user_id, deque())
        start = timestamp - self._window + 1  # the earliest timestamp that still counts
        while times and times[0] < start:
            times.popleft()
        if len(times) < limit:
            times.append(timestamp)
            return RateLimitResult(True, limit - len(times), 0)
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
    limit: int, window: int, requests: Sequence[Sequence[object]]
) -> list[bool]:
    """Return one decision per [timestamp, user_id] pair."""
    limiter = RateLimiter(limit, window)
    decisions: list[bool] = []
    for request in requests:
        if not isinstance(request, (list, tuple)) or len(request) != 2:
            raise ValueError(f"a request must be a [timestamp, user_id] pair, got {request!r}")
        timestamp, user_id = request
        decisions.append(limiter.allow(user_id, timestamp))
    return decisions


_DIGITS = frozenset("0123456789")


def _parse_int(text: str) -> int:
    # int() would also accept "+5", "1_000" and digits of other scripts.
    if not text or not _DIGITS.issuperset(text):
        raise ValueError(f"expected a nonnegative integer, got {text!r}")
    return int(text)


def solve_text(text: str) -> str:
    """Return one line per request, `true` or `false`, for the input text of question.md."""
    # split("\n") is safer than splitlines(), which also breaks at rare Unicode separators.
    lines = text.rstrip().split("\n")
    header = lines[0].split()
    if len(header) != 3:
        raise ValueError("the first line must be: limit window q")
    limit, window, count = map(_parse_int, header)
    if count != len(lines) - 1:
        raise ValueError(f"expected {count} request lines, got {len(lines) - 1}")
    requests: list[tuple[int, str]] = []
    for line in lines[1:]:
        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            raise ValueError(f"a request line must be: timestamp user_id, got {line!r}")
        requests.append((_parse_int(parts[0]), parts[1].rstrip()))
    return "\n".join("true" if ok else "false" for ok in decide_requests(limit, window, requests))


# ---------------------------------------------------------------- a limit per user

class CustomLimitRateLimiter(RateLimiter):
    """Variant 1. `limits` maps a user to a limit, and other users get `default_limit`."""

    def __init__(self, default_limit: int, window: int, limits: Mapping[str, int]) -> None:
        super().__init__(default_limit, window)
        for user_id, limit in limits.items():
            _require_user(user_id)
            _require_int("limit", limit, 0)
        self._limits = dict(limits)  # a copy, so later edits by the caller have no effect

    def _limit_for(self, user_id: str) -> int:
        return self._limits.get(user_id, self._limit)


# ---------------------------------------------------------------- follow-ups on the container

class ReplacementRateLimiter:
    """Follow-up 2. The same decisions as RateLimiter."""

    # A circular array holds the last `limit` accepted timestamps of each user.

    def __init__(self, limit: int, window: int) -> None:
        self._base = Limiter()
        _require_int("limit", limit, 0)
        _require_int("window", window, 1)
        self._limit = limit
        self._window = window
        self._slots: dict[str, list[int]] = {}
        self._oldest: dict[str, int] = {}  # index of the oldest slot once the array is full

    def allow(self, user_id: str, timestamp: int) -> bool:
        """Return True when the request is allowed."""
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
    """Follow-up 1. The same decisions as RateLimiter, with no cleanup call."""

    # One shared expiry queue covers all users, so every call removes stale users.

    def __init__(self, limit: int, window: int) -> None:
        super().__init__()
        _require_int("limit", limit, 0)
        _require_int("window", window, 1)
        self._limit = limit
        self._window = window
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
    """Variant 2. At most `limit` allowed requests per user in each aligned block."""

    # Fixed window counter: one block number and one count per user.

    def __init__(self, limit: int, window: int) -> None:
        super().__init__()
        _require_int("limit", limit, 0)
        _require_int("window", window, 1)
        self._limit = limit
        self._window = window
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
    """Variant 3. The weighted estimate from question.md decides each request."""

    # Sliding window counter, in exact integer arithmetic.

    def __init__(self, limit: int, window: int) -> None:
        super().__init__()
        _require_int("limit", limit, 0)
        _require_int("window", window, 1)
        self._limit = limit
        self._window = window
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
    """Variant 4. A set burst per user with a steady refill."""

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
    """Variant 5. The same decisions as BurstRateLimiter."""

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
        """Return True when the request is allowed."""
        return self.check(user_id).allowed


if __name__ == "__main__":
    print(solve_text(sys.stdin.read()))
