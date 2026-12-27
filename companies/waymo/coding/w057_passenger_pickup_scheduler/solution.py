"""w057: one car serves pickup requests in the order they were submitted."""
from __future__ import annotations

import math
from collections import OrderedDict
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Iterable

Point = tuple[float, float]
TravelTime = Callable[[Point, Point], float]


class State(Enum):
    """Where a request is in its life."""

    PENDING = "pending"
    PICKING_UP = "picking_up"
    IN_TRANSIT = "in_transit"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class Timeline:
    """Times of one request. A time that has not happened yet is None."""

    submitted: float
    pickup_begin: float | None
    pickup_done: float | None
    dropoff: float | None


@dataclass
class _Request:
    """One passenger request and its progress."""

    request_id: int
    pickup: Point
    dropoff: Point
    submitted_at: float
    state: State = State.PENDING
    # Planned times. They are fixed when service begins.
    begin_at: float | None = None
    pickup_at: float | None = None
    dropoff_at: float | None = None


def _is_number(value: object) -> bool:
    """Return True for a finite int or float that is not a bool."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    # Every int is finite, and a huge int would overflow math.isfinite.
    return isinstance(value, int) or math.isfinite(value)


def _check_point(point: object) -> None:
    if not (isinstance(point, tuple) and len(point) == 2
            and all(_is_number(v) for v in point)):
        raise ValueError(f"a point must be a tuple of two finite numbers: {point!r}")


class Car:
    """The vehicle: where it last stopped and how long a drive takes."""

    def __init__(self, travel_time: TravelTime, position: Point) -> None:
        _check_point(position)
        self.position = position
        self._travel_time = travel_time

    def travel_time(self, from_point: Point, to_point: Point) -> float:
        """Return the drive time between two points. Raise ValueError if bad."""
        duration = self._travel_time(from_point, to_point)
        if not _is_number(duration) or duration < 0:
            raise ValueError(f"travel time must be finite and >= 0: {duration!r}")
        return duration


class Scheduler:
    """Simulates one car that serves requests in submission order."""

    def __init__(self, travel_time: TravelTime, start: Point = (0, 0)) -> None:
        self._car = Car(travel_time, start)
        self._now: float = 0
        self._free_at: float = 0  # drop-off time of the last finished request
        self._requests: dict[int, _Request] = {}
        # Waiting requests in arrival order, removable from the middle by id.
        self._waiting: OrderedDict[int, _Request] = OrderedDict()
        self._current: _Request | None = None

    @property
    def now(self) -> float:
        """Return the simulation clock."""
        return self._now

    @property
    def position(self) -> Point:
        """Return the last pickup or drop-off point reached, or the start."""
        return self._car.position

    def submit(self, pickup: Point, dropoff: Point) -> int:
        """Add a request at the current time and return its id (1, 2, ...)."""
        _check_point(pickup)
        _check_point(dropoff)
        request_id = len(self._requests) + 1
        request = _Request(request_id, pickup, dropoff, self._now)
        self._requests[request_id] = request
        self._waiting[request_id] = request
        return request_id

    def cancel(self, request_id: int) -> bool:
        """Cancel a request that has not started.

        Return True if it was cancelled now, and False if it had already
        started, completed or been cancelled. Raise ValueError for an
        unknown id.
        """
        request = self._lookup(request_id)
        if request.state is not State.PENDING:
            return False
        del self._waiting[request_id]
        request.state = State.CANCELLED
        return True

    def skip_to(self, timestamp: float) -> None:
        """Move the clock to timestamp, with the car working meanwhile.

        Raise ValueError if timestamp is not a finite number or is in the past.
        """
        if not _is_number(timestamp) or timestamp < self._now:
            raise ValueError(f"cannot skip to {timestamp!r} from {self._now!r}")
        self._advance(timestamp)
        self._now = timestamp

    def run_all(self) -> float:
        """Serve every remaining request and return the clock."""
        self._advance(math.inf)
        return self._now

    def state(self, request_id: int) -> State:
        """Return the state of a request. Raise ValueError for an unknown id."""
        return self._lookup(request_id).state

    def timeline(self, request_id: int) -> Timeline:
        """Return the times that have happened for a request.

        Raise ValueError for an unknown id.
        """
        request = self._lookup(request_id)

        def happened(moment: float | None) -> float | None:
            return moment if moment is not None and moment <= self._now else None

        return Timeline(request.submitted_at, happened(request.begin_at),
                        happened(request.pickup_at), happened(request.dropoff_at))

    def _lookup(self, request_id: int) -> _Request:
        if type(request_id) is not int or request_id not in self._requests:
            raise ValueError(f"unknown request id: {request_id!r}")
        return self._requests[request_id]

    def _advance(self, until: float) -> None:
        """Carry out all work that happens up to the time `until`."""
        while True:
            if self._current is None and not self._start_next(until):
                return
            trip = self._current
            if trip.pickup_at <= until:
                trip.state = State.IN_TRANSIT
                self._car.position = trip.pickup
            if trip.dropoff_at > until:
                return
            trip.state = State.COMPLETED
            self._car.position = trip.dropoff
            self._free_at = trip.dropoff_at
            # Keep the clock consistent even if a later leg raises.
            self._now = max(self._now, self._free_at)
            self._current = None

    def _start_next(self, until: float) -> bool:
        """Start the next waiting request if it can begin before `until`."""
        if not self._waiting:
            return False
        request = next(iter(self._waiting.values()))
        begin = max(self._free_at, request.submitted_at)
        if begin >= until:
            return False
        # Compute both legs before changing anything, so a bad value is safe.
        to_pickup = self._car.travel_time(self._car.position, request.pickup)
        ride = self._car.travel_time(request.pickup, request.dropoff)
        self._waiting.popitem(last=False)
        request.state = State.PICKING_UP
        request.begin_at = begin
        request.pickup_at = begin + to_pickup
        request.dropoff_at = request.pickup_at + ride
        self._current = request
        return True


def total_elapsed_time(requests: Iterable[tuple[Point, Point]],
                       travel_time: TravelTime,
                       start: Point = (0, 0)) -> float:
    """Return the time to serve all (pickup, dropoff) pairs, submitted at 0."""
    scheduler = Scheduler(travel_time, start)
    for pickup, dropoff in requests:
        scheduler.submit(pickup, dropoff)
    return scheduler.run_all()
