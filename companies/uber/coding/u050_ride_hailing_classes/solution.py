"""Class-level ride-hailing service that several threads may call at the same time."""

from __future__ import annotations

import heapq
import threading
import time
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass, replace
from enum import Enum
from typing import AbstractSet, Callable, Optional, Sequence


class RideError(ValueError):
    """A request that the current state does not allow."""


class TripStatus(Enum):
    """The stages of a trip."""

    REQUESTED = "requested"
    OFFERED = "offered"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_DRIVER = "no_driver"


class DriverStatus(Enum):
    """The stages of a driver."""

    OFFLINE = "offline"
    AVAILABLE = "available"
    RESERVED = "reserved"
    ON_TRIP = "on_trip"


# Every legal move of a trip. A stage that is missing here is final.
_NEXT_STATUS: dict[TripStatus, frozenset[TripStatus]] = {
    TripStatus.REQUESTED: frozenset({TripStatus.OFFERED, TripStatus.NO_DRIVER}),
    TripStatus.OFFERED: frozenset({TripStatus.ACCEPTED, TripStatus.REQUESTED, TripStatus.CANCELLED}),
    TripStatus.ACCEPTED: frozenset({TripStatus.IN_PROGRESS, TripStatus.CANCELLED}),
    TripStatus.IN_PROGRESS: frozenset({TripStatus.COMPLETED}),
}

_CELL_M = 500  # side of one square map cell, in meters
_MAX_DOUBLINGS = 60  # the retry delay stops growing here, so it cannot overflow a float


def _check_int(name: str, value: object, low: Optional[int] = None) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an int")
    if low is not None and value < low:
        raise ValueError(f"{name} must be at least {low}")


def _check_seconds(name: str, value: object, allow_zero: bool) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    # Both comparisons are false for NaN, so NaN is rejected too.
    if not (value > 0 or (allow_zero and value == 0)):
        raise ValueError(f"{name} is too small")


def _check_id(name: str, value: object) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-blank string")


# -------------------------------------------------------------- value objects


@dataclass(frozen=True)
class Point:
    """A position in whole meters. Raise ValueError when x or y is not an int."""

    x: int
    y: int

    def __post_init__(self) -> None:
        if type(self.x) is not int or type(self.y) is not int:
            raise ValueError("x and y must be ints")


@dataclass(frozen=True)
class DriverView:
    """What a matching policy may know about a driver.

    It is a read-only copy, so a policy cannot change the service.
    """

    driver_id: str
    location: Point
    rating: float


@dataclass(frozen=True)
class Trip:
    """One trip. `offered_at` is the clock value of the latest offer.

    It is a read-only copy, so callers can share it between threads.
    """

    trip_id: str
    rider_id: str
    pickup: Point
    dropoff: Point
    fare_cents: int
    status: TripStatus = TripStatus.REQUESTED
    driver_id: Optional[str] = None
    offered_at: Optional[float] = None


@dataclass(frozen=True)
class TripEvent:
    """One change of a trip.

    Event ids are unique, so a receiver can spot a repeat.
    """

    event_id: str
    trip_id: str
    status: TripStatus
    driver_id: Optional[str]


def distance_m(a: Point, b: Point) -> int:
    """Return the street-grid distance |dx| + |dy| in meters."""
    return abs(a.x - b.x) + abs(a.y - b.y)


# ------------------------------------------------------------------- policies


class MatchingPolicy(ABC):
    """Decides which nearby driver gets the offer first."""

    @abstractmethod
    def order(self, pickup: Point, candidates: Sequence[DriverView]) -> list[DriverView]:
        """Return the candidates in the order in which to try them.

        A left-out driver is not tried, and a driver who is not a candidate is ignored.
        """


class NearestDriver(MatchingPolicy):
    """Prefers the smallest distance to the pickup, then the smallest driver id."""

    def order(self, pickup: Point, candidates: Sequence[DriverView]) -> list[DriverView]:
        """Return the candidates by distance, then by driver id."""
        return sorted(candidates, key=lambda d: (distance_m(d.location, pickup), d.driver_id))


class BestRatedDriver(MatchingPolicy):
    """Prefers the highest rating, then the smallest distance, then the smallest driver id."""

    def order(self, pickup: Point, candidates: Sequence[DriverView]) -> list[DriverView]:
        """Return the candidates by rating (high first), then distance, then driver id."""
        return sorted(
            candidates, key=lambda d: (-d.rating, distance_m(d.location, pickup), d.driver_id)
        )


class FarePolicy(ABC):
    """Prices a trip in whole cents."""

    @abstractmethod
    def fare(self, meters: int) -> int:
        """Return the price in cents for a trip of this length."""


class DistanceFare(FarePolicy):
    """A base price plus a price per kilometer, with a minimum price."""

    def __init__(self, base_cents: int, cents_per_km: int, minimum_cents: int = 0) -> None:
        _check_int("base_cents", base_cents, 0)
        _check_int("cents_per_km", cents_per_km, 0)
        _check_int("minimum_cents", minimum_cents, 0)
        self._base = base_cents
        self._per_km = cents_per_km
        self._minimum = minimum_cents

    def fare(self, meters: int) -> int:
        """Return the price in cents, rounded up to a whole cent. Raise ValueError if meters < 0."""
        _check_int("meters", meters, 0)
        return max(self._minimum, self._base + (meters * self._per_km + 999) // 1000)


class SurgeFare(FarePolicy):
    """Another fare policy multiplied by a percentage, where 150 means 1.5 times."""

    def __init__(self, inner: FarePolicy, percent: int) -> None:
        _check_int("percent", percent, 100)
        self._inner = inner
        self._percent = percent

    def fare(self, meters: int) -> int:
        """Return the inner price times the percentage, rounded up to a whole cent."""
        return (self._inner.fare(meters) * self._percent + 99) // 100


# ------------------------------------------------------------- driver lookup


class DriverMap:
    """The positions of the drivers that can take a trip. Safe to call from several threads."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._where: dict[str, Point] = {}
        self._cells: dict[tuple[int, int], set[str]] = {}

    @staticmethod
    def _cell(point: Point) -> tuple[int, int]:
        return point.x // _CELL_M, point.y // _CELL_M

    def put(self, driver_id: str, location: Point) -> None:
        """Add the driver, or move the driver when it is already present."""
        with self._lock:
            self._drop(driver_id)
            self._where[driver_id] = location
            self._cells.setdefault(self._cell(location), set()).add(driver_id)

    def remove(self, driver_id: str) -> None:
        """Remove the driver. Do nothing when the driver is absent."""
        with self._lock:
            self._drop(driver_id)

    def _drop(self, driver_id: str) -> None:
        old = self._where.pop(driver_id, None)
        if old is None:
            return
        cell = self._cell(old)
        self._cells[cell].discard(driver_id)
        if not self._cells[cell]:
            del self._cells[cell]

    def nearest(
        self, point: Point, limit: int, radius_m: int, skip: AbstractSet[str] = frozenset()
    ) -> list[str]:
        """Return up to `limit` driver ids within `radius_m` (inclusive), by distance and then id.

        Leave out the ids in `skip`. Raise ValueError when limit < 1 or radius_m < 0.
        """
        _check_int("limit", limit, 1)
        _check_int("radius_m", radius_m, 0)
        with self._lock:
            found: list[tuple[int, str]] = []

            def collect(ids) -> None:
                for driver_id in ids:
                    gap = distance_m(self._where[driver_id], point)
                    if gap <= radius_m and driver_id not in skip:
                        found.append((gap, driver_id))

            cx, cy = self._cell(point)
            visited = 0
            ring = 0
            # Every driver in ring r is more than (r - 1) * _CELL_M meters away.
            while (ring - 1) * _CELL_M < radius_m:
                size = 8 * ring if ring else 1
                if visited + size > len(self._where):
                    # Walking more cells than there are drivers is wasteful, so read them all.
                    found.clear()
                    collect(self._where)
                    break
                for cell in self._ring_cells(cx, cy, ring):
                    collect(self._cells.get(cell, ()))
                visited += size
                # Outer rings hold only drivers farther than ring * _CELL_M.
                if sum(gap <= ring * _CELL_M for gap, _ in found) >= limit:
                    break
                ring += 1
            return [driver_id for _, driver_id in heapq.nsmallest(limit, found)]

    @staticmethod
    def _ring_cells(cx: int, cy: int, ring: int):
        """Yield each cell whose larger coordinate offset from (cx, cy) is exactly `ring`."""
        if ring == 0:
            yield cx, cy
            return
        for dx in range(-ring, ring + 1):
            yield cx + dx, cy - ring
            yield cx + dx, cy + ring
        for dy in range(-ring + 1, ring):
            yield cx - ring, cy + dy
            yield cx + ring, cy + dy


# ------------------------------------------------------------ event delivery


@dataclass
class _Pending:
    event: TripEvent
    attempts: int = 0
    due: float = 0.0
    dead: bool = False


class TripEventQueue:
    """Holds trip events until a message broker accepts them.

    Events of one trip are delivered in order. An event may be delivered more than once when a
    publish succeeds but reports a failure. Safe to call from several threads.
    """

    def __init__(self, max_attempts: int = 3, retry_seconds: float = 1.0) -> None:
        _check_int("max_attempts", max_attempts, 1)
        _check_seconds("retry_seconds", retry_seconds, allow_zero=True)
        self._max_attempts = max_attempts
        self._retry_seconds = retry_seconds
        self._lock = threading.Lock()  # guards the data, and is never held during a publish
        self._delivery = threading.Lock()  # lets one delivery pass run at a time
        self._by_trip: dict[str, deque[_Pending]] = {}
        self._count = 0

    def add(self, trip_id: str, status: TripStatus, driver_id: Optional[str]) -> TripEvent:
        """Store a new event and return it. Ids are E1, E2 and so on."""
        with self._lock:
            self._count += 1
            event = TripEvent(f"E{self._count}", trip_id, status, driver_id)
            self._by_trip.setdefault(trip_id, deque()).append(_Pending(event))
            return event

    def deliver_due(self, publish: Callable[[TripEvent], None], now: float) -> int:
        """Publish every event that is due at `now` and return how many succeeded.

        `publish` raises any Exception to report a failure. Failure number n of an event delays it
        by retry_seconds * 2 ** (n - 1), and the delay stops growing after 60 doublings. An event that fails max_attempts times becomes a dead
        letter. Later events of the same trip wait until the earlier one is delivered.
        `publish` must not call deliver_due, because one pass runs at a time.
        """
        delivered = 0
        with self._delivery:
            with self._lock:
                trip_ids = list(self._by_trip)
            for trip_id in trip_ids:
                while (head := self._due_head(trip_id, now)) is not None:
                    try:
                        publish(head.event)
                    except Exception:
                        with self._lock:
                            head.attempts += 1
                            head.dead = head.attempts >= self._max_attempts
                            doublings = min(head.attempts - 1, _MAX_DOUBLINGS)
                            head.due = now + self._retry_seconds * 2**doublings
                        break
                    delivered += 1
                    with self._lock:
                        waiting = self._by_trip[trip_id]
                        waiting.popleft()
                        if not waiting:
                            del self._by_trip[trip_id]
        return delivered

    def _due_head(self, trip_id: str, now: float) -> Optional[_Pending]:
        with self._lock:
            waiting = self._by_trip.get(trip_id)
            if not waiting or waiting[0].dead or waiting[0].due > now:
                return None
            return waiting[0]

    def pending(self) -> int:
        """Return the number of undelivered events, dead letters included."""
        with self._lock:
            return sum(len(waiting) for waiting in self._by_trip.values())

    def dead_letters(self) -> list[TripEvent]:
        """Return the events that used up their attempts, in the order the trips entered the queue."""
        with self._lock:
            return [w[0].event for w in self._by_trip.values() if w[0].dead]

    def replay(self, event_id: str) -> None:
        """Make a dead letter due at once with fresh attempts. Raise RideError if it is not one."""
        with self._lock:
            for waiting in self._by_trip.values():
                if waiting[0].dead and waiting[0].event.event_id == event_id:
                    waiting[0].dead = False
                    waiting[0].attempts = 0
                    waiting[0].due = float("-inf")
                    return
        raise RideError(f"{event_id!r} is not a dead letter")


# ------------------------------------------------------------ mutable records


class _Driver:
    """The one owner of a driver's status. The driver map changes only under this lock."""

    def __init__(self, driver_id: str, rating: float, driver_map: DriverMap) -> None:
        self.driver_id = driver_id
        self.rating = rating
        self._map = driver_map
        self._lock = threading.Lock()
        self._status = DriverStatus.OFFLINE
        self._location = Point(0, 0)

    @property
    def status(self) -> DriverStatus:
        with self._lock:
            return self._status

    def view(self) -> DriverView:
        with self._lock:
            return DriverView(self.driver_id, self._location, self.rating)

    def go_online(self, location: Point) -> None:
        with self._lock:
            if self._status is not DriverStatus.OFFLINE:
                raise RideError(f"driver {self.driver_id!r} is already online")
            self._become_available(location)

    def go_offline(self) -> None:
        with self._lock:
            if self._status is not DriverStatus.AVAILABLE:
                raise RideError(f"driver {self.driver_id!r} is {self._status.value}")
            self._status = DriverStatus.OFFLINE
            self._map.remove(self.driver_id)

    def move(self, location: Point) -> None:
        with self._lock:
            if self._status is DriverStatus.OFFLINE:
                raise RideError(f"driver {self.driver_id!r} is offline")
            self._location = location
            if self._status is DriverStatus.AVAILABLE:
                self._map.put(self.driver_id, location)

    def try_reserve(self) -> bool:
        """Check and change the status in one step, so only one trip can win this driver."""
        with self._lock:
            if self._status is not DriverStatus.AVAILABLE:
                return False
            self._status = DriverStatus.RESERVED
            self._map.remove(self.driver_id)
            return True

    def begin_trip(self) -> None:
        with self._lock:
            self._status = DriverStatus.ON_TRIP

    def release(self, location: Optional[Point] = None) -> None:
        with self._lock:
            self._become_available(self._location if location is None else location)

    def _become_available(self, location: Point) -> None:
        self._status = DriverStatus.AVAILABLE
        self._location = location
        self._map.put(self.driver_id, location)


class _TripRecord:
    """The current trip copy, its lock, and the drivers that already refused it."""

    def __init__(self, trip: Trip) -> None:
        self.trip = trip
        self.lock = threading.Lock()
        self.refused: set[str] = set()


# -------------------------------------------------------------------- service


class RideService:
    """The entry point for riders and drivers. Safe to call from several threads.

    Unknown ids and malformed input raise ValueError. A call that the current state does not allow
    raises RideError. Such a call changes nothing.
    """

    # Lock order: trip, then driver, then driver map. The registry lock and the event queue lock
    # are held only for short steps that take no other lock.

    def __init__(
        self,
        fares: FarePolicy,
        matching: Optional[MatchingPolicy] = None,
        events: Optional[TripEventQueue] = None,
        search_radius_m: int = 5000,
        candidate_limit: int = 5,
        offer_seconds: float = 15,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        _check_int("search_radius_m", search_radius_m, 0)
        _check_int("candidate_limit", candidate_limit, 1)
        _check_seconds("offer_seconds", offer_seconds, allow_zero=False)
        self._fares = fares
        self._matching = matching if matching is not None else NearestDriver()
        self._events = events if events is not None else TripEventQueue()
        self._radius = search_radius_m
        self._limit = candidate_limit
        self._offer_seconds = offer_seconds
        self._clock = clock
        self._map = DriverMap()
        self._registry = threading.Lock()  # guards the four fields below
        self._drivers: dict[str, _Driver] = {}
        self._riders: dict[str, Optional[str]] = {}  # rider id -> id of the active trip
        self._trips: dict[str, _TripRecord] = {}
        self._open_offers: set[str] = set()

    # ---- people

    def add_rider(self, rider_id: str) -> None:
        """Register a rider. Raise RideError when the id is taken."""
        _check_id("rider_id", rider_id)
        with self._registry:
            if rider_id in self._riders:
                raise RideError(f"rider {rider_id!r} already exists")
            self._riders[rider_id] = None

    def add_driver(self, driver_id: str, rating: float = 5.0) -> None:
        """Register an offline driver with a rating from 1 to 5. Raise RideError when the id is taken."""
        _check_id("driver_id", driver_id)
        if isinstance(rating, bool) or not isinstance(rating, (int, float)) or not 1 <= rating <= 5:
            raise ValueError("rating must be a number from 1 to 5")
        with self._registry:
            if driver_id in self._drivers:
                raise RideError(f"driver {driver_id!r} already exists")
            self._drivers[driver_id] = _Driver(driver_id, rating, self._map)

    def go_online(self, driver_id: str, location: Point) -> None:
        """Make an offline driver available at this location."""
        self._check_point("location", location)
        self._driver(driver_id).go_online(location)

    def go_offline(self, driver_id: str) -> None:
        """Take an available driver offline. Raise RideError in any other stage."""
        self._driver(driver_id).go_offline()

    def update_location(self, driver_id: str, location: Point) -> None:
        """Record a new position. Raise RideError when the driver is offline."""
        self._check_point("location", location)
        self._driver(driver_id).move(location)

    def driver_status(self, driver_id: str) -> DriverStatus:
        """Return the current stage of the driver."""
        return self._driver(driver_id).status

    # ---- trips

    def request_ride(self, rider_id: str, pickup: Point, dropoff: Point) -> Trip:
        """Create a trip, offer it to one driver and return it.

        The result is OFFERED, or NO_DRIVER when nobody can take it. Trip ids are T1, T2 and so on.
        Raise RideError when the rider already has an active trip.
        """
        _check_id("rider_id", rider_id)
        self._check_point("pickup", pickup)
        self._check_point("dropoff", dropoff)
        fare = self._fares.fare(distance_m(pickup, dropoff))
        with self._registry:
            if rider_id not in self._riders:
                raise ValueError(f"unknown rider {rider_id!r}")
            if self._riders[rider_id] is not None:
                raise RideError(f"rider {rider_id!r} already has an active trip")
            trip_id = f"T{len(self._trips) + 1}"
            record = _TripRecord(Trip(trip_id, rider_id, pickup, dropoff, fare))
            self._riders[rider_id] = trip_id
            self._trips[trip_id] = record
        with record.lock:
            self._events.add(trip_id, TripStatus.REQUESTED, None)
            self._offer_next(record)
            return record.trip

    def accept(self, trip_id: str, driver_id: str) -> Trip:
        """Let the offered driver take the trip. Raise RideError when the offer is over."""
        record = self._record(trip_id)
        with record.lock:
            driver = self._assigned_driver(record, driver_id, TripStatus.OFFERED)
            if self._is_expired(record.trip):
                raise RideError(f"the offer of {trip_id} has expired")
            driver.begin_trip()
            self._move(record, TripStatus.ACCEPTED)
            return record.trip

    def decline(self, trip_id: str, driver_id: str) -> Trip:
        """Let the offered driver refuse, then offer the trip to a driver who has not had it."""
        record = self._record(trip_id)
        with record.lock:
            self._assigned_driver(record, driver_id, TripStatus.OFFERED)
            self._pass_on(record)
            return record.trip

    def expire_offers(self) -> int:
        """Treat each offer that is offer_seconds old or older as refused. Return their number."""
        with self._registry:
            trip_ids = list(self._open_offers)
        expired = 0
        for trip_id in trip_ids:
            record = self._record(trip_id)
            with record.lock:
                if record.trip.status is TripStatus.OFFERED and self._is_expired(record.trip):
                    self._pass_on(record)
                    expired += 1
        return expired

    def start(self, trip_id: str, driver_id: str) -> Trip:
        """Mark the pickup of the rider by the driver who accepted."""
        record = self._record(trip_id)
        with record.lock:
            self._assigned_driver(record, driver_id, TripStatus.ACCEPTED)
            self._move(record, TripStatus.IN_PROGRESS)
            return record.trip

    def complete(self, trip_id: str, driver_id: str) -> Trip:
        """End a started trip. The driver becomes available at the dropoff."""
        record = self._record(trip_id)
        with record.lock:
            driver = self._assigned_driver(record, driver_id, TripStatus.IN_PROGRESS)
            self._finish(record, TripStatus.COMPLETED)
            driver.release(record.trip.dropoff)
            return record.trip

    def cancel(self, trip_id: str, rider_id: str) -> Trip:
        """Let the rider cancel before the start. The driver becomes available again."""
        record = self._record(trip_id)
        with record.lock:
            if record.trip.rider_id != rider_id:
                raise RideError(f"{trip_id} does not belong to rider {rider_id!r}")
            self._finish(record, TripStatus.CANCELLED)
            self._driver(record.trip.driver_id).release()
            return record.trip

    def trip(self, trip_id: str) -> Trip:
        """Return the trip as it is now. The result is a read-only copy."""
        record = self._record(trip_id)
        with record.lock:
            return record.trip

    # ---- internals. The caller of each method with a record argument holds record.lock.

    @staticmethod
    def _check_point(name: str, value: object) -> None:
        if not isinstance(value, Point):
            raise ValueError(f"{name} must be a Point")

    def _driver(self, driver_id: Optional[str]) -> _Driver:
        _check_id("driver_id", driver_id)
        with self._registry:
            if driver_id not in self._drivers:
                raise ValueError(f"unknown driver {driver_id!r}")
            return self._drivers[driver_id]

    def _record(self, trip_id: str) -> _TripRecord:
        _check_id("trip_id", trip_id)
        with self._registry:
            if trip_id not in self._trips:
                raise ValueError(f"unknown trip {trip_id!r}")
            return self._trips[trip_id]

    def _is_expired(self, trip: Trip) -> bool:
        return self._clock() - trip.offered_at >= self._offer_seconds

    def _assigned_driver(self, record: _TripRecord, driver_id: str, status: TripStatus) -> _Driver:
        driver = self._driver(driver_id)
        if record.trip.status is not status or record.trip.driver_id != driver_id:
            raise RideError(f"driver {driver_id!r} cannot do this on {record.trip.trip_id}")
        return driver

    def _move(self, record: _TripRecord, status: TripStatus, **changes: object) -> None:
        """Apply one legal move and store its event."""
        old = record.trip
        if status not in _NEXT_STATUS.get(old.status, frozenset()):
            raise RideError(f"{old.trip_id} cannot go from {old.status.value} to {status.value}")
        record.trip = replace(old, status=status, **changes)
        with self._registry:
            if status is TripStatus.OFFERED:
                self._open_offers.add(old.trip_id)
            else:
                self._open_offers.discard(old.trip_id)
        self._events.add(old.trip_id, status, record.trip.driver_id)

    def _finish(self, record: _TripRecord, status: TripStatus) -> None:
        self._move(record, status)
        with self._registry:
            self._riders[record.trip.rider_id] = None

    def _pass_on(self, record: _TripRecord) -> None:
        driver = self._driver(record.trip.driver_id)
        record.refused.add(driver.driver_id)
        # The event is stored before the release, so the log never shows one driver on two trips.
        self._move(record, TripStatus.REQUESTED, driver_id=None, offered_at=None)
        driver.release()
        self._offer_next(record)

    def _offer_next(self, record: _TripRecord) -> None:
        """Reserve one driver for the trip, or close the trip when nobody is left."""
        pickup = record.trip.pickup
        tried = set(record.refused)
        while True:
            ids = self._map.nearest(pickup, self._limit, self._radius, tried)
            if not ids:
                self._finish(record, TripStatus.NO_DRIVER)
                return
            views = [self._driver(driver_id).view() for driver_id in ids]
            try:
                # Read the whole answer here, so that errors of a lazy policy are caught too.
                ordered = [view.driver_id for view in self._matching.order(pickup, views)]
            except Exception:
                self._finish(record, TripStatus.NO_DRIVER)  # do not leave the rider stuck
                raise
            for driver_id in ordered:
                if driver_id not in ids:
                    continue  # a policy may only reorder or drop candidates
                # The search result may be old by now. Only this step decides who gets the driver.
                if self._driver(driver_id).try_reserve():
                    self._move(
                        record,
                        TripStatus.OFFERED,
                        driver_id=driver_id,
                        offered_at=self._clock(),
                    )
                    return
            tried.update(ids)
