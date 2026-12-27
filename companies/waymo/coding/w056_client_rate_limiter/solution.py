"""w056: Rate limiter per client."""
from __future__ import annotations

import math
import threading
import time
from collections import deque
from fractions import Fraction
from typing import Any, Callable, Union

Number = Union[int, float, Fraction]
Clock = Callable[[], Number]


# ---------------------------------------------------------------- input checks

def _require_number(name: str, value: object) -> None:
    """Accept a finite int, float or Fraction. The caller checks the range."""
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, (int, float, Fraction)):
        raise ValueError(f"{name} must be a number, got {value!r}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value!r}")


def _require_bucket_settings(capacity: Number, refill_rate: Number) -> None:
    _require_number("capacity", capacity)
    _require_number("refill_rate", refill_rate)
    if capacity < 1:
        raise ValueError(f"capacity must be at least 1, got {capacity!r}")
    if refill_rate <= 0:
        raise ValueError(f"refill_rate must be positive, got {refill_rate!r}")


def _require_window_settings(limit: int, window: Number) -> None:
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError(f"limit must be an integer of at least 0, got {limit!r}")
    _require_number("window", window)
    if window <= 0:
        raise ValueError(f"window must be positive, got {window!r}")


def _require_client(client_id: object) -> None:
    if not isinstance(client_id, str) or not client_id:
        raise ValueError(f"client_id must be a nonempty string, got {client_id!r}")


# ---------------------------------------------------------------- shared per-client plumbing

class _Client:
    """What one client owns: a lock, the latest time seen and the rule's own data."""

    def __init__(self, data: Any) -> None:
        self.lock = threading.Lock()
        self.latest: Number | None = None
        self.data = data


class _PerClient:
    """Finds the client's record, locks it, reads the clock and applies a rule."""

    def __init__(self, clock: Clock, new_data: Callable[[], Any],
                 decide: Callable[[_Client, "Number | None", Number], bool]) -> None:
        self._clock = clock
        self._new_data = new_data
        self._decide = decide
        self._clients: dict[str, _Client] = {}
        self._map_lock = threading.Lock()  # held only while a new client is added

    def apply(self, client_id: str) -> bool:
        _require_client(client_id)
        client = self._clients.get(client_id)
        if client is None:
            with self._map_lock:
                # setdefault looks again, because another thread may have added the client.
                client = self._clients.setdefault(client_id, _Client(self._new_data()))
        with client.lock:
            now = self._clock()
            _require_number("clock reading", now)
            if client.latest is not None and now < client.latest:
                now = client.latest  # time never goes back for one client
            previous, client.latest = client.latest, now
            return self._decide(client, previous, now)


# ---------------------------------------------------------------- base problem

class RateLimiter:
    """A separate allowance per client. Many threads may share one object.

    A client starts with `capacity` credits. Credit returns continuously at `refill_rate`
    per time unit and never exceeds `capacity`. An accepted request spends one credit.
    `clock` takes no argument and returns the current time.
    """

    # Token bucket. data = the token count. client.latest = the time of the last refill.

    def __init__(self, capacity: Number, refill_rate: Number,
                 clock: Clock = time.monotonic) -> None:
        _require_bucket_settings(capacity, refill_rate)
        self._capacity = capacity
        self._refill_rate = refill_rate
        self._clients = _PerClient(clock, self._new_data, self._decide)

    def allow(self, client_id: str) -> bool:
        """Return True when this request of `client_id` is accepted, and False otherwise."""
        return self._clients.apply(client_id)

    def _new_data(self) -> Number:
        return self._capacity

    def _decide(self, client: _Client, previous: Number | None, now: Number) -> bool:
        tokens = client.data
        if previous is not None:
            # Evaluate the refill on demand. No background thread is needed.
            tokens = min(self._capacity, tokens + (now - previous) * self._refill_rate)
        allowed = tokens >= 1
        client.data = tokens - 1 if allowed else tokens
        return allowed


# ---------------------------------------------------------------- variants: two window rules

class AlignedWindowLimiter:
    """At most `limit` accepted requests per client in each block of length `window`.

    The blocks are [k * window, (k + 1) * window) on the clock's time line.
    """

    # Fixed window counter. data = [block number, accepted count].

    def __init__(self, limit: int, window: Number, clock: Clock = time.monotonic) -> None:
        _require_window_settings(limit, window)
        self._limit = limit
        self._window = window
        self._clients = _PerClient(clock, self._new_data, self._decide)

    def allow(self, client_id: str) -> bool:
        """Return True when this request of `client_id` is accepted, and False otherwise."""
        return self._clients.apply(client_id)

    def _new_data(self) -> list:
        return [None, 0]

    def _decide(self, client: _Client, previous: Number | None, now: Number) -> bool:
        block = now // self._window
        if block != client.data[0]:
            client.data[0], client.data[1] = block, 0
        if client.data[1] >= self._limit:
            return False
        client.data[1] += 1
        return True


class AnyWindowLimiter:
    """At most `limit` accepted requests per client in every span (t - window, t]."""

    # Sliding window log. data = a deque of accepted times, oldest first.

    def __init__(self, limit: int, window: Number, clock: Clock = time.monotonic) -> None:
        _require_window_settings(limit, window)
        self._limit = limit
        self._window = window
        self._clients = _PerClient(clock, self._new_data, self._decide)

    def allow(self, client_id: str) -> bool:
        """Return True when this request of `client_id` is accepted, and False otherwise."""
        return self._clients.apply(client_id)

    def _new_data(self) -> deque:
        return deque()

    def _decide(self, client: _Client, previous: Number | None, now: Number) -> bool:
        times = client.data
        cutoff = now - self._window
        while times and times[0] <= cutoff:
            times.popleft()
        if len(times) >= self._limit:
            return False  # a denied request is not stored, so it uses no quota
        times.append(now)
        return True


# ---------------------------------------------------------------- variant: many servers

# Redis runs one script at a time, so the read, the refill and the write form one step.
# KEYS[1] is the client's hash. ARGV[1] is the capacity and ARGV[2] the refill rate per second.
# The time comes from the Redis server, so the clocks of the gateways do not matter.
_SCRIPT = """
local capacity = tonumber(ARGV[1])
local rate = tonumber(ARGV[2])
local t = redis.call('TIME')
local now = tonumber(t[1]) + tonumber(t[2]) / 1000000
local state = redis.call('HMGET', KEYS[1], 'tokens', 'updated')
local tokens = tonumber(state[1])
local updated = tonumber(state[2])
if tokens == nil then
  tokens = capacity
  updated = now
end
if now > updated then
  tokens = math.min(capacity, tokens + (now - updated) * rate)
  updated = now
end
local allowed = 0
if tokens >= 1 then
  tokens = tokens - 1
  allowed = 1
end
redis.call('HSET', KEYS[1], 'tokens', tostring(tokens), 'updated', string.format('%.6f', updated))
redis.call('PEXPIRE', KEYS[1], math.ceil(capacity / rate * 1000))
return allowed
"""


class RedisRateLimiter:
    """The rule of `RateLimiter`, with the state of all clients held in one shared store.

    `store.eval(script, 1, key, capacity, refill_rate)` must run `script` as one step on the
    store's own clock (in seconds) and return 1 for accept or 0 for deny. The key is
    `prefix + client_id`. When the call raises one of `unreachable_errors`, `allow` returns
    `fail_open`. Every other error reaches the caller.
    """

    def __init__(self, capacity: Union[int, float], refill_rate: Union[int, float], store: Any,
                 *, prefix: str = "rate:", fail_open: bool = False,
                 unreachable_errors: tuple = (ConnectionError, TimeoutError)) -> None:
        _require_bucket_settings(capacity, refill_rate)
        if isinstance(capacity, Fraction) or isinstance(refill_rate, Fraction):
            raise ValueError("the store takes int or float settings only")
        if not isinstance(prefix, str):
            raise ValueError(f"prefix must be a string, got {prefix!r}")
        self._capacity = capacity
        self._refill_rate = refill_rate
        self._store = store
        self._prefix = prefix
        self._fail_open = bool(fail_open)
        self._unreachable = unreachable_errors

    def allow(self, client_id: str) -> bool:
        """Return True when this request of `client_id` is accepted, and False otherwise."""
        _require_client(client_id)
        try:
            reply = self._store.eval(_SCRIPT, 1, self._prefix + client_id,
                                     self._capacity, self._refill_rate)
        except self._unreachable:
            return self._fail_open
        return reply == 1
