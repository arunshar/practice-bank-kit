"""Ticket reservation with holds that end by themselves."""

from __future__ import annotations

import heapq
import math
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Iterable, Optional

DEFAULT_HOLD_SECONDS = 600  # 10 minutes

Clock = Callable[[], float]


class Outcome(Enum):
    """The result of a hold or a purchase request."""

    OK = "ok"
    HELD_BY_OTHER = "held by another user"
    SOLD = "sold"
    NOT_HELD = "not held by this user"
    LIMIT_REACHED = "user holds too many tickets"


@dataclass(frozen=True)
class _Hold:
    user_id: str
    quantity: int
    expires_at: float  # the hold is current while now < expires_at


def _check_id(value: str, name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a nonempty string")


def _check_int(value: int, name: str, minimum: int) -> None:
    # bool is a subclass of int, so True would otherwise pass as 1.
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


def _check_seconds(value: float) -> None:
    # The chained comparison is false for NaN too. Other number types, such as
    # Decimal, are refused because they may not add to the clock's value.
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not is_number or not 0 < value < math.inf:
        raise ValueError("hold_seconds must be a positive finite number")


class _LatestTime:
    """Reads a clock and never goes backward."""

    def __init__(self, clock: Clock) -> None:
        self._clock = clock
        self._latest = -math.inf

    def now(self) -> float:
        self._latest = max(self._latest, self._clock())
        return self._latest


class TicketOffice:
    """Sells numbered tickets. A hold lasts hold_seconds unless it is bought."""

    def __init__(
        self,
        ticket_ids: Iterable[str],
        *,
        hold_seconds: float = DEFAULT_HOLD_SECONDS,
        max_held: Optional[int] = None,
        clock: Clock = time.monotonic,
    ) -> None:
        """Put every ticket on sale. Raise ValueError for invalid arguments."""
        _check_seconds(hold_seconds)
        if max_held is not None:
            _check_int(max_held, "max_held", 1)
        self._free: set[str] = set()
        for ticket_id in ticket_ids:
            _check_id(ticket_id, "ticket_id")
            if ticket_id in self._free:
                raise ValueError(f"duplicate ticket_id: {ticket_id!r}")
            self._free.add(ticket_id)
        # Every ticket is in exactly one of _free, _holds and _sold.
        # All holds last equally long, so placement order is expiry order.
        self._holds: OrderedDict[str, _Hold] = OrderedDict()
        self._sold: dict[str, str] = {}  # ticket id -> buyer
        self._held_count: dict[str, int] = {}  # user id -> current holds
        self._hold_seconds = hold_seconds
        self._max_held = max_held
        self._time = _LatestTime(clock)
        self._lock = threading.Lock()

    def hold(self, user_id: str, ticket_id: str) -> Outcome:
        """Return OK if the user now has a current hold on the ticket.

        Otherwise return SOLD, HELD_BY_OTHER or LIMIT_REACHED, checked in that
        order. A repeated hold by the holder returns OK and keeps its end time.
        Raise ValueError for an invalid user id or an unknown ticket id.
        """
        return self._place_hold(user_id, ticket_id, self._hold_seconds)

    def buy(self, user_id: str, ticket_id: str) -> Outcome:
        """Return OK if the user now owns the ticket.

        Otherwise return SOLD, HELD_BY_OTHER or NOT_HELD. Raise ValueError for
        an invalid user id or an unknown ticket id.
        """
        with self._lock:
            self._release_expired(self._time.now())
            self._check_request(user_id, ticket_id)
            if ticket_id in self._sold:
                is_owner = self._sold[ticket_id] == user_id
                return Outcome.OK if is_owner else Outcome.SOLD
            current = self._holds.get(ticket_id)
            if current is None:
                return Outcome.NOT_HELD
            if current.user_id != user_id:
                return Outcome.HELD_BY_OTHER
            self._remove_hold(ticket_id)
            self._sold[ticket_id] = user_id
            return Outcome.OK

    def available(self) -> set[str]:
        """Return a new set of the ticket ids that are neither held nor sold."""
        with self._lock:
            self._release_expired(self._time.now())
            return set(self._free)  # a copy, so callers cannot edit our state

    def available_count(self) -> int:
        """Return how many tickets are neither held nor sold."""
        with self._lock:
            self._release_expired(self._time.now())
            return len(self._free)

    # The methods below expect the caller to have the lock.

    def _place_hold(self, user_id: str, ticket_id: str, seconds: float) -> Outcome:
        with self._lock:
            now = self._time.now()
            self._release_expired(now)
            self._check_request(user_id, ticket_id)
            if ticket_id in self._sold:
                return Outcome.SOLD
            current = self._holds.get(ticket_id)
            if current is not None:
                is_holder = current.user_id == user_id
                return Outcome.OK if is_holder else Outcome.HELD_BY_OTHER
            held = self._held_count.get(user_id, 0)
            if self._max_held is not None and held >= self._max_held:
                return Outcome.LIMIT_REACHED
            # Build the record first, so an error here cannot lose the ticket.
            new_hold = _Hold(user_id, 1, now + seconds)
            self._free.remove(ticket_id)
            self._holds[ticket_id] = new_hold
            self._held_count[user_id] = held + 1
            self._after_hold(ticket_id)
            return Outcome.OK

    def _after_hold(self, ticket_id: str) -> None:
        """Extra bookkeeping for a new hold. The base class needs none."""

    def _release_expired(self, now: float) -> None:
        # The oldest hold is first, so stop at the first one still current.
        while self._holds:
            ticket_id, oldest = next(iter(self._holds.items()))
            if now < oldest.expires_at:
                break
            self._remove_hold(ticket_id)
            self._free.add(ticket_id)

    def _remove_hold(self, ticket_id: str) -> None:
        user_id = self._holds.pop(ticket_id).user_id
        self._held_count[user_id] -= 1
        if self._held_count[user_id] == 0:
            del self._held_count[user_id]  # do not remember idle users

    def _check_request(self, user_id: str, ticket_id: str) -> None:
        _check_id(user_id, "user_id")
        _check_id(ticket_id, "ticket_id")
        if not (
            ticket_id in self._free
            or ticket_id in self._holds
            or ticket_id in self._sold
        ):
            raise ValueError(f"unknown ticket_id: {ticket_id!r}")


class FlexibleHoldTicketOffice(TicketOffice):
    """A TicketOffice in which each hold may have its own length."""

    def __init__(
        self,
        ticket_ids: Iterable[str],
        *,
        hold_seconds: float = DEFAULT_HOLD_SECONDS,
        max_held: Optional[int] = None,
        clock: Clock = time.monotonic,
    ) -> None:
        """Put every ticket on sale. Raise ValueError for invalid arguments."""
        super().__init__(
            ticket_ids, hold_seconds=hold_seconds, max_held=max_held, clock=clock
        )
        # Placement order is no longer expiry order, so keep a heap of
        # (expires_at, ticket_id). A purchase leaves its entry behind.
        self._expiries: list[tuple[float, str]] = []

    def hold(
        self, user_id: str, ticket_id: str, hold_seconds: Optional[float] = None
    ) -> Outcome:
        """Return the same outcomes as TicketOffice.hold.

        A new hold lasts hold_seconds, or the office default when it is None.
        Raise ValueError if hold_seconds is not positive and finite.
        """
        if hold_seconds is None:
            hold_seconds = self._hold_seconds
        _check_seconds(hold_seconds)
        return self._place_hold(user_id, ticket_id, hold_seconds)

    def _after_hold(self, ticket_id: str) -> None:
        entry = (self._holds[ticket_id].expires_at, ticket_id)
        heapq.heappush(self._expiries, entry)

    def _release_expired(self, now: float) -> None:
        while self._expiries and self._expiries[0][0] <= now:
            _, ticket_id = heapq.heappop(self._expiries)
            # A bought ticket has no hold any more, so its entry is ignored.
            if ticket_id in self._holds:
                self._remove_hold(ticket_id)
                self._free.add(ticket_id)


class CountedTicketOffice:
    """Sells tickets that have no numbers, in groups of any size."""

    def __init__(
        self,
        total: int,
        *,
        hold_seconds: float = DEFAULT_HOLD_SECONDS,
        max_held: Optional[int] = None,
        clock: Clock = time.monotonic,
    ) -> None:
        """Put total tickets on sale. Raise ValueError for invalid arguments."""
        _check_int(total, "total", 0)
        _check_seconds(hold_seconds)
        if max_held is not None:
            _check_int(max_held, "max_held", 1)
        self._free = total
        self._holds: OrderedDict[int, _Hold] = OrderedDict()
        self._held_count: dict[str, int] = {}
        self._next_hold_id = 1
        self._hold_seconds = hold_seconds
        self._max_held = max_held
        self._time = _LatestTime(clock)
        self._lock = threading.Lock()

    def hold(self, user_id: str, quantity: int) -> Optional[int]:
        """Return a new hold id for quantity tickets, or None if refused.

        A request is refused when too few tickets are on sale or when the user
        would hold more than max_held. Raise ValueError for an invalid user id
        or a quantity below 1.
        """
        _check_id(user_id, "user_id")
        _check_int(quantity, "quantity", 1)
        with self._lock:
            now = self._time.now()
            self._release_expired(now)
            held = self._held_count.get(user_id, 0)
            if quantity > self._free:
                return None
            if self._max_held is not None and held + quantity > self._max_held:
                return None
            new_hold = _Hold(user_id, quantity, now + self._hold_seconds)
            hold_id = self._next_hold_id
            self._next_hold_id += 1
            self._free -= quantity
            self._held_count[user_id] = held + quantity
            self._holds[hold_id] = new_hold
            return hold_id

    def buy(self, user_id: str, hold_id: int) -> bool:
        """Return True if this call bought a current hold of this user."""
        _check_id(user_id, "user_id")
        # True and 1.0 are equal to 1 as dictionary keys, so refuse them here.
        if type(hold_id) is not int:
            return False
        with self._lock:
            self._release_expired(self._time.now())
            current = self._holds.get(hold_id)
            if current is None or current.user_id != user_id:
                return False
            self._remove_hold(hold_id)  # the tickets do not go back on sale
            return True

    def available(self) -> int:
        """Return how many tickets are neither held nor sold."""
        with self._lock:
            self._release_expired(self._time.now())
            return self._free

    def _release_expired(self, now: float) -> None:
        while self._holds:
            hold_id, oldest = next(iter(self._holds.items()))
            if now < oldest.expires_at:
                break
            self._remove_hold(hold_id)
            self._free += oldest.quantity

    def _remove_hold(self, hold_id: int) -> None:
        finished = self._holds.pop(hold_id)
        self._held_count[finished.user_id] -= finished.quantity
        if self._held_count[finished.user_id] == 0:
            del self._held_count[finished.user_id]
