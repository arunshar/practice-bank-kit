"""f008: Tiered rate limiter with runtime-adjustable limits."""
from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Callable, NamedTuple, Optional, Union

Number = Union[int, float]

MAX_SETTING = 10**15  # larger settings count as broken


class Limits(NamedTuple):
    """At most `capacity` permits, with `refill_rate` permits returned per second."""

    capacity: int
    refill_rate: Number


class Fallback(Enum):
    """The default policy for clients without usable settings."""

    DENY = "deny"
    ALLOW = "allow"


# ---------------------------------------------------------------- input checks

def _require_text(name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a nonempty string, got {value!r}")


def _require_int(name: str, value: object, minimum: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _parse_limits(settings: object) -> Optional[Limits]:
    """Return clean limits, or None when the settings are broken."""
    if not isinstance(settings, Mapping):
        return None
    capacity, rate = settings.get("capacity"), settings.get("refill_rate")
    if isinstance(capacity, bool) or not isinstance(capacity, int):
        return None
    if isinstance(rate, bool) or not isinstance(rate, (int, float)):
        return None
    # nan fails every comparison and inf is above the maximum, so both are rejected here.
    if not (0 <= capacity <= MAX_SETTING and 0 <= rate <= MAX_SETTING):
        return None
    return Limits(capacity, rate)


# ---------------------------------------------------------------- base problem

@dataclass
class _Bucket:
    """Token bucket state: `tokens` were present at time `updated`."""

    tokens: Number
    updated: Number

    def level(self, limits: Limits, now: Number) -> Number:
        """Tokens present at `now`. Elapsed time times the RATE, clamped at capacity."""
        elapsed = max(0, now - self.updated)  # a clock that goes back earns nothing
        return min(limits.capacity, self.tokens + elapsed * limits.refill_rate)

    def take(self, limits: Limits, now: Number) -> bool:
        tokens = self.level(limits, now)
        if tokens < 1:
            return False  # nothing is stored, so polling cannot add up rounding errors
        self.tokens = tokens - 1
        self.updated = max(self.updated, now)
        return True

    def settle(self, limits: Optional[Limits], now: Number) -> None:
        """Bank what was earned under `limits`, because the limits are about to change."""
        if limits is not None:  # under the fallback the bucket is frozen
            self.tokens = self.level(limits, now)
        self.updated = max(self.updated, now)


class TieredRateLimiter:
    """Decides requests by the current limits of each client's tier. Safe for many threads."""

    def __init__(
        self,
        clock: Callable[[], Number] = time.monotonic,
        fallback: Union[Fallback, Limits] = Fallback.DENY,
    ) -> None:
        if isinstance(fallback, Limits):
            if _parse_limits(fallback._asdict()) is None:
                raise ValueError(f"unusable fallback limits: {fallback!r}")
            self._shared = _Bucket(fallback.capacity, clock())
        elif not isinstance(fallback, Fallback):
            raise ValueError(f"fallback must be a Fallback or Limits, got {fallback!r}")
        self._clock = clock
        self._fallback = fallback
        self._tiers: dict[str, Optional[Limits]] = {}  # None marks broken settings
        self._tier_of: dict[str, str] = {}
        self._buckets: dict[str, _Bucket] = {}  # token state only, never a copy of limits
        self._lock = threading.Lock()

    def set_tier(self, tier: str, settings: object) -> bool:
        """Add or replace a tier. Return True when the settings are usable, else False."""
        _require_text("tier", tier)
        limits = _parse_limits(settings)
        with self._lock:
            old, now = self._tiers.get(tier), self._clock()
            for client_id, bucket in self._buckets.items():
                if self._tier_of[client_id] == tier:
                    bucket.settle(old, now)
            self._tiers[tier] = limits
        return limits is not None

    def set_client(self, client_id: str, tier: str) -> None:
        """Put a client in a tier. The tier does not have to exist yet."""
        _require_text("client_id", client_id)
        _require_text("tier", tier)
        with self._lock:
            bucket = self._buckets.get(client_id)
            if bucket is not None:
                bucket.settle(self._limits_of(client_id), self._clock())
            self._tier_of[client_id] = tier

    def allow(self, client_id: str) -> bool:
        """Return True when the request is accepted now, and False when it is rejected."""
        _require_text("client_id", client_id)
        with self._lock:  # lookup, refill, compare and subtract form one step
            now = self._clock()
            limits = self._limits_of(client_id)  # read on every request
            if limits is None:
                return self._decide_fallback(now)
            bucket = self._buckets.get(client_id)
            if bucket is None:
                bucket = self._buckets[client_id] = _Bucket(limits.capacity, now)
            return bucket.take(limits, now)

    def _limits_of(self, client_id: str) -> Optional[Limits]:
        """None covers all three cases: no tier, an unknown tier and broken settings."""
        tier = self._tier_of.get(client_id)
        return None if tier is None else self._tiers.get(tier)

    def _decide_fallback(self, now: Number) -> bool:
        if isinstance(self._fallback, Limits):
            return self._shared.take(self._fallback, now)
        return self._fallback is Fallback.ALLOW


# ---------------------------------------------------------------- variant 4

class SlidingWindowLimiter:
    """At most `limit` accepted requests per key in (t - window, t]."""

    # Sliding-window log: a deque of accepted timestamps for each key.

    def __init__(self, limit: int, window: int) -> None:
        _require_int("limit", limit, 0)
        _require_int("window", window, 1)
        self._limit = limit
        self._window = window
        self._latest = 0
        self._accepted: dict[str, deque[int]] = {}

    def allow(self, key: str, timestamp: int) -> bool:
        """Return True when the request is accepted, and False when it is rejected."""
        _require_text("key", key)
        _require_int("timestamp", timestamp, 0)
        if timestamp < self._latest:
            raise ValueError(f"timestamp {timestamp} is earlier than {self._latest}")
        self._latest = timestamp
        times = self._accepted.setdefault(key, deque())
        while times and times[0] <= timestamp - self._window:
            times.popleft()
        if len(times) >= self._limit:
            return False  # a rejected request is not stored, so it does not count
        times.append(timestamp)
        return True
