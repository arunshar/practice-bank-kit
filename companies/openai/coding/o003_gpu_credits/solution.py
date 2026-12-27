"""o003: GPU credit grants with expiration."""

from __future__ import annotations

import heapq
import math
from bisect import bisect_left, bisect_right

# An event is a tuple (time, kind, end, amount). Sorting the tuples gives time
# order, puts grants before subtractions at one timestamp, and puts the grant
# that expires sooner first. Arrival order therefore never changes an answer.
_GRANT = 0
_SUBTRACT = 1
_AFTER_ALL_KINDS = 2
_SPACING = 32  # events between two saved states in HistoryGPUCredit


def _check_int(name: str, value: int, minimum: int | None = None) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")


def _grant_event(
    seen_ids: set[str], credit_id: str, amount: int, timestamp: int, expiration: int
) -> tuple:
    """Validate a keyed grant, without changing seen_ids, and build its event."""
    if not isinstance(credit_id, str):
        raise ValueError("credit_id must be a string")
    if credit_id in seen_ids:
        raise ValueError("credit_id is already used")
    _check_int("amount", amount, 0)
    _check_int("timestamp", timestamp)
    _check_int("expiration", expiration, 0)
    return (timestamp, _GRANT, timestamp + expiration, amount)


def _subtract_event(amount: int, timestamp: int) -> tuple:
    _check_int("amount", amount, 0)
    _check_int("timestamp", timestamp)
    return (timestamp, _SUBTRACT, 0, amount)


class _State:
    """The ledger after some prefix of the events, taken in time order."""

    __slots__ = ("heap", "live", "deficit", "latest_end", "went_negative")

    def __init__(self) -> None:
        self.heap: list[tuple[int, int]] = []  # (end, remaining), remaining > 0
        self.live = 0  # sum of the remaining amounts in the heap
        self.deficit = 0  # usage that no grant has covered yet
        self.latest_end: float = -math.inf  # includes fully drained grants
        self.went_negative = False

    def copy(self) -> _State:
        twin = _State()
        twin.heap = self.heap.copy()  # the entries are immutable tuples
        twin.live = self.live
        twin.deficit = self.deficit
        twin.latest_end = self.latest_end
        twin.went_negative = self.went_negative
        return twin

    def expire(self, now: float) -> None:
        """Drop grants whose last valid moment is before now."""
        while self.heap and self.heap[0][0] < now:
            self.live -= heapq.heappop(self.heap)[1]

    def apply(self, event: tuple) -> None:
        time, kind, end, amount = event
        # Expire relative to THIS event. A grant that is gone by the query time
        # may still have paid for this subtraction.
        self.expire(time)
        if kind == _GRANT:
            self.latest_end = max(self.latest_end, end)
            repaid = min(self.deficit, amount)
            self.deficit -= repaid
            if amount > repaid:
                heapq.heappush(self.heap, (end, amount - repaid))
                self.live += amount - repaid
            return
        owed = amount
        while owed and self.heap:
            end, remaining = self.heap[0]
            taken = min(owed, remaining)
            owed -= taken
            self.live -= taken
            if taken == remaining:
                heapq.heappop(self.heap)
            else:
                # Making the smallest entry smaller keeps the heap valid.
                self.heap[0] = (end, remaining - taken)
        self.deficit += owed
        if self.deficit:
            self.went_negative = True

    def report(self, now: int, zero_is_none: bool, negative_is_permanent: bool) -> int | None:
        """Apply the None rules. Call expire(now) first."""
        if self.latest_end < now or self.deficit:
            return None
        if negative_is_permanent and self.went_negative:
            return None
        if zero_is_none and self.live == 0:
            return None
        return self.live


def _replay(events: list[tuple], now: int) -> _State:
    """State at time now, built from every event at or before now."""
    state = _State()
    for event in sorted(e for e in events if e[0] <= now):
        state.apply(event)
    state.expire(now)
    return state


class GPUCredit:
    """Credit ledger with keyed grants. Calls may arrive in any time order.

    zero_is_none: when True, a balance of exactly 0 is also reported as None.
    negative_is_permanent: when True, once the balance is below zero at some
        event time, every query at that time or later returns None. A query
        about an earlier time is not affected.
    """

    def __init__(self, zero_is_none: bool = False, negative_is_permanent: bool = False) -> None:
        self._zero_is_none = zero_is_none
        self._negative_is_permanent = negative_is_permanent
        self._events: list[tuple] = []
        self._ids: set[str] = set()

    def add_credit(self, credit_id: str, amount: int, timestamp: int, expiration: int) -> None:
        """Record a grant that is valid from timestamp through timestamp + expiration.

        Both ends are included. Raise ValueError for a repeated credit_id, for
        a negative amount or expiration, or for a value of the wrong type.
        """
        self._events.append(_grant_event(self._ids, credit_id, amount, timestamp, expiration))
        self._ids.add(credit_id)

    def subtract(self, amount: int, timestamp: int) -> None:
        """Record usage at timestamp. Spending more than is available is allowed.

        Raise ValueError for a negative amount or a value of the wrong type.
        """
        self._events.append(_subtract_event(amount, timestamp))

    def get_balance(self, timestamp: int) -> int | None:
        """Return the balance at timestamp, after any event at that same time.

        Return None when no grant is valid at timestamp or the balance is
        negative. Return 0 for a balance of exactly 0, unless zero_is_none.
        """
        _check_int("timestamp", timestamp)
        state = _replay(self._events, timestamp)
        return state.report(timestamp, self._zero_is_none, self._negative_is_permanent)


class CallOrderGPUCredit(GPUCredit):
    """Same ledger, but a negative result freezes the account in call order.

    Once any get_balance call finds a negative balance, that call and every
    get_balance call made after it return None, whatever time they ask about.
    """

    def __init__(self) -> None:
        super().__init__()
        self._frozen = False

    def get_balance(self, timestamp: int) -> int | None:
        """Return the balance at timestamp, or None under the class rule.

        A None caused only by the absence of a valid grant does not freeze.
        """
        _check_int("timestamp", timestamp)
        if self._frozen:
            return None
        state = _replay(self._events, timestamp)
        self._frozen = state.deficit > 0
        return state.report(timestamp, False, False)


class GrantLedger:
    """Base form: grants have no id and no start, only an absolute last time."""

    def __init__(self) -> None:
        self._events: list[tuple] = []

    def create_grant(self, amount: int, expire_at: int) -> None:
        """Record a grant that is valid at every time up to and including expire_at.

        Raise ValueError for a negative amount or a value of the wrong type.
        """
        _check_int("amount", amount, 0)
        _check_int("expire_at", expire_at)
        self._events.append((-math.inf, _GRANT, expire_at, amount))

    def subtract(self, amount: int, at_time: int) -> None:
        """Record usage at at_time. It may exceed the available credit.

        Raise ValueError for a negative amount or a value of the wrong type.
        """
        self._events.append(_subtract_event(amount, at_time))

    def get_balance(self, at_time: int) -> int:
        """Return the balance at at_time as a plain integer.

        The result is 0 when nothing is left and negative when usage was not
        covered. This class never returns None.
        """
        _check_int("at_time", at_time)
        state = _replay(self._events, at_time)
        return state.live - state.deficit


class ForwardGPUCredit:
    """Same answers as GPUCredit, for calls that arrive in time order.

    No call may use a timestamp earlier than any previous call. At one
    timestamp, grants must arrive before usage, and a grant that expires sooner
    must arrive before one that expires later. A call that breaks this raises
    ValueError and changes nothing. The options mean the same as in GPUCredit.
    """

    def __init__(self, zero_is_none: bool = False, negative_is_permanent: bool = False) -> None:
        self._zero_is_none = zero_is_none
        self._negative_is_permanent = negative_is_permanent
        self._state = _State()
        self._ids: set[str] = set()
        self._last_key: tuple = (-math.inf,)
        self._now: float = -math.inf

    def _record(self, event: tuple) -> None:
        key = event[:3]  # (time, kind, end), the same order that a sort would use
        if event[0] < self._now or key < self._last_key:
            raise ValueError("events must arrive in time order")
        self._state.apply(event)
        self._now, self._last_key = event[0], key

    def add_credit(self, credit_id: str, amount: int, timestamp: int, expiration: int) -> None:
        """Record a grant valid from timestamp through timestamp + expiration."""
        self._record(_grant_event(self._ids, credit_id, amount, timestamp, expiration))
        self._ids.add(credit_id)

    def subtract(self, amount: int, timestamp: int) -> None:
        """Record usage at timestamp. Spending more than is available is allowed."""
        self._record(_subtract_event(amount, timestamp))

    def get_balance(self, timestamp: int) -> int | None:
        """Return the balance at timestamp, with the None rules of GPUCredit."""
        _check_int("timestamp", timestamp)
        if timestamp < self._now:
            raise ValueError("queries must not go back in time")
        self._now = timestamp
        self._state.expire(timestamp)
        return self._state.report(timestamp, self._zero_is_none, self._negative_is_permanent)


class HistoryGPUCredit:
    """Same answers as GPUCredit in any call order, meant for long histories.

    The two options and all three methods mean the same as in GPUCredit.
    """

    def __init__(self, zero_is_none: bool = False, negative_is_permanent: bool = False) -> None:
        self._zero_is_none = zero_is_none
        self._negative_is_permanent = negative_is_permanent
        self._ids: set[str] = set()
        self._events: list[tuple] = []  # always sorted
        self._saved: list[_State] = [_State()]  # _saved[j]: after j * _SPACING events
        self._answers: dict[int, int | None] = {}
        self._answer_times: list[int] = []  # sorted keys of _answers

    def _insert(self, event: tuple) -> None:
        index = bisect_right(self._events, event)
        self._events.insert(index, event)
        # A saved state survives only if its whole prefix is before the insert.
        del self._saved[index // _SPACING + 1 :]
        # An answer at the event's own time is stale too, even if it was None.
        cut = bisect_left(self._answer_times, event[0])
        for time in self._answer_times[cut:]:
            del self._answers[time]
        del self._answer_times[cut:]

    def add_credit(self, credit_id: str, amount: int, timestamp: int, expiration: int) -> None:
        """Record a grant valid from timestamp through timestamp + expiration."""
        self._insert(_grant_event(self._ids, credit_id, amount, timestamp, expiration))
        self._ids.add(credit_id)

    def subtract(self, amount: int, timestamp: int) -> None:
        """Record usage at timestamp. Spending more than is available is allowed."""
        self._insert(_subtract_event(amount, timestamp))

    def get_balance(self, timestamp: int) -> int | None:
        """Return the balance at timestamp, with the None rules of GPUCredit."""
        _check_int("timestamp", timestamp)
        if timestamp in self._answers:
            return self._answers[timestamp]
        prefix = bisect_left(self._events, (timestamp, _AFTER_ALL_KINDS))
        slot = min(prefix // _SPACING, len(self._saved) - 1)
        state = self._saved[slot].copy()
        for index in range(slot * _SPACING, prefix):
            state.apply(self._events[index])
            if (index + 1) % _SPACING == 0:
                self._saved.append(state.copy())
        state.expire(timestamp)
        answer = state.report(timestamp, self._zero_is_none, self._negative_is_permanent)
        self._answers[timestamp] = answer
        self._answer_times.insert(bisect_left(self._answer_times, timestamp), timestamp)
        return answer
