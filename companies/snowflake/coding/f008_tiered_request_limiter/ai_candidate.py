"""Tiered rate limiting with limits that an operator can change at run time.

TieredRateLimiter     token bucket per client, with limits looked up by tier
SlidingWindowLimiter  at most `limit` accepted requests per key in a moving window

Buckets refill lazily: each one stores a token count and a time, and the current
level is computed when a request arrives. No background thread is needed.
"""
from __future__ import annotations

import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Callable, NamedTuple, Optional, Union

Number = Union[int, float]

MAX_SETTING = 10**15


class Limits(NamedTuple):
    """At most `capacity` permits, with `refill_rate` permits returned per second."""

    capacity: int
    refill_rate: Number


class Fallback(Enum):
    """The default policy for clients without usable settings."""

    DENY = "deny"
    ALLOW = "allow"


def _check_name(label: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a nonempty string, got {value!r}")


def _check_int(label: str, value: object, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{label} must be an integer of at least {minimum}, got {value!r}")


def _parse_limits(settings: object) -> Optional[Limits]:
    """Validate raw settings. Return None when they are broken."""
    if not isinstance(settings, Mapping):
        return None
    capacity = settings.get("capacity")
    refill_rate = settings.get("refill_rate")
    if isinstance(capacity, bool) or not isinstance(capacity, int):
        return None
    if isinstance(refill_rate, bool) or not isinstance(refill_rate, (int, float)):
        return None
    if not 0 <= capacity <= MAX_SETTING or not 0 <= refill_rate <= MAX_SETTING:
        return None
    return Limits(capacity, refill_rate)


@dataclass
class _Bucket:
    """A lazily refilled token bucket: `tokens` were present at time `updated`."""

    tokens: Number
    updated: Number

    def level(self, limits: Limits, now: Number) -> Number:
        """Return the tokens present at `now`, never more than the capacity."""
        elapsed = max(0, now - self.updated)
        return min(limits.capacity, self.tokens + elapsed * limits.refill_rate)

    def take(self, limits: Limits, now: Number) -> bool:
        """Spend one token if a whole one is available."""
        tokens = self.level(limits, now)
        if tokens < 1:
            return False
        self.tokens = tokens - 1
        self.updated = max(self.updated, now)
        return True

    def settle(self, limits: Optional[Limits], now: Number) -> None:
        """Store the level reached at `now` under `limits`."""
        if limits is None:
            return
        self.tokens = self.level(limits, now)
        self.updated = max(self.updated, now)


class TieredRateLimiter:
    """Thread-safe rate limiter that applies the current limits of each client's tier."""

    def __init__(
        self,
        clock: Callable[[], Number] = time.monotonic,
        fallback: Union[Fallback, Limits] = Fallback.DENY,
    ) -> None:
        self._shared: Optional[_Bucket] = None
        if isinstance(fallback, Limits):
            if _parse_limits(fallback._asdict()) is None:
                raise ValueError(f"unusable fallback limits: {fallback!r}")
            self._shared = _Bucket(fallback.capacity, clock())
        elif not isinstance(fallback, Fallback):
            raise ValueError(f"fallback must be a Fallback or Limits, got {fallback!r}")
        self._clock = clock
        self._fallback = fallback
        self._tiers: dict[str, Optional[Limits]] = {}
        self._tier_of: dict[str, str] = {}
        self._buckets: dict[str, _Bucket] = {}
        self._lock = threading.Lock()

    def set_tier(self, tier: str, settings: object) -> bool:
        """Add or replace a tier. Return True when the settings are usable."""
        _check_name("tier", tier)
        limits = _parse_limits(settings)
        with self._lock:
            previous = self._tiers.get(tier)
            now = self._clock()
            for client_id, bucket in self._buckets.items():
                if self._tier_of[client_id] == tier:
                    bucket.settle(previous, now)
            self._tiers[tier] = limits
        return limits is not None

    def set_client(self, client_id: str, tier: str) -> None:
        """Assign a client to a tier, which may be defined later."""
        _check_name("client_id", client_id)
        _check_name("tier", tier)
        with self._lock:
            self._tier_of[client_id] = tier
            bucket = self._buckets.get(client_id)
            if bucket is not None:
                bucket.settle(self._limits_of(client_id), self._clock())

    def allow(self, client_id: str) -> bool:
        """Return True when the request is accepted now."""
        _check_name("client_id", client_id)
        with self._lock:
            now = self._clock()
            limits = self._limits_of(client_id)
            if limits is None:
                return self._apply_fallback(now)
            bucket = self._buckets.get(client_id)
            if bucket is None:
                bucket = self._buckets[client_id] = _Bucket(limits.capacity, now)
            return bucket.take(limits, now)

    def _limits_of(self, client_id: str) -> Optional[Limits]:
        """Return the usable limits of the client's tier, or None."""
        tier = self._tier_of.get(client_id)
        return None if tier is None else self._tiers.get(tier)

    def _apply_fallback(self, now: Number) -> bool:
        if isinstance(self._fallback, Limits):
            return self._shared.take(self._fallback, now)
        return self._fallback is Fallback.ALLOW


class SlidingWindowLimiter:
    """At most `limit` accepted requests per key in the last `window` seconds."""

    def __init__(self, limit: int, window: int) -> None:
        _check_int("limit", limit, 0)
        _check_int("window", window, 1)
        self._limit = limit
        self._window = window
        self._latest = 0
        self._accepted: dict[str, list[int]] = {}

    def allow(self, key: str, timestamp: int) -> bool:
        """Return True when the request is accepted. Timestamps must not decrease."""
        _check_name("key", key)
        _check_int("timestamp", timestamp, 0)
        if timestamp < self._latest:
            raise ValueError(f"timestamp {timestamp} is earlier than {self._latest}")
        self._latest = timestamp
        cutoff = timestamp - self._window
        recent = [t for t in self._accepted.get(key, []) if t > cutoff]
        accepted = len(recent) < self._limit
        if accepted:
            recent.append(timestamp)
        self._accepted[key] = recent
        return accepted
