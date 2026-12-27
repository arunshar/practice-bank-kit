"""m131: Accept or reject reservations for rental cars.

Every date range is closed: it holds its pickup day, its drop-off day and all
days between them. Two ranges overlap when they share at least one day.
"""
from __future__ import annotations

import sys
from bisect import bisect_left, bisect_right
from datetime import date

Request = tuple[str, str, str]  # (id, pickup date, drop-off date)

_ASCII_DIGITS = frozenset("0123456789")


def parse_day(text: str) -> int:
    """Return the day number of a date written as YYYY-MM-DD.

    Consecutive days have consecutive numbers. Raise ValueError unless the
    text has exactly this shape, with ASCII digits, and names a real date.
    """
    parts = text.split("-")
    if [len(p) for p in parts] != [4, 2, 2] or not set("".join(parts)) <= _ASCII_DIGITS:
        raise ValueError(f"not a YYYY-MM-DD date: {text!r}")
    year, month, day = map(int, parts)
    return date(year, month, day).toordinal()  # rejects dates such as 02-30


def _parse_range(pickup: str, dropoff: str) -> tuple[int, int]:
    """Return (first day, last day), or raise ValueError for a bad range."""
    first, last = parse_day(pickup), parse_day(dropoff)
    if first > last:
        raise ValueError("pickup date must not be after the drop-off date")
    return first, last


class RentalCar:
    """The accepted reservations of one car, which never share a day."""

    def __init__(self) -> None:
        # Reservation i covers _starts[i] through _ends[i]. They are disjoint
        # and sorted by first day, so the last days are sorted as well.
        self._starts: list[int] = []
        self._ends: list[int] = []

    def request(self, pickup: str, dropoff: str) -> bool:
        """Hold the car for these days and return True if all of them are free.

        Otherwise return False and change nothing. Raise ValueError for a
        malformed date or a pickup after the drop-off.
        """
        first, last = _parse_range(pickup, dropoff)
        # Reservations before i begin on or before `first`.
        i = bisect_right(self._starts, first)
        if i > 0 and self._ends[i - 1] >= first:
            return False  # the earlier neighbor still has the car on `first`
        if i < len(self._starts) and self._starts[i] <= last:
            return False  # the later neighbor picks up on or before `last`
        self._starts.insert(i, first)
        self._ends.insert(i, last)
        return True

    def cancel(self, pickup: str, dropoff: str) -> bool:
        """Release the reservation with exactly these dates and return True.

        Return False and change nothing if there is none. Raise ValueError for
        a malformed date or a pickup after the drop-off.
        """
        first, last = _parse_range(pickup, dropoff)
        i = bisect_left(self._starts, first)
        if i == len(self._starts) or (self._starts[i], self._ends[i]) != (first, last):
            return False
        del self._starts[i]
        del self._ends[i]
        return True


def decide_reservations(requests: list[Request]) -> list[tuple[str, bool]]:
    """Return (id, accepted) for every request, in input order.

    A request is accepted when it shares no day with any request accepted
    before it. Raise ValueError, before deciding anything, if an id repeats,
    a date is malformed or a pickup is after its drop-off.
    """
    seen: set[str] = set()
    for request_id, pickup, dropoff in requests:
        if request_id in seen:
            raise ValueError(f"repeated id: {request_id!r}")
        seen.add(request_id)
        _parse_range(pickup, dropoff)
    car = RentalCar()
    return [(request_id, car.request(a, b)) for request_id, a, b in requests]


def _check_fleet_size(cars: int) -> None:
    """Raise ValueError unless cars is a whole number of at least 1."""
    if isinstance(cars, bool) or not isinstance(cars, int) or cars < 1:
        raise ValueError("there must be a whole number of cars, at least one")


class AssignedFleet:
    """Several identical cars, where an accepted request is given a car at once."""

    def __init__(self, cars: int) -> None:
        """Start with cars numbered 1 to `cars`. Raise ValueError if cars < 1."""
        _check_fleet_size(cars)
        self._cars = [RentalCar() for _ in range(cars)]

    def request(self, pickup: str, dropoff: str) -> int | None:
        """Return the number of the car given to this request, or None.

        The lowest-numbered car that is free on all the days is chosen, and it
        is never changed later. Raise ValueError for a bad date range.
        """
        _parse_range(pickup, dropoff)
        for number, car in enumerate(self._cars, start=1):
            if car.request(pickup, dropoff):
                return number
        return None


class FlexibleFleet:
    """Several identical cars, where cars are handed out only at pickup time."""

    def __init__(self, cars: int) -> None:
        """Start with `cars` cars. Raise ValueError if cars < 1."""
        _check_fleet_size(cars)
        self._cars = cars
        # _busy[i] cars are booked from day _points[i] up to the day before
        # _points[i + 1]. Day 0 is below every real day number.
        self._points: list[int] = [0]
        self._busy: list[int] = [0]

    def request(self, pickup: str, dropoff: str) -> bool:
        """Accept and return True if no day would need more cars than exist.

        Otherwise return False and change nothing. Raise ValueError for a bad
        date range.
        """
        first, last = _parse_range(pickup, dropoff)
        low = bisect_right(self._points, first) - 1
        high = bisect_right(self._points, last)
        if max(self._busy[low:high]) >= self._cars:
            return False
        start = self._split(first)
        stop = self._split(last + 1)
        for i in range(start, stop):
            self._busy[i] += 1
        return True

    def _split(self, day: int) -> int:
        """Make sure a step begins on `day`, and return its index."""
        i = bisect_left(self._points, day)
        if i == len(self._points) or self._points[i] != day:
            self._points.insert(i, day)
            self._busy.insert(i, self._busy[i - 1])
        return i


def solve(text: str) -> str:
    """Answer the text form of the base problem.

    The input holds n and then n triples "id pickup dropoff". Return n lines
    "id accept" or "id reject" joined by newlines. Raise ValueError if the
    input is malformed.
    """
    tokens = text.split()
    # str.isdigit alone would also accept digits outside ASCII.
    if not tokens or not set(tokens[0]) <= _ASCII_DIGITS:
        raise ValueError("the input must start with the number of requests")
    n = int(tokens[0])
    if len(tokens) != 1 + 3 * n:
        raise ValueError("the input must hold exactly n requests")
    requests = [(tokens[i], tokens[i + 1], tokens[i + 2]) for i in range(1, len(tokens), 3)]
    return "\n".join(
        f"{request_id} {'accept' if ok else 'reject'}"
        for request_id, ok in decide_reservations(requests)
    )


if __name__ == "__main__":
    output = solve(sys.stdin.read())
    if output:
        print(output)
