"""GPU credit ledgers with expiring grants.

Every ledger turns its calls into events and folds them, in time order, into an
Account. The Account keeps the usable grants in a min-heap keyed by their last
valid time, so usage always drains the grant that expires soonest.

  GPUCredit           keyed grants, any call order, full replay per query
  CallOrderGPUCredit  a negative result freezes every later query
  GrantLedger         base form with absolute expiry times
  ForwardGPUCredit    calls in time order, O(log n) amortized per call
  HistoryGPUCredit    any call order, with checkpoints and cached answers
"""

from __future__ import annotations

import heapq
import math
from bisect import bisect_left, bisect_right
from collections.abc import Iterable
from typing import NamedTuple

GRANT, USAGE = 0, 1
CHECKPOINT_EVERY = 64


class Event(NamedTuple):
    """One ledger entry. Field order gives the replay order when sorted."""

    time: float
    kind: int  # GRANT sorts before USAGE at the same time
    end: int  # last valid time of a grant, 0 for usage
    amount: int


def _require_int(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def _require_non_negative(name: str, value: int) -> None:
    _require_int(name, value)
    if value < 0:
        raise ValueError(f"{name} must not be negative")


def _make_grant(
    used_ids: set[str], credit_id: str, amount: int, timestamp: int, expiration: int
) -> Event:
    if not isinstance(credit_id, str):
        raise ValueError("credit_id must be a string")
    if credit_id in used_ids:
        raise ValueError(f"duplicate credit_id: {credit_id!r}")
    _require_non_negative("amount", amount)
    _require_int("timestamp", timestamp)
    _require_non_negative("expiration", expiration)
    return Event(timestamp, GRANT, timestamp + expiration, amount)


def _make_usage(amount: int, timestamp: int) -> Event:
    _require_non_negative("amount", amount)
    _require_int("timestamp", timestamp)
    return Event(timestamp, USAGE, 0, amount)


class Account:
    """Running state of one ledger after a prefix of its events."""

    def __init__(self) -> None:
        self.grants: list[tuple[int, int]] = []  # min-heap of (end, remaining)
        self.available = 0
        self.debt = 0
        self.last_end: float = -math.inf
        self.overdrawn = False

    def clone(self) -> Account:
        other = Account()
        other.grants = list(self.grants)
        other.available = self.available
        other.debt = self.debt
        other.last_end = self.last_end
        other.overdrawn = self.overdrawn
        return other

    def advance(self, now: float) -> None:
        """Remove the grants that ended before now."""
        while self.grants and self.grants[0][0] < now:
            _, remaining = heapq.heappop(self.grants)
            self.available -= remaining

    def apply(self, event: Event) -> None:
        self.advance(event.time)
        if event.kind == GRANT:
            self._add_grant(event.end, event.amount)
        else:
            self._use(event.amount)

    def _add_grant(self, end: int, amount: int) -> None:
        self.last_end = max(self.last_end, end)
        repaid = min(self.debt, amount)
        self.debt -= repaid
        remaining = amount - repaid
        if remaining > 0:
            heapq.heappush(self.grants, (end, remaining))
            self.available += remaining

    def _use(self, amount: int) -> None:
        while amount > 0 and self.grants:
            end, remaining = self.grants[0]
            taken = min(amount, remaining)
            amount -= taken
            self.available -= taken
            if taken == remaining:
                heapq.heappop(self.grants)
            else:
                heapq.heapreplace(self.grants, (end, remaining - taken))
        if amount > 0:
            self.debt += amount
            self.overdrawn = True

    def balance(
        self, now: int, zero_is_none: bool = False, negative_is_permanent: bool = False
    ) -> int | None:
        """Balance at now, or None when the reporting rules call for it."""
        if self.last_end < now or self.debt > 0:
            return None
        if negative_is_permanent and self.overdrawn:
            return None
        if zero_is_none and self.available == 0:
            return None
        return self.available


def _account_at(events: Iterable[Event], now: int) -> Account:
    """Replay the events that matter at time now, in time order."""
    relevant = [e for e in events if e.time <= now and (e.kind == USAGE or e.end >= now)]
    account = Account()
    for event in sorted(relevant):
        account.apply(event)
    account.advance(now)
    return account


class GPUCredit:
    """Keyed credit ledger whose calls may arrive in any time order.

    zero_is_none reports a balance of exactly zero as None.
    negative_is_permanent reports None at every time from the first overdraft on.
    """

    def __init__(self, zero_is_none: bool = False, negative_is_permanent: bool = False) -> None:
        self._zero_is_none = zero_is_none
        self._negative_is_permanent = negative_is_permanent
        self._events: list[Event] = []
        self._ids: set[str] = set()

    def add_credit(self, credit_id: str, amount: int, timestamp: int, expiration: int) -> None:
        """Record a grant usable from timestamp through timestamp + expiration."""
        self._events.append(_make_grant(self._ids, credit_id, amount, timestamp, expiration))
        self._ids.add(credit_id)

    def subtract(self, amount: int, timestamp: int) -> None:
        """Record usage. It may exceed the credit that is available."""
        self._events.append(_make_usage(amount, timestamp))

    def get_balance(self, timestamp: int) -> int | None:
        """Balance at timestamp, or None if it is negative or no grant is valid."""
        _require_int("timestamp", timestamp)
        account = _account_at(self._events, timestamp)
        return account.balance(timestamp, self._zero_is_none, self._negative_is_permanent)


class CallOrderGPUCredit(GPUCredit):
    """GPUCredit that returns None forever once a query has seen a negative balance."""

    def __init__(self) -> None:
        super().__init__()
        self._frozen = False

    def get_balance(self, timestamp: int) -> int | None:
        """Balance at timestamp, or None once the account is frozen."""
        _require_int("timestamp", timestamp)
        if self._frozen:
            return None
        account = _account_at(self._events, timestamp)
        if account.debt > 0:
            self._frozen = True
        return account.balance(timestamp)


class GrantLedger:
    """Base form: a grant has an amount and an absolute last valid time."""

    def __init__(self) -> None:
        self._events: list[Event] = []

    def create_grant(self, amount: int, expire_at: int) -> None:
        """Record a grant usable at any time up to and including expire_at."""
        _require_non_negative("amount", amount)
        _require_int("expire_at", expire_at)
        self._events.append(Event(0, GRANT, expire_at, amount))

    def subtract(self, amount: int, at_time: int) -> None:
        """Record usage. It may exceed the credit that is available."""
        self._events.append(_make_usage(amount, at_time))

    def get_balance(self, at_time: int) -> int:
        """Balance at at_time as a plain integer, negative when overdrawn."""
        _require_int("at_time", at_time)
        account = _account_at(self._events, at_time)
        return account.available - account.debt


class ForwardGPUCredit:
    """GPUCredit for calls that arrive in time order.

    A call that goes back in time, or that breaks the replay order at one
    timestamp, raises ValueError and leaves the ledger unchanged.
    """

    def __init__(self, zero_is_none: bool = False, negative_is_permanent: bool = False) -> None:
        self._zero_is_none = zero_is_none
        self._negative_is_permanent = negative_is_permanent
        self._account = Account()
        self._ids: set[str] = set()
        self._clock: float = -math.inf
        self._last_event: Event | None = None

    def _push(self, event: Event) -> None:
        if event.time < self._clock:
            raise ValueError("calls must arrive in time order")
        if self._last_event is not None and event[:3] < self._last_event[:3]:
            raise ValueError("events at one timestamp must arrive in replay order")
        self._account.apply(event)
        self._clock = event.time
        self._last_event = event

    def add_credit(self, credit_id: str, amount: int, timestamp: int, expiration: int) -> None:
        """Record a grant usable from timestamp through timestamp + expiration."""
        self._push(_make_grant(self._ids, credit_id, amount, timestamp, expiration))
        self._ids.add(credit_id)

    def subtract(self, amount: int, timestamp: int) -> None:
        """Record usage. It may exceed the credit that is available."""
        self._push(_make_usage(amount, timestamp))

    def get_balance(self, timestamp: int) -> int | None:
        """Balance at timestamp, with the same None rules as GPUCredit."""
        _require_int("timestamp", timestamp)
        if timestamp < self._clock:
            raise ValueError("calls must arrive in time order")
        self._clock = timestamp
        self._account.advance(timestamp)
        return self._account.balance(timestamp, self._zero_is_none, self._negative_is_permanent)


class HistoryGPUCredit:
    """GPUCredit for long histories with late events and queries about the past.

    The event log stays sorted. A checkpoint is saved after every
    CHECKPOINT_EVERY events, so a query replays only the tail of its prefix.
    Repeated queries are answered from a cache.
    """

    def __init__(self, zero_is_none: bool = False, negative_is_permanent: bool = False) -> None:
        self._zero_is_none = zero_is_none
        self._negative_is_permanent = negative_is_permanent
        self._ids: set[str] = set()
        self._log: list[Event] = []
        self._checkpoints: list[Account] = [Account()]
        self._cache: dict[int, int | None] = {}
        self._cached_times: list[int] = []

    def _record(self, event: Event) -> None:
        position = bisect_right(self._log, event)
        self._log.insert(position, event)
        del self._checkpoints[position // CHECKPOINT_EVERY + 1 :]
        self._invalidate(event.time)

    def _invalidate(self, time: float) -> None:
        """Forget the cached answers that an event at time can change."""
        first = bisect_right(self._cached_times, time)
        for stale in self._cached_times[first:]:
            del self._cache[stale]
        del self._cached_times[first:]

    def _account_after(self, count: int) -> Account:
        """State after the first count events, built from the nearest checkpoint."""
        slot = min(count // CHECKPOINT_EVERY, len(self._checkpoints) - 1)
        account = self._checkpoints[slot].clone()
        for done in range(slot * CHECKPOINT_EVERY, count):
            account.apply(self._log[done])
            if (done + 1) % CHECKPOINT_EVERY == 0:
                self._checkpoints.append(account.clone())
        return account

    def add_credit(self, credit_id: str, amount: int, timestamp: int, expiration: int) -> None:
        """Record a grant usable from timestamp through timestamp + expiration."""
        self._record(_make_grant(self._ids, credit_id, amount, timestamp, expiration))
        self._ids.add(credit_id)

    def subtract(self, amount: int, timestamp: int) -> None:
        """Record usage. It may exceed the credit that is available."""
        self._record(_make_usage(amount, timestamp))

    def get_balance(self, timestamp: int) -> int | None:
        """Balance at timestamp, with the same None rules as GPUCredit."""
        _require_int("timestamp", timestamp)
        if timestamp in self._cache:
            return self._cache[timestamp]
        count = bisect_left(self._log, (timestamp, USAGE + 1))
        account = self._account_after(count)
        account.advance(timestamp)
        answer = account.balance(timestamp, self._zero_is_none, self._negative_is_permanent)
        self._cache[timestamp] = answer
        self._cached_times.insert(bisect_left(self._cached_times, timestamp), timestamp)
        return answer
