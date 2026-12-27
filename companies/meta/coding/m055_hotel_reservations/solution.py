"""Hotel reservations in four levels: booking, ranking, revenue, moving and merging."""
# Every room keeps its live stays in a list sorted by start time. The stays in one room
# never overlap, so a new stay can only collide with its two neighbors in that list.
# Money is summed in units of (price * time) and divided by the day length only once.
from __future__ import annotations

import heapq
from bisect import bisect_left, insort
from collections.abc import Iterable
from dataclasses import dataclass

DAY_SECONDS = 86_400


def _check_int(name: str, value: int, minimum: int) -> None:
    """Reject bools, non-integers and values below the minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _check_id(name: str, value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")


# (start, end, booking id). The end is exclusive. Starts are unique within a room.
_Stay = tuple[int, int, str]


@dataclass
class _Booking:
    room_id: str
    guest_id: str
    start: int
    end: int
    weekday_rate: int  # the rates are frozen when the booking is made
    weekend_rate: int
    canceled: bool = False


class HotelSystem:
    """An in-memory hotel that books, ranks, prices, moves and merges stays."""

    def __init__(self, day_length: int = DAY_SECONDS,
                 weekend_days: Iterable[int] = (5, 6)) -> None:
        """Set the length of one day and the day numbers (0 to 6) that are weekend."""
        _check_int("day_length", day_length, 1)
        days = list(weekend_days)
        for day in days:
            _check_int("weekend day", day, 0)
            if day > 6:
                raise ValueError(f"weekend day must be at most 6, got {day}")
        self._day = day_length
        self._weekend = frozenset(days)
        self._weekday_rate = 0
        self._weekend_rate = 0
        self._bookings: dict[str, _Booking] = {}
        self._rooms: dict[str, list[_Stay]] = {}  # live stays, sorted by start
        self._nights: dict[str, int] = {}         # a counter that never goes down

    # ------------------------------------------------------------ level 1
    def book_room(self, timestamp: int, room_id: str, guest_id: str,
                  nights: int) -> tuple[str, int] | None:
        """Book the room from `timestamp` for `nights` nights.

        Return (booking id, total price), or None when the stay overlaps another one."""
        _check_int("timestamp", timestamp, 0)
        _check_id("room_id", room_id)
        _check_id("guest_id", guest_id)
        _check_int("nights", nights, 1)
        end = timestamp + nights * self._day
        if self._conflicts(room_id, timestamp, end):
            return None
        booking_id = f"booking{len(self._bookings) + 1}"
        booking = _Booking(room_id, guest_id, timestamp, end,
                           self._weekday_rate, self._weekend_rate)
        self._bookings[booking_id] = booking
        insort(self._rooms.setdefault(room_id, []), (timestamp, end, booking_id))
        self._nights[guest_id] = self._nights.get(guest_id, 0) + nights
        return booking_id, self._earned_until(booking, end) // self._day

    def cancel_booking(self, booking_id: str) -> bool:
        """Cancel the booking. Return False when it is unknown or already canceled."""
        _check_id("booking_id", booking_id)
        booking = self._bookings.get(booking_id)
        if booking is None or booking.canceled:
            return False
        self._remove_stay(booking)
        booking.canceled = True
        return True

    def get_room_status(self, timestamp: int, room_id: str) -> str | None:
        """Return the id of the guest who holds the room at `timestamp`, or None."""
        _check_int("timestamp", timestamp, 0)
        _check_id("room_id", room_id)
        stays = self._rooms.get(room_id, [])
        index = bisect_left(stays, (timestamp + 1,)) - 1  # last start <= timestamp
        if index >= 0 and timestamp < stays[index][1]:
            return self._bookings[stays[index][2]].guest_id
        return None

    # ------------------------------------------------------------ level 2
    def top_guests(self, n: int) -> list[str]:
        """Return up to `n` entries like "ana(5)": most booked nights first, then id."""
        _check_int("n", n, 0)
        best = heapq.nsmallest(n, self._nights.items(), key=lambda kv: (-kv[1], kv[0]))
        return [f"{guest}({total})" for guest, total in best]

    # ------------------------------------------------------------ level 3
    def set_rate(self, weekday_rate: int, weekend_rate: int) -> None:
        """Set the price of a weekday night and a weekend night for later bookings."""
        _check_int("weekday_rate", weekday_rate, 0)
        _check_int("weekend_rate", weekend_rate, 0)
        self._weekday_rate = weekday_rate
        self._weekend_rate = weekend_rate

    def get_revenue(self, start: int, end: int) -> int:
        """Return the money earned from `start` up to but not including `end`.

        Partial nights count in proportion. The exact sum is rounded down once."""
        _check_int("start", start, 0)
        _check_int("end", end, start)
        total = 0
        for stays in self._rooms.values():
            index = bisect_left(stays, (start,))
            if index and stays[index - 1][1] > start:
                index -= 1  # this stay began before the window and reaches into it
            while index < len(stays) and stays[index][0] < end:
                booking = self._bookings[stays[index][2]]
                total += self._earned_until(booking, end) - self._earned_until(booking, start)
                index += 1
        return total // self._day

    # ------------------------------------------------------------ level 4
    def move_booking(self, booking_id: str, room_id: str) -> bool:
        """Move the booking to `room_id`.

        Return False, with no change, when the booking is unknown or canceled, or when
        its stay overlaps another stay in that room."""
        _check_id("booking_id", booking_id)
        _check_id("room_id", room_id)
        booking = self._bookings.get(booking_id)
        if booking is None or booking.canceled:
            return False
        if booking.room_id == room_id:
            return True  # a stay does not conflict with itself
        if self._conflicts(room_id, booking.start, booking.end):
            return False
        self._remove_stay(booking)
        booking.room_id = room_id
        insort(self._rooms.setdefault(room_id, []),
               (booking.start, booking.end, booking_id))
        return True

    def merge_room_history(self, room1: str, room2: str) -> bool:
        """Move every booking of `room2` into `room1`.

        Return False, with no change, when the ids are equal or any stays overlap."""
        _check_id("room1", room1)
        _check_id("room2", room2)
        if room1 == room2:
            return False
        moved = self._rooms.get(room2, [])
        if not moved:
            return True
        merged = list(heapq.merge(self._rooms.get(room1, []), moved))
        # After sorting by start, any overlap shows up between two neighbors.
        if any(left[1] > right[0] for left, right in zip(merged, merged[1:])):
            return False
        for _, _, booking_id in moved:
            self._bookings[booking_id].room_id = room1
        self._rooms[room1] = merged
        del self._rooms[room2]
        return True

    # ------------------------------------------------------------ helpers
    def _conflicts(self, room_id: str, start: int, end: int) -> bool:
        stays = self._rooms.get(room_id, [])
        index = bisect_left(stays, (start,))  # first stay that starts at or after start
        if index < len(stays) and stays[index][0] < end:
            return True
        return index > 0 and stays[index - 1][1] > start

    def _remove_stay(self, booking: _Booking) -> None:
        stays = self._rooms[booking.room_id]
        del stays[bisect_left(stays, (booking.start,))]  # starts are unique in a room
        if not stays:
            del self._rooms[booking.room_id]  # an empty room needs no entry

    def _earned_until(self, booking: _Booking, time: int) -> int:
        """Money earned by `time`, multiplied by the day length to stay an integer."""
        elapsed = min(max(time, booking.start), booking.end) - booking.start
        full_nights, rest = divmod(elapsed, self._day)
        first_day = booking.start // self._day

        def is_weekend(night: int) -> bool:
            return (first_day + night) % 7 in self._weekend

        weeks, extra = divmod(full_nights, 7)
        weekend_nights = weeks * len(self._weekend) + sum(map(is_weekend, range(extra)))
        earned = self._day * (weekend_nights * booking.weekend_rate
                              + (full_nights - weekend_nights) * booking.weekday_rate)
        rate = booking.weekend_rate if is_weekend(full_nights) else booking.weekday_rate
        return earned + rest * rate
