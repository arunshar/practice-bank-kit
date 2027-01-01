"""p112: earliest arrival time from bus timetables.

All buses of one route need the same time between stops, so they never
overtake each other. Two facts follow. Being at a stop earlier is never worse,
and the first bus of a route to leave a stop is also the first at every later
stop of that route.
"""

from __future__ import annotations

import heapq
from bisect import bisect_left
from dataclasses import dataclass
from typing import Callable, Iterable, NamedTuple, Optional, Sequence

Leg = tuple[str, str, int, int]  # (from stop, to stop, departure, arrival)


@dataclass(frozen=True)
class BusRoute:
    """One bus route. All buses on it need the same time between stops.

    stops: the names of the stops in driving order, at least two.
    travel: travel[i] is the time from stops[i] to stops[i + 1].
    departures: the times at which a bus leaves stops[0], in any order.
    waits: waits[i] is how long a bus stands at stops[i + 1]. An empty
        sequence means that buses do not stand at the stops between the ends.
    """

    stops: Sequence[str]
    travel: Sequence[int]
    departures: Sequence[int]
    waits: Sequence[int] = ()


class Ride(NamedTuple):
    """One uninterrupted ride on one bus."""

    route: int
    board_stop: str
    board_time: int
    exit_stop: str
    exit_time: int


class _Line(NamedTuple):
    """A route with stop numbers, and with offsets from the first departure."""

    stops: list[int]
    arrive: list[int]
    leave: list[int]
    departures: list[int]


# Given sorted departures and a bound, return the first departure >= bound.
_NextBus = Callable[[list[int], int], Optional[int]]


def _check_time(name: str, value: object) -> None:
    """Raise ValueError unless value is an integer (not a bool) of at least 0."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be an integer of at least 0, got {value!r}")


def _next_once(departures: list[int], bound: int) -> Optional[int]:
    i = bisect_left(departures, bound)
    return departures[i] if i < len(departures) else None


def _compile(routes: Iterable[BusRoute]) -> tuple[dict[str, int], list[_Line]]:
    """Check the routes, number the stops and turn durations into offsets."""
    ids: dict[str, int] = {}
    lines: list[_Line] = []
    for route in routes:
        count = len(route.stops)
        if count < 2 or len(route.travel) != count - 1:
            raise ValueError("a route needs two or more stops and one travel time per gap")
        waits = list(route.waits) or [0] * (count - 2)
        if len(waits) != count - 2:
            raise ValueError("waits needs one entry per stop between the two ends")
        for name, values in (("travel time", route.travel), ("wait", waits),
                             ("departure", route.departures)):
            for value in values:
                _check_time(name, value)
        arrive, leave = [0], [0]
        for travel, wait in zip(route.travel, waits + [0]):
            arrive.append(leave[-1] + travel)
            leave.append(arrive[-1] + wait)
        stops = [ids.setdefault(stop, len(ids)) for stop in route.stops]
        lines.append(_Line(stops, arrive, leave, sorted(route.departures)))
    return ids, lines


class TripPlanner:
    """Answer many questions about one fixed timetable."""

    def __init__(self, routes: Iterable[BusRoute]) -> None:
        self._ids, self._lines = _compile(routes)
        self._names = list(self._ids)
        # _boarding[s] lists the (line, position) pairs at which a bus leaves s.
        self._boarding: list[list[tuple[int, int]]] = [[] for _ in self._ids]
        for number, line in enumerate(self._lines):
            for position, stop in enumerate(line.stops[:-1]):
                self._boarding[stop].append((number, position))

    def earliest_arrival(
        self, start_location: str, end_location: str, departure_time: int
    ) -> Optional[int]:
        """Return the earliest arrival time, or None when no trip exists."""
        return self._search(start_location, end_location, departure_time, _next_once)[0]

    def earliest_trip(
        self, start_location: str, end_location: str, departure_time: int
    ) -> Optional[list[Ride]]:
        """Return the rides of one trip that arrives as early as possible.

        Return [] when the two locations are equal, and None when no trip exists.
        """
        arrival, came_by = self._search(
            start_location, end_location, departure_time, _next_once
        )
        if arrival is None:
            return None
        rides: list[Ride] = []
        last_bus: Optional[tuple[int, int, int]] = None
        name = end_location
        while name != start_location:
            number, position, bus = came_by[self._ids[name]]
            line = self._lines[number]
            name = self._names[line.stops[position]]
            ride = Ride(number, name, bus + line.leave[position],
                        self._names[line.stops[position + 1]],
                        bus + line.arrive[position + 1])
            if last_bus == (number, position + 1, bus):
                # The same bus goes on, so the two parts are one ride.
                later = rides.pop()
                ride = ride._replace(exit_stop=later.exit_stop, exit_time=later.exit_time)
            rides.append(ride)
            last_bus = (number, position, bus)
        return rides[::-1]

    def _search(
        self, start: str, end: str, time: int, next_bus: _NextBus
    ) -> tuple[Optional[int], dict[int, tuple[int, int, int]]]:
        """Settle stops in order of their earliest arrival time.

        Also return, for each stop reached, the (line, position, departure of
        the bus from its first stop) that brought the rider there.
        """
        _check_time("departure_time", time)
        came_by: dict[int, tuple[int, int, int]] = {}
        if start == end:
            return time, came_by
        if start not in self._ids or end not in self._ids:
            return None, came_by
        source, target = self._ids[start], self._ids[end]
        best = {source: time}
        settled: set[int] = set()
        heap = [(time, source)]
        while heap:
            now, stop = heapq.heappop(heap)
            if stop in settled:
                continue
            if stop == target:
                return now, came_by
            settled.add(stop)
            for number, position in self._boarding[stop]:
                line = self._lines[number]
                # A bus that left the first stop at d leaves here at d + offset.
                bus = next_bus(line.departures, now - line.leave[position])
                if bus is None:
                    continue
                there = line.stops[position + 1]
                arrival = bus + line.arrive[position + 1]
                if there not in best or arrival < best[there]:
                    best[there] = arrival
                    came_by[there] = (number, position, bus)
                    heapq.heappush(heap, (arrival, there))
        return None, came_by


def earliest_arrival(
    routes: Iterable[BusRoute],
    start_location: str,
    end_location: str,
    departure_time: int,
) -> Optional[int]:
    """Return the earliest time at which the rider can be at end_location.

    The rider is at start_location from departure_time on. Return None when no
    trip exists, and departure_time when the two locations are equal. Raise
    ValueError for a malformed route or a bad time.
    """
    return TripPlanner(routes).earliest_arrival(
        start_location, end_location, departure_time
    )


def earliest_arrival_daily(
    routes: Iterable[BusRoute],
    start_location: str,
    end_location: str,
    departure_time: int,
    day_length: int = 1440,
) -> Optional[int]:
    """Return the earliest arrival time when every bus runs again each day.

    Every departure lies in 0..day_length-1. The result counts on from the same
    midnight as departure_time, so it can be larger than day_length. Raise
    ValueError for bad input.
    """
    _check_time("day_length", day_length)
    if day_length == 0:
        raise ValueError("day_length must be at least 1")
    routes = list(routes)
    planner = TripPlanner(routes)
    if any(d >= day_length for route in routes for d in route.departures):
        raise ValueError("every departure must lie before day_length")

    def next_bus(departures: list[int], bound: int) -> Optional[int]:
        if not departures:
            return None
        # A negative bound selects a bus that left on an earlier day.
        day, minute = divmod(bound, day_length)
        today = _next_once(departures, minute)
        if today is None:
            return (day + 1) * day_length + departures[0]
        return day * day_length + today

    return planner._search(start_location, end_location, departure_time, next_bus)[0]


def earliest_arrival_limited(
    routes: Iterable[BusRoute],
    start_location: str,
    end_location: str,
    departure_time: int,
    max_changes: int,
) -> Optional[int]:
    """Return the earliest arrival time with at most max_changes changes of bus.

    Return None when no such trip exists. Raise ValueError for bad input.
    """
    ids, lines = _compile(routes)
    _check_time("departure_time", departure_time)
    _check_time("max_changes", max_changes)
    if start_location == end_location:
        return departure_time
    if start_location not in ids or end_location not in ids:
        return None
    best: list[Optional[int]] = [None] * len(ids)  # with the buses used so far
    best[ids[start_location]] = departure_time
    for _ in range(max_changes + 1):
        # Read the old row and write a new one, so a round adds one bus only.
        updated = best[:]
        for line in lines:
            bus: Optional[int] = None  # the bus that the rider sits in
            for position, stop in enumerate(line.stops):
                if bus is not None:
                    arrival = bus + line.arrive[position]
                    known = updated[stop]
                    if known is None or arrival < known:
                        updated[stop] = arrival
                ready = best[stop]
                if ready is not None and position + 1 < len(line.stops):
                    caught = _next_once(line.departures, ready - line.leave[position])
                    # An earlier bus stays ahead for the rest of the route.
                    if caught is not None and (bus is None or caught < bus):
                        bus = caught
        if updated == best:
            break
        best = updated
    return best[ids[end_location]]


def earliest_arrival_by_legs(
    legs: Iterable[Leg],
    start_location: str,
    end_location: str,
    departure_time: int,
) -> Optional[int]:
    """Return the earliest arrival time when every leg has its own two times.

    A leg is (from stop, to stop, departure, arrival), and a later leg may be
    faster. Return None when no trip exists. Raise ValueError for bad input.
    """
    _check_time("departure_time", departure_time)
    leaving: dict[str, list[tuple[int, int, str]]] = {}
    for leg in legs:
        if not isinstance(leg, (tuple, list)) or len(leg) != 4:
            raise ValueError(f"a leg needs four entries, got {leg!r}")
        origin, destination, departs, arrives = leg
        _check_time("departure", departs)
        _check_time("arrival", arrives)
        if arrives < departs:
            raise ValueError("a leg must not arrive before it departs")
        leaving.setdefault(origin, []).append((departs, arrives, destination))
    for options in leaving.values():
        options.sort()

    best = {start_location: departure_time}
    settled: set[str] = set()
    heap = [(departure_time, start_location)]
    while heap:
        now, stop = heapq.heappop(heap)
        if stop == end_location:
            return now
        if stop in settled:
            continue
        settled.add(stop)
        options = leaving.get(stop, [])
        # Legs can overtake each other here, so every later leg must be tried.
        for i in range(bisect_left(options, (now,)), len(options)):
            _, arrives, destination = options[i]
            if destination not in best or arrives < best[destination]:
                best[destination] = arrives
                heapq.heappush(heap, (arrives, destination))
    return None
