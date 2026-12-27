"""u010: Per-user rate limiter with a thread-safe variant."""
from __future__ import annotations

import heapq
import math
import re
import threading
from collections import deque
from fractions import Fraction
from typing import NamedTuple, Optional, Union

Number = Union[int, float, Fraction]


# ---------------------------------------------------------------- input checks

def _require_int(name: str, value: object, minimum: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _require_number(name: str, value: object) -> None:
    """Accept a finite int, float or Fraction. The caller checks the range."""
    if isinstance(value, bool) or not isinstance(value, (int, float, Fraction)):
        raise ValueError(f"{name} must be a number, got {value!r}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value!r}")


def _require_text(name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a nonempty string, got {value!r}")


class _Timeline:
    """Checks one caller-supplied clock that never goes back."""

    def __init__(self) -> None:
        self._latest = 0

    def advance(self, timestamp: int) -> None:
        _require_int("timestamp", timestamp, 0)
        if timestamp < self._latest:
            raise ValueError(f"timestamp {timestamp} is earlier than {self._latest}")
        self._latest = timestamp


# ---------------------------------------------------------------- base problem

class RateLimiter:
    """At most `limit` accepted requests per user in (t - window, t]."""

    # Sliding window log: a deque of accepted timestamps for each user.

    def __init__(self, limit: int, window: int) -> None:
        _require_int("limit", limit, 0)
        _require_int("window", window, 1)
        self._limit = limit
        self._window = window
        self._timeline = _Timeline()
        self._accepted: dict[str, deque[int]] = {}

    def allow(self, user_id: str, timestamp: int) -> bool:
        """Return True when the request is accepted, and False when it is denied."""
        _require_text("user_id", user_id)
        self._timeline.advance(timestamp)
        times = self._accepted.setdefault(user_id, deque())
        cutoff = timestamp - self._window
        while times and times[0] <= cutoff:  # outside (t - window, t]
            times.popleft()
        if len(times) >= self._limit:
            return False  # a denied request is not stored, so it uses no quota
        times.append(timestamp)
        return True


# ---------------------------------------------------------------- variant 1: shared bucket

class TokenBucket:
    """A bucket of tokens that many threads share. It starts full at time 0."""

    def __init__(self, capacity: Number, refill_rate: Number) -> None:
        _require_number("capacity", capacity)
        _require_number("refill_rate", refill_rate)
        if capacity < 1:
            raise ValueError(f"capacity must be at least 1, got {capacity!r}")
        if refill_rate <= 0:
            raise ValueError(f"refill_rate must be positive, got {refill_rate!r}")
        self._capacity = capacity
        self._refill_rate = refill_rate
        self._tokens: Number = capacity
        self._updated: Number = 0
        self._lock = threading.Lock()

    def allow(self, now: Number, cost: int = 1) -> bool:
        """Take `cost` tokens at time `now` and return True, or take none and return False."""
        _require_number("now", now)
        if now < 0:
            raise ValueError(f"now must not be negative, got {now!r}")
        _require_int("cost", cost, 1)
        # Refill, compare and subtract form one step. Checks stay outside the lock.
        with self._lock:
            if now > self._updated:  # a late thread may bring an older time
                earned = (now - self._updated) * self._refill_rate
                self._tokens = min(self._capacity, self._tokens + earned)
                self._updated = now
            if self._tokens < cost:
                return False
            self._tokens -= cost
            return True


# ASCII digits only. A sign, "nan" and "inf" do not match.
_NUMBER = re.compile(r"([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]{1,3})?")
_INTEGER = re.compile(r"[0-9]+")


def _parse(pattern: re.Pattern[str], token: str) -> Fraction:
    if not pattern.fullmatch(token):
        raise ValueError(f"not a valid number: {token!r}")
    return Fraction(token)  # exact, so 0.1 means one tenth


def run_commands(text: str) -> str:
    """Return one line, true or false, for each ALLOW line of the judge input."""
    lines = text.strip().splitlines()
    if not lines:
        return ""
    header = lines[0].split()
    if len(header) != 2 or len(lines) < 2:
        raise ValueError("expected a line with capacity and refill_rate, then a line with m")
    bucket = TokenBucket(_parse(_NUMBER, header[0]), _parse(_NUMBER, header[1]))
    count = int(_parse(_INTEGER, lines[1].strip()))
    if len(lines) != count + 2:
        raise ValueError(f"expected {count} commands, got {len(lines) - 2}")
    out = []
    for line in lines[2:]:
        parts = line.split()
        if len(parts) != 3 or parts[0] != "ALLOW":
            raise ValueError(f"expected 'ALLOW now cost', got {line!r}")
        now, cost = _parse(_NUMBER, parts[1]), int(_parse(_INTEGER, parts[2]))
        out.append("true" if bucket.allow(now, cost) else "false")
    return "\n".join(out)


# ---------------------------------------------------------------- variant 2: one bucket per user

class UserTokenBuckets:
    """One TokenBucket per user, safe for many threads. Each bucket starts full."""

    def __init__(self, capacity: Number, refill_rate: Number) -> None:
        TokenBucket(capacity, refill_rate)  # reject bad settings now, not at the first call
        self._settings = (capacity, refill_rate)
        self._buckets: dict[str, TokenBucket] = {}
        self._map_lock = threading.Lock()  # held only while a new user is added

    def allow(self, user_id: str, now: Number, cost: int = 1) -> bool:
        """Take `cost` tokens from the user's bucket and return True, or return False."""
        _require_text("user_id", user_id)
        bucket = self._buckets.get(user_id)
        if bucket is None:
            with self._map_lock:
                # setdefault looks again, because another thread may have added the user.
                bucket = self._buckets.setdefault(user_id, TokenBucket(*self._settings))
        return bucket.allow(now, cost)  # only this user's lock from here on


# ---------------------------------------------------------------- variant 3: steady output

class LeakyBucketQueue:
    """Requests of one user start at least `interval` apart."""

    def __init__(self, interval: int, max_wait: int) -> None:
        _require_int("interval", interval, 1)
        _require_int("max_wait", max_wait, 0)
        self._interval = interval
        self._max_wait = max_wait
        self._timeline = _Timeline()
        self._next_free: dict[str, int] = {}

    def schedule(self, user_id: str, timestamp: int) -> Optional[int]:
        """Return the time at which the request starts, or None when it is denied."""
        _require_text("user_id", user_id)
        self._timeline.advance(timestamp)
        start = max(timestamp, self._next_free.get(user_id, 0))
        if start - timestamp > self._max_wait:
            return None  # a denied request takes no place in the queue
        self._next_free[user_id] = start + self._interval
        return start


# ---------------------------------------------------------------- variants 4 and 5: less state

class CalendarRateLimiter:
    """At most `limit` accepted requests per user in each aligned block of time."""

    # Fixed window counter: one block number and one count per user.

    def __init__(self, limit: int, window: int) -> None:
        _require_int("limit", limit, 0)
        _require_int("window", window, 1)
        self._limit = limit
        self._window = window
        self._timeline = _Timeline()
        self._counts: dict[str, tuple[int, int]] = {}  # user -> (block, accepted in it)

    def allow(self, user_id: str, timestamp: int) -> bool:
        """Return True when the request is accepted, and False when it is denied."""
        _require_text("user_id", user_id)
        self._timeline.advance(timestamp)
        block = timestamp // self._window
        stored, count = self._counts.get(user_id, (block, 0))
        if stored != block:
            count = 0
        if count >= self._limit:
            return False
        self._counts[user_id] = (block, count + 1)
        return True


class EstimatingRateLimiter:
    """The weighted estimate from question.md decides each request."""

    # Sliding window counter, in exact integer arithmetic.

    def __init__(self, limit: int, window: int) -> None:
        _require_int("limit", limit, 0)
        _require_int("window", window, 1)
        self._limit = limit
        self._window = window
        self._timeline = _Timeline()
        self._counts: dict[str, tuple[int, int, int]] = {}  # (block, previous, current)

    def allow(self, user_id: str, timestamp: int) -> bool:
        """Return True when the request is accepted, and False when it is denied."""
        _require_text("user_id", user_id)
        self._timeline.advance(timestamp)
        block, elapsed = divmod(timestamp, self._window)
        stored, previous, current = self._counts.get(user_id, (block, 0, 0))
        if stored == block - 1:
            previous, current = current, 0
        elif stored < block - 1:
            previous, current = 0, 0
        # Both sides of "estimate + 1 <= limit" are multiplied by window to avoid floats.
        used = previous * (self._window - elapsed) + current * self._window
        if used + self._window > self._limit * self._window:
            return False
        self._counts[user_id] = (block, previous, current + 1)
        return True


# ---------------------------------------------------------------- follow-ups 1 and 2: rules

class Rule(NamedTuple):
    """At most `limit` accepted requests in a window of length `window`."""

    limit: int
    window: int


def _require_rule(rule: object) -> None:
    if not isinstance(rule, Rule):
        raise ValueError(f"expected a Rule, got {rule!r}")
    _require_int("limit", rule.limit, 0)
    _require_int("window", rule.window, 1)


class RuleBasedLimiter:
    """Each (user, endpoint) pair has its own quota under the most specific rule."""

    # A min-heap of slot expiry times per pair. A window change can make a later
    # acceptance expire first, so a plain queue would no longer be in order.

    def __init__(self, default_rule: Rule) -> None:
        _require_rule(default_rule)
        # None stands for "any", so (None, None) holds the default rule.
        self._rules: dict[tuple[Optional[str], Optional[str]], Rule] = {
            (None, None): default_rule}
        self._timeline = _Timeline()
        self._expiries: dict[tuple[str, str], list[int]] = {}

    def set_rule(self, rule: Rule, user_id: Optional[str] = None,
                 endpoint: Optional[str] = None) -> None:
        """Add or replace the rule for a user, an endpoint, both, or (with neither) everyone."""
        _require_rule(rule)
        if user_id is not None:
            _require_text("user_id", user_id)
        if endpoint is not None:
            _require_text("endpoint", endpoint)
        self._rules[user_id, endpoint] = rule

    def rule_for(self, user_id: str, endpoint: str) -> Rule:
        """Return the rule that applies to this user and endpoint now."""
        _require_text("user_id", user_id)
        _require_text("endpoint", endpoint)
        for key in ((user_id, endpoint), (user_id, None), (None, endpoint)):
            if key in self._rules:
                return self._rules[key]
        return self._rules[None, None]

    def allow(self, user_id: str, endpoint: str, timestamp: int) -> bool:
        """Return True when the request is accepted, and False when it is denied."""
        rule = self.rule_for(user_id, endpoint)
        self._timeline.advance(timestamp)
        expiries = self._expiries.setdefault((user_id, endpoint), [])
        while expiries and expiries[0] <= timestamp:
            heapq.heappop(expiries)
        if len(expiries) >= rule.limit:
            return False
        heapq.heappush(expiries, timestamp + rule.window)
        return True


# ---------------------------------------------------------------- follow-ups 4 and 5: batching

class LeasedTokens:
    """One worker's private supply, taken from a shared TokenBucket `batch` tokens at a time."""

    def __init__(self, shared: TokenBucket, batch: int) -> None:
        _require_int("batch", batch, 1)
        self._shared = shared
        self._batch = batch
        self._held = 0  # used by one thread only, so it needs no lock

    def allow(self, now: Number) -> bool:
        """Spend one token and return True, or return False when none can be had."""
        if self._held == 0:
            if self._shared.allow(now, self._batch):
                self._held = self._batch
            elif self._batch > 1 and self._shared.allow(now, 1):
                self._held = 1  # a full batch is not there, but one token is
            else:
                return False
        self._held -= 1
        return True
