"""Rate limiting toolkit.

Provides an exact sliding window limiter per user, token buckets that are safe
to share between threads, a leaky bucket queue, two constant-memory window
limiters, a limiter with rules that can change at run time, and batched leases
on a shared bucket.
"""
from __future__ import annotations

import math
import re
import threading
from collections import deque
from fractions import Fraction
from typing import NamedTuple, Optional, Union

Number = Union[int, float, Fraction]


def _require_int(name: str, value: object, minimum: int) -> None:
    """Raise ValueError unless value is a real integer of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _require_number(name: str, value: object) -> None:
    """Raise ValueError unless value is a finite int, float or Fraction."""
    if isinstance(value, bool) or not isinstance(value, (int, float, Fraction)):
        raise ValueError(f"{name} must be a number, got {value!r}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value!r}")


def _require_text(name: str, value: object) -> None:
    """Raise ValueError unless value is a nonempty string."""
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a nonempty string, got {value!r}")


class _Timeline:
    """A clock supplied by the caller that must never go back."""

    def __init__(self) -> None:
        self._latest = 0

    def advance(self, timestamp: int) -> None:
        _require_int("timestamp", timestamp, 0)
        if timestamp < self._latest:
            raise ValueError(f"timestamp {timestamp} is earlier than {self._latest}")
        self._latest = timestamp


class RateLimiter:
    """Sliding window log: at most `limit` accepted requests in (t - window, t]."""

    def __init__(self, limit: int, window: int) -> None:
        _require_int("limit", limit, 0)
        _require_int("window", window, 1)
        self._limit = limit
        self._window = window
        self._timeline = _Timeline()
        self._log: dict[str, deque[int]] = {}

    def allow(self, user_id: str, timestamp: int) -> bool:
        """Return True and record the request if the user is under the limit."""
        _require_text("user_id", user_id)
        self._timeline.advance(timestamp)
        log = self._log.setdefault(user_id, deque())
        while log and log[0] + self._window <= timestamp:
            log.popleft()
        if len(log) >= self._limit:
            return False
        log.append(timestamp)
        return True


class TokenBucket:
    """A thread-safe token bucket that starts full at time 0."""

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

    def _refill(self, now: Number) -> None:
        """Add the tokens earned since the last update. The caller holds the lock."""
        if now > self._updated:
            earned = (now - self._updated) * self._refill_rate
            self._tokens = min(self._capacity, self._tokens + earned)
            self._updated = now

    def allow(self, now: Number, cost: int = 1) -> bool:
        """Spend `cost` tokens and return True, or spend nothing and return False."""
        _require_number("now", now)
        if now < 0:
            raise ValueError(f"now must not be negative, got {now!r}")
        _require_int("cost", cost, 1)
        with self._lock:
            self._refill(now)
            if self._tokens < cost:
                return False
            self._tokens -= cost
            return True


_NUMBER = re.compile(r"([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]{1,3})?")
_INTEGER = re.compile(r"[0-9]+")


def _parse(pattern: re.Pattern[str], token: str) -> Fraction:
    if not pattern.fullmatch(token):
        raise ValueError(f"not a valid number: {token!r}")
    return Fraction(token)


def run_commands(text: str) -> str:
    """Run the ALLOW commands of the text format and return the output lines."""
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
    results = []
    for line in lines[2:]:
        parts = line.split()
        if len(parts) != 3 or parts[0] != "ALLOW":
            raise ValueError(f"expected 'ALLOW now cost', got {line!r}")
        now = _parse(_NUMBER, parts[1])
        cost = int(_parse(_INTEGER, parts[2]))
        results.append("true" if bucket.allow(now, cost) else "false")
    return "\n".join(results)


class UserTokenBuckets:
    """One token bucket per user, with a separate lock for each bucket."""

    def __init__(self, capacity: Number, refill_rate: Number) -> None:
        TokenBucket(capacity, refill_rate)
        self._capacity = capacity
        self._refill_rate = refill_rate
        self._buckets: dict[str, TokenBucket] = {}
        self._buckets_lock = threading.Lock()

    def allow(self, user_id: str, now: Number, cost: int = 1) -> bool:
        """Spend `cost` tokens from the user's own bucket if it holds enough."""
        _require_text("user_id", user_id)
        bucket = self._buckets.get(user_id)
        if bucket is None:
            bucket = TokenBucket(self._capacity, self._refill_rate)
            with self._buckets_lock:
                self._buckets[user_id] = bucket
        return bucket.allow(now, cost)


class LeakyBucketQueue:
    """Spaces out the requests of each user by at least `interval`."""

    def __init__(self, interval: int, max_wait: int) -> None:
        _require_int("interval", interval, 1)
        _require_int("max_wait", max_wait, 0)
        self._interval = interval
        self._max_wait = max_wait
        self._timeline = _Timeline()
        self._next_start: dict[str, int] = {}

    def schedule(self, user_id: str, timestamp: int) -> Optional[int]:
        """Return the start time of the request, or None if it would wait too long."""
        self._timeline.advance(timestamp)
        _require_text("user_id", user_id)
        start = max(timestamp, self._next_start.get(user_id, 0))
        if start - timestamp > self._max_wait:
            return None
        self._next_start[user_id] = start + self._interval
        return start


class CalendarRateLimiter:
    """Fixed window counter over the blocks [0, window), [window, 2 * window), ..."""

    def __init__(self, limit: int, window: int) -> None:
        _require_int("limit", limit, 0)
        _require_int("window", window, 1)
        self._limit = limit
        self._window = window
        self._timeline = _Timeline()
        self._counts: dict[str, tuple[int, int]] = {}

    def allow(self, user_id: str, timestamp: int) -> bool:
        """Return True if the user is under the limit in the current block."""
        _require_text("user_id", user_id)
        self._timeline.advance(timestamp)
        block = timestamp // self._window
        last_block, count = self._counts.get(user_id, (block, 0))
        if last_block != block:
            count = 0
        if count >= self._limit:
            return False
        self._counts[user_id] = (block, count + 1)
        return True


class EstimatingRateLimiter:
    """Sliding window counter that weighs the count of the previous block."""

    def __init__(self, limit: int, window: int) -> None:
        _require_int("limit", limit, 0)
        _require_int("window", window, 1)
        self._limit = limit
        self._window = window
        self._timeline = _Timeline()
        self._counts: dict[str, tuple[int, int, int]] = {}

    def allow(self, user_id: str, timestamp: int) -> bool:
        """Return True if the weighted estimate leaves room for one more request."""
        _require_text("user_id", user_id)
        self._timeline.advance(timestamp)
        block, elapsed = divmod(timestamp, self._window)
        last_block, previous, current = self._counts.get(user_id, (block, 0, 0))
        if last_block != block:
            previous = current if last_block == block - 1 else 0
            current = 0
        scaled = previous * (self._window - elapsed) + (current + 1) * self._window
        if scaled > self._limit * self._window:
            return False
        self._counts[user_id] = (block, previous, current + 1)
        return True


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
    """Applies the most specific rule to each (user, endpoint) pair."""

    def __init__(self, default_rule: Rule) -> None:
        _require_rule(default_rule)
        self._rules: dict[tuple[Optional[str], Optional[str]], Rule] = {
            (None, None): default_rule}
        self._timeline = _Timeline()
        self._slots: dict[tuple[str, str], deque[int]] = {}

    def set_rule(self, rule: Rule, user_id: Optional[str] = None,
                 endpoint: Optional[str] = None) -> None:
        """Add or replace a rule. With no user and no endpoint it is the default."""
        _require_rule(rule)
        if user_id is not None:
            _require_text("user_id", user_id)
        if endpoint is not None:
            _require_text("endpoint", endpoint)
        self._rules[user_id, endpoint] = rule

    def rule_for(self, user_id: str, endpoint: str) -> Rule:
        """Return the rule in force for this user and endpoint."""
        _require_text("user_id", user_id)
        _require_text("endpoint", endpoint)
        for key in ((user_id, endpoint), (user_id, None), (None, endpoint)):
            rule = self._rules.get(key)
            if rule is not None:
                return rule
        return self._rules[None, None]

    def allow(self, user_id: str, endpoint: str, timestamp: int) -> bool:
        """Return True and hold a slot if the pair is under its current limit."""
        rule = self.rule_for(user_id, endpoint)
        self._timeline.advance(timestamp)
        slots = self._slots.setdefault((user_id, endpoint), deque())
        while slots and slots[0] <= timestamp:
            slots.popleft()
        if len(slots) >= rule.limit:
            return False
        slots.append(timestamp + rule.window)
        return True


class LeasedTokens:
    """A private supply of tokens for one worker, drawn from a shared bucket."""

    def __init__(self, shared: TokenBucket, batch: int) -> None:
        _require_int("batch", batch, 1)
        self._shared = shared
        self._batch = batch
        self._held = 0

    def allow(self, now: Number) -> bool:
        """Spend one token, taking a new batch from the shared bucket when empty."""
        if self._held == 0:
            if self._shared.allow(now, self._batch):
                self._held = self._batch
            elif self._batch > 1 and self._shared.allow(now, 1):
                self._held = 1
            else:
                return False
        self._held -= 1
        return True
