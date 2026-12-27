"""Hotel booking with concurrent callers: base problem and practice variants."""
from __future__ import annotations

import sqlite3
import threading
from bisect import bisect_left
from collections.abc import Iterable
from contextlib import closing
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

ROOM_TAKEN = "ROOM_TAKEN"
NO_ROOM_FREE = "NO_ROOM_FREE"


@dataclass(frozen=True)
class DateRange:
    """One stay, from the day of arrival to the day of departure.

    The guest sleeps in the room from `check_in` up to the night before
    `check_out`. Raise ValueError if either value is not a plain date, or if
    `check_out` is not later than `check_in`.
    """

    check_in: date
    check_out: date

    def __post_init__(self) -> None:
        for value in (self.check_in, self.check_out):
            # datetime is a subclass of date, so it needs its own test.
            if not isinstance(value, date) or isinstance(value, datetime):
                raise ValueError(f"expected a plain date, got {value!r}")
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be later than check_in")


@dataclass(frozen=True)
class Booking:
    """A confirmed booking of one room for one customer."""

    booking_id: int
    customer_name: str
    room_id: str
    stay: DateRange


@dataclass(frozen=True)
class BookingResult:
    """The outcome of a booking call.

    On success, `booking` is the confirmed booking and `reason` is "".
    On failure, `booking` is None and `reason` says why.
    """

    booking: Booking | None
    reason: str = ""

    @property
    def ok(self) -> bool:
        """Return True if the call made a booking."""
        return self.booking is not None


def overlaps(a: DateRange, b: DateRange) -> bool:
    """Return True if the two stays share at least one night."""
    return a.check_in < b.check_out and b.check_in < a.check_out


def _clean_room_ids(room_ids: Iterable[str]) -> list[str]:
    # A bare string is iterable, but "101" must not become rooms "1" and "0".
    if isinstance(room_ids, str):
        raise ValueError("room_ids must be a collection of ids, not one string")
    rooms = list(room_ids)
    for room_id in rooms:
        if not isinstance(room_id, str) or not room_id:
            raise ValueError(f"room id must be a nonempty string, got {room_id!r}")
    if len(set(rooms)) != len(rooms):
        raise ValueError("room ids must be different from each other")
    return rooms


def _check_stay(stay: DateRange) -> None:
    if not isinstance(stay, DateRange):
        raise ValueError(f"stay must be a DateRange, got {stay!r}")


def _check_customer(customer_name: str) -> None:
    if not isinstance(customer_name, str) or not customer_name.strip():
        raise ValueError("customer name must contain a visible character")


def _check_room(room_id: str, rooms: Iterable[str]) -> None:
    if not isinstance(room_id, str) or room_id not in rooms:
        raise ValueError(f"unknown room {room_id!r}")


@dataclass
class _Room:
    """One room. `starts[i]` is the check-in of `bookings[i]`, both sorted."""

    lock: threading.Lock = field(default_factory=threading.Lock)
    starts: list[date] = field(default_factory=list)
    bookings: list[Booking] = field(default_factory=list)

    def find_slot(self, stay: DateRange) -> int | None:
        """Return the insert position, or None on a conflict. Needs the lock."""
        i = bisect_left(self.starts, stay.check_in)
        # The next booking starts on or after our arrival. It clashes if it
        # starts before we leave.
        if i < len(self.starts) and self.starts[i] < stay.check_out:
            return None
        # The previous booking starts before we arrive. It clashes if it ends
        # after we arrive. Ending on the same day is fine.
        if i > 0 and self.bookings[i - 1].stay.check_out > stay.check_in:
            return None
        return i


class HotelBookingSystem:
    """A hotel with a fixed set of rooms, safe to call from many threads.

    A slow call on one room does not hold up calls on other rooms.
    Raise ValueError if a room id is repeated or is not a nonempty string.
    """

    def __init__(self, room_ids: Iterable[str]) -> None:
        # The dict never changes after this line, so reading it needs no lock.
        self._rooms = {room_id: _Room() for room_id in _clean_room_ids(room_ids)}
        # Lock order: a room lock first, then this one. It is held briefly.
        self._registry_lock = threading.Lock()
        self._active: dict[int, Booking] = {}
        self._next_id = 1

    def check_availability(self, stay: DateRange) -> list[str]:
        """Return the ids of the rooms that are free for the whole stay.

        The ids come in the order in which the rooms were given.
        """
        _check_stay(stay)
        return [room_id for room_id in self._rooms if self.is_available(room_id, stay)]

    def is_available(self, room_id: str, stay: DateRange) -> bool:
        """Return True if the room is free for the whole stay.

        Raise ValueError for an unknown room.
        """
        _check_room(room_id, self._rooms)
        _check_stay(stay)
        room = self._rooms[room_id]
        with room.lock:
            return room.find_slot(stay) is not None

    def book_room(self, customer_name: str, room_id: str, stay: DateRange) -> BookingResult:
        """Book the room and return a result that holds the booking.

        Return a failed result with the reason ROOM_TAKEN if any night is taken.
        Raise ValueError for an unknown room or a blank customer name.
        """
        _check_customer(customer_name)
        _check_room(room_id, self._rooms)
        _check_stay(stay)
        room = self._rooms[room_id]
        # The check and the insert happen under one hold of the room's lock.
        with room.lock:
            slot = room.find_slot(stay)
            if slot is None:
                return BookingResult(None, ROOM_TAKEN)
            with self._registry_lock:
                booking = Booking(self._next_id, customer_name, room_id, stay)
                self._next_id += 1
                self._active[booking.booking_id] = booking
            room.starts.insert(slot, stay.check_in)
            room.bookings.insert(slot, booking)
            return BookingResult(booking)

    def bookings_for_room(self, room_id: str) -> list[Booking]:
        """Return a new list of the room's active bookings, earliest first.

        Raise ValueError for an unknown room.
        """
        _check_room(room_id, self._rooms)
        room = self._rooms[room_id]
        with room.lock:
            return list(room.bookings)

    def book_any_room(
        self, customer_name: str, room_ids: Iterable[str], stay: DateRange
    ) -> BookingResult:
        """Book the first free room in `room_ids` and return the result.

        Return a failed result with the reason NO_ROOM_FREE if every listed
        room is taken. Raise ValueError if the list is empty, repeats an id or
        names an unknown room.
        """
        candidates = _clean_room_ids(room_ids)
        if not candidates:
            raise ValueError("room_ids must name at least one room")
        for room_id in candidates:
            _check_room(room_id, self._rooms)
        # Each attempt is atomic, so losing a race just means trying the next.
        for room_id in candidates:
            result = self.book_room(customer_name, room_id, stay)
            if result.ok:
                return result
        return BookingResult(None, NO_ROOM_FREE)

    def cancel_booking(self, booking_id: int) -> bool:
        """Cancel an active booking and return True.

        Return False if no active booking has this id.
        """
        # True equals 1 as a dict key, but it is not a booking id.
        if type(booking_id) is not int:
            return False
        with self._registry_lock:
            booking = self._active.get(booking_id)
        if booking is None:
            return False
        room = self._rooms[booking.room_id]
        with room.lock:
            # Two callers may cancel the same id. Only one of them gets it here.
            with self._registry_lock:
                if self._active.pop(booking_id, None) is None:
                    return False
            # Check-in dates in one room are all different, so this is exact.
            i = bisect_left(room.starts, booking.stay.check_in)
            del room.starts[i]
            del room.bookings[i]
            return True


class SimpleHotelBookingSystem:
    """The shortest build, with the same results as HotelBookingSystem.

    It is safe to call from many threads.
    """

    def __init__(self, room_ids: Iterable[str]) -> None:
        self._rooms = _clean_room_ids(room_ids)
        self._lock = threading.Lock()  # one lock for the whole hotel
        self._bookings: list[Booking] = []

    def _is_free(self, room_id: str, stay: DateRange) -> bool:
        return not any(
            b.room_id == room_id and overlaps(b.stay, stay) for b in self._bookings
        )

    def check_availability(self, stay: DateRange) -> list[str]:
        """Return the ids of the free rooms, in the order they were given."""
        _check_stay(stay)
        with self._lock:
            return [room_id for room_id in self._rooms if self._is_free(room_id, stay)]

    def is_available(self, room_id: str, stay: DateRange) -> bool:
        """Return True if the room is free for the whole stay."""
        _check_room(room_id, self._rooms)
        _check_stay(stay)
        with self._lock:
            return self._is_free(room_id, stay)

    def book_room(self, customer_name: str, room_id: str, stay: DateRange) -> BookingResult:
        """Book the room, or return a failed result with ROOM_TAKEN."""
        _check_customer(customer_name)
        _check_room(room_id, self._rooms)
        _check_stay(stay)
        with self._lock:
            if not self._is_free(room_id, stay):
                return BookingResult(None, ROOM_TAKEN)
            booking = Booking(len(self._bookings) + 1, customer_name, room_id, stay)
            self._bookings.append(booking)
            return BookingResult(booking)

    def bookings_for_room(self, room_id: str) -> list[Booking]:
        """Return a new list of the room's bookings, earliest first."""
        _check_room(room_id, self._rooms)
        with self._lock:
            found = [b for b in self._bookings if b.room_id == room_id]
        return sorted(found, key=lambda b: b.stay.check_in)


class NoWaitHotelBookingSystem:
    """Same results as HotelBookingSystem, without waiting on slow callers.

    A caller that is slow to examine a room does not hold up any other caller,
    even one that wants the same room.
    """

    def __init__(self, room_ids: Iterable[str]) -> None:
        # Each room maps to an immutable tuple of bookings sorted by check-in.
        # A commit swaps in a new tuple object, so the object acts as a version.
        self._rooms: dict[str, tuple[Booking, ...]] = {
            room_id: () for room_id in _clean_room_ids(room_ids)
        }
        self._lock = threading.Lock()  # held only for a few constant-time steps
        self._next_id = 1

    def _snapshot(self, room_id: str) -> tuple[Booking, ...]:
        with self._lock:
            return self._rooms[room_id]

    @staticmethod
    def _is_free(bookings: tuple[Booking, ...], stay: DateRange) -> bool:
        return not any(overlaps(b.stay, stay) for b in bookings)

    def check_availability(self, stay: DateRange) -> list[str]:
        """Return the ids of the free rooms, in the order they were given."""
        _check_stay(stay)
        return [r for r in self._rooms if self._is_free(self._snapshot(r), stay)]

    def is_available(self, room_id: str, stay: DateRange) -> bool:
        """Return True if the room is free for the whole stay."""
        _check_room(room_id, self._rooms)
        _check_stay(stay)
        return self._is_free(self._snapshot(room_id), stay)

    def book_room(self, customer_name: str, room_id: str, stay: DateRange) -> BookingResult:
        """Book the room, or return a failed result with ROOM_TAKEN."""
        _check_customer(customer_name)
        _check_room(room_id, self._rooms)
        _check_stay(stay)
        with self._lock:
            booking = Booking(self._next_id, customer_name, room_id, stay)
            self._next_id += 1
        while True:
            before = self._snapshot(room_id)
            # All the slow work happens here, with no lock held.
            if not self._is_free(before, stay):
                return BookingResult(None, ROOM_TAKEN)
            after = tuple(sorted(before + (booking,), key=lambda b: b.stay.check_in))
            with self._lock:
                # Commit only if nobody changed this room since the snapshot.
                if self._rooms[room_id] is before:
                    self._rooms[room_id] = after
                    return BookingResult(booking)
            # Another caller committed first, so look at the room again.

    def bookings_for_room(self, room_id: str) -> list[Booking]:
        """Return a new list of the room's bookings, earliest first."""
        _check_room(room_id, self._rooms)
        return list(self._snapshot(room_id))


_SCHEMA = """
CREATE TABLE IF NOT EXISTS bookings (
    booking_id    INTEGER PRIMARY KEY,
    customer_name TEXT NOT NULL,
    room_id       TEXT NOT NULL,
    check_in      TEXT NOT NULL,
    check_out     TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS room_nights (
    room_id    TEXT NOT NULL,
    night      TEXT NOT NULL,
    booking_id INTEGER NOT NULL,
    PRIMARY KEY (room_id, night)
);
"""


class SqliteHotelBookingSystem:
    """Same results as HotelBookingSystem, with bookings kept in a SQLite file.

    Several objects may open the same `path`, from any thread or process, and
    they never double book a room. Each object reports on its own `room_ids`.
    Raise ValueError if `path` is "" or ":memory:", which name no shared file.
    """

    def __init__(self, path: str, room_ids: Iterable[str]) -> None:
        # SQLite would give every connection its own private, empty database.
        if path in ("", ":memory:"):
            raise ValueError("path must name a file that can be shared")
        self._path = path
        self._rooms = _clean_room_ids(room_ids)
        with closing(self._connect()) as db:
            db.executescript(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        # One connection per call keeps threads apart. isolation_level=None
        # means that this code writes BEGIN and COMMIT itself.
        return sqlite3.connect(self._path, timeout=30, isolation_level=None)

    def check_availability(self, stay: DateRange) -> list[str]:
        """Return the ids of the free rooms, in the order they were given."""
        _check_stay(stay)
        with closing(self._connect()) as db:
            # ISO dates have a fixed width, so text order equals date order.
            rows = db.execute(
                "SELECT DISTINCT room_id FROM bookings WHERE check_in < ? AND check_out > ?",
                (stay.check_out.isoformat(), stay.check_in.isoformat()),
            )
            taken = {room_id for (room_id,) in rows}
        return [room_id for room_id in self._rooms if room_id not in taken]

    def is_available(self, room_id: str, stay: DateRange) -> bool:
        """Return True if the room is free for the whole stay."""
        _check_room(room_id, self._rooms)
        return room_id in self.check_availability(stay)

    def book_room(self, customer_name: str, room_id: str, stay: DateRange) -> BookingResult:
        """Book the room, or return a failed result with ROOM_TAKEN."""
        _check_customer(customer_name)
        _check_room(room_id, self._rooms)
        _check_stay(stay)
        length = (stay.check_out - stay.check_in).days
        with closing(self._connect()) as db:
            db.execute("BEGIN IMMEDIATE")  # take the write lock at the start
            try:
                booking_id = db.execute(
                    "INSERT INTO bookings (customer_name, room_id, check_in, check_out)"
                    " VALUES (?, ?, ?, ?)",
                    (customer_name, room_id, stay.check_in.isoformat(), stay.check_out.isoformat()),
                ).lastrowid
                db.executemany(
                    "INSERT INTO room_nights VALUES (?, ?, ?)",
                    (
                        (room_id, (stay.check_in + timedelta(days=i)).isoformat(), booking_id)
                        for i in range(length)
                    ),
                )
            except sqlite3.IntegrityError:
                # The primary key refused a night that is already taken.
                db.execute("ROLLBACK")
                return BookingResult(None, ROOM_TAKEN)
            db.execute("COMMIT")
        return BookingResult(Booking(booking_id, customer_name, room_id, stay))

    def bookings_for_room(self, room_id: str) -> list[Booking]:
        """Return a new list of the room's bookings, earliest first."""
        _check_room(room_id, self._rooms)
        with closing(self._connect()) as db:
            rows = db.execute(
                "SELECT booking_id, customer_name, check_in, check_out FROM bookings"
                " WHERE room_id = ? ORDER BY check_in",
                (room_id,),
            ).fetchall()
        return [
            Booking(i, name, room_id, DateRange(date.fromisoformat(a), date.fromisoformat(b)))
            for i, name, a, b in rows
        ]
