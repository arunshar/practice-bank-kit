"""e015: Credit tracker with expiring credits."""

from __future__ import annotations

import heapq
import math

# An event is a tuple (time, kind, end, amount). Sorting the tuples gives time
# order, puts grants before usage at one timestamp, and puts the grant that
# expires sooner first. Arrival order therefore never changes an answer.
_GRANT = 0
_USAGE = 1


def _check_int(name: str, value: int, minimum: int | None = None) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}")


def _grant_event(amount: int, start: int, end: int) -> tuple:
    _check_int("amount", amount, 0)
    _check_int("start", start)
    _check_int("end", end, start)
    return (start, _GRANT, end, amount)


def _usage_event(amount: int, timestamp: int) -> tuple:
    _check_int("amount", amount, 0)
    _check_int("timestamp", timestamp)
    return (timestamp, _USAGE, 0, amount)


class _State:
    """The account after some prefix of the events, taken in time order."""

    def __init__(self) -> None:
        self.heap: list[tuple[int, int]] = []  # (end, remaining), remaining > 0
        self.live = 0  # sum of the remaining amounts in the heap
        self.deficit = 0  # usage that no grant has covered yet

    def expire(self, now: int) -> None:
        """Drop grants whose last valid moment is before now."""
        while self.heap and self.heap[0][0] < now:
            self.live -= heapq.heappop(self.heap)[1]

    def apply(self, event: tuple) -> None:
        time, kind, end, amount = event
        # Expire relative to THIS event. A grant that is gone by the query time
        # may still have paid for this usage.
        self.expire(time)
        if kind == _GRANT:
            repaid = min(self.deficit, amount)
            self.deficit -= repaid
            if amount > repaid:
                heapq.heappush(self.heap, (end, amount - repaid))
                self.live += amount - repaid
            return
        owed = amount
        while owed and self.heap:
            soonest, remaining = self.heap[0]
            taken = min(owed, remaining)
            owed -= taken
            self.live -= taken
            if taken == remaining:
                heapq.heappop(self.heap)
            else:
                # Same end and a smaller remainder, so the entry stays smallest.
                self.heap[0] = (soonest, remaining - taken)
        self.deficit += owed


class CreditTracker:
    """Credit account with expiring grants. Calls may arrive in any time order."""

    def __init__(self) -> None:
        self._events: list[tuple] = []

    def add_credit(self, amount: int, start: int, end: int) -> None:
        """Record credit that is valid from start through end, both included.

        Raise ValueError for a negative amount, for an end before start, or for
        a value that is not an integer. A rejected call changes nothing.
        """
        self._events.append(_grant_event(amount, start, end))

    def subtract(self, amount: int, timestamp: int) -> None:
        """Record usage at timestamp. It may exceed the available credit.

        Usage takes from the valid credit that expires earliest first. Raise
        ValueError for a negative amount or a value that is not an integer.
        """
        self._events.append(_usage_event(amount, timestamp))

    def get_credit(self, timestamp: int) -> int:
        """Return the credit available at timestamp.

        The result includes every recorded event up to and including timestamp.
        It is 0 when nothing is left and negative when usage was not covered.
        Raise ValueError when timestamp is not an integer.
        """
        _check_int("timestamp", timestamp)
        state = _State()
        for event in sorted(e for e in self._events if e[0] <= timestamp):
            state.apply(event)
        state.expire(timestamp)
        return state.live - state.deficit


class OrderedCreditTracker:
    """Credit account for usage and queries that arrive in time order.

    A subtract or get_credit call must not use a timestamp earlier than any
    previous subtract or get_credit call. A grant may start in the future, but
    its start must be later than every previous subtract or get_credit call.
    A call that breaks this raises ValueError and changes nothing.

    allow_overspend: when True, answers match CreditTracker. When False, usage
        that exceeds the available credit is refused as a whole.
    """

    def __init__(self, allow_overspend: bool = True) -> None:
        self._allow_overspend = allow_overspend
        self._state = _State()
        self._pending: list[tuple] = []  # heap of grants that have not started
        self._now: float = -math.inf

    def _advance(self, timestamp: int) -> None:
        if timestamp < self._now:
            raise ValueError("calls must not go back in time")
        self._now = timestamp
        # The tuple order matches the sort in CreditTracker, so debt is repaid
        # by the same grants in both classes.
        while self._pending and self._pending[0][0] <= timestamp:
            self._state.apply(heapq.heappop(self._pending))
        self._state.expire(timestamp)

    def add_credit(self, amount: int, start: int, end: int) -> None:
        """Record credit that is valid from start through end, both included."""
        event = _grant_event(amount, start, end)
        if start <= self._now:
            raise ValueError("start must be later than every previous usage or query")
        heapq.heappush(self._pending, event)

    def subtract(self, amount: int, timestamp: int) -> bool:
        """Use credit at timestamp, earliest expiry first. Return True if recorded.

        Return False, and take no credit, when overspending is not allowed and
        amount exceeds the available credit. A refused call still counts as a
        previous call for the time order rule.
        """
        event = _usage_event(amount, timestamp)
        self._advance(timestamp)
        if not self._allow_overspend and amount > self._state.live:
            return False
        self._state.apply(event)
        return True

    def get_credit(self, timestamp: int) -> int:
        """Return the credit available at timestamp, negative when overspent."""
        _check_int("timestamp", timestamp)
        self._advance(timestamp)
        return self._state.live - self._state.deficit
