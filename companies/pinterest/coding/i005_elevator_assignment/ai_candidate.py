"""Elevator assignment: one snapshot, timed simulations and an indexed dispatcher.

Public API:
    nearest_elevator         closest eligible car for a single request
    last_server_timed        timed requests that carry only a direction
    last_server_sequential   calls from floor 1 that never overlap
    last_server_overlapping  calls that may overlap, with optional waiting
    ElevatorDispatcher       online version of last_server_timed with fast lookups

Every function returns a car index, or -1 when no car serves the request.
"""

from __future__ import annotations

import heapq
from bisect import bisect_left, bisect_right, insort
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Optional

UP = "up"
DOWN = "down"
IDLE = "idle"


def _require_int(value: object, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _require_direction(direction: object) -> None:
    if direction not in (UP, DOWN):
        raise ValueError(f"direction must be 'up' or 'down', got {direction!r}")


def _require_time(time: object, earliest: int) -> None:
    _require_int(time, "time")
    if time < earliest:
        raise ValueError(f"time must be at least {earliest}, got {time}")


def _direction_between(start: int, end: int) -> str:
    """Return the direction of travel from start to end, or idle when equal."""
    if end > start:
        return UP
    if end < start:
        return DOWN
    return IDLE


def nearest_elevator(elevators: Sequence[tuple[int, str]], floor: int, direction: str) -> int:
    """Return the index of the closest eligible car, or -1.

    Each elevator is (floor, state) with state "up", "down" or "idle". Equal
    distances go to the lowest index. Invalid input raises ValueError.
    """
    _require_int(floor, "floor")
    _require_direction(direction)
    best: Optional[tuple[int, int]] = None
    for index, (car_floor, state) in enumerate(elevators):
        _require_int(car_floor, "car floor")
        if state not in (UP, DOWN, IDLE):
            raise ValueError(f"unknown elevator state {state!r}")
        if state != IDLE:
            if state != direction:
                continue
            ahead = floor - car_floor if state == UP else car_floor - floor
            if ahead < 0:
                continue
        candidate = (abs(car_floor - floor), index)
        if best is None or candidate < best:
            best = candidate
    return -1 if best is None else best[1]


@dataclass
class _Elevator:
    """A car that travels one floor per second along a short route.

    The route lists the floors where the car reverses or comes to rest. An
    empty route means that the car is idle.
    """

    floor: int
    route: list[int] = field(default_factory=list)
    clock: int = 0

    @property
    def state(self) -> str:
        return _direction_between(self.floor, self.route[0]) if self.route else IDLE

    def next_event(self) -> Optional[int]:
        """Return when the car next reverses or rests, or None when idle."""
        if not self.route:
            return None
        return self.clock + abs(self.route[0] - self.floor)

    def move_to(self, time: int) -> None:
        """Advance the car to the given time."""
        remaining = time - self.clock
        self.clock = time
        while self.route:
            target = self.route[0]
            distance = abs(target - self.floor)
            if distance > remaining:
                self.floor += remaining if target > self.floor else -remaining
                return
            remaining -= distance
            self.floor = target
            self.route.pop(0)

    def assign(self, pickup: int, destination: int) -> None:
        """Add an eligible call to the route."""
        if self.route:
            # The call lies on the current run, so extend that run if needed.
            extend = max if self.state == UP else min
            self.route[0] = extend(self.route[0], pickup)
            return
        if pickup != self.floor:
            self.route.append(pickup)
        if destination != pickup:
            if self.route and self.state == _direction_between(pickup, destination):
                self.route[-1] = destination
            else:
                self.route.append(destination)


@dataclass(frozen=True)
class _Call:
    pickup: int
    destination: int
    direction: str
    time: int


def _simulate(cars: list[_Elevator], calls: list[_Call], wait: bool) -> int:
    """Run all calls and return the car that serves the last one, or -1."""
    if not cars or not calls:
        return -1
    queue: list[int] = []
    upcoming = 0
    while upcoming < len(calls) or queue:
        events: list[int] = []
        if upcoming < len(calls):
            events.append(calls[upcoming].time)
        if queue:
            events.extend(t for t in (car.next_event() for car in cars) if t is not None)
        now = min(events)
        for car in cars:
            car.move_to(now)
        while upcoming < len(calls) and calls[upcoming].time == now:
            queue.append(upcoming)
            upcoming += 1

        unserved: list[int] = []
        for number in queue:
            call = calls[number]
            chosen = nearest_elevator(
                [(car.floor, car.state) for car in cars], call.pickup, call.direction
            )
            if chosen == -1:
                unserved.append(number)
                continue
            cars[chosen].assign(call.pickup, call.destination)
            if number == len(calls) - 1:
                return chosen
        queue = unserved if wait else []
    return -1


def last_server_timed(start_floors: Sequence[int], requests: Sequence[tuple[int, str, int]]) -> int:
    """Return the car that serves the last (floor, direction, time) request, or -1.

    All cars are idle at time 0, and a job ends when the car reaches the
    passenger. Invalid input raises ValueError.
    """
    for start in start_floors:
        _require_int(start, "start floor")
    calls: list[_Call] = []
    latest = 0
    for floor, direction, time in requests:
        _require_int(floor, "floor")
        _require_direction(direction)
        _require_time(time, latest)
        latest = time
        calls.append(_Call(floor, floor, direction, time))
    return _simulate([_Elevator(start) for start in start_floors], calls, wait=False)


def last_server_sequential(n: int, calls: Sequence[tuple[int, int]]) -> int:
    """Return the car that serves the last (pickup, destination) call, or -1.

    All n cars start on floor 1, and each call ends before the next one
    starts. Invalid input raises ValueError.
    """
    _require_int(n, "n")
    if n < 0:
        raise ValueError(f"n must not be negative, got {n}")
    positions = [1] * n
    server = -1
    for pickup, destination in calls:
        _require_int(pickup, "pickup")
        _require_int(destination, "destination")
        if min(pickup, destination) < 1:
            raise ValueError("floors start at 1")
        if pickup == destination:
            raise ValueError("pickup and destination must differ")
        server = nearest_elevator(
            [(position, IDLE) for position in positions],
            pickup,
            _direction_between(pickup, destination),
        )
        if server != -1:
            positions[server] = destination
    return server


def last_server_overlapping(
    cars: Sequence[tuple[int, int]],
    calls: Sequence[tuple[int, int, int]],
    wait: bool = False,
) -> int:
    """Return the car that serves the last (pickup, destination, time) call, or -1.

    Each car is (floor, end_floor) at time 0. With wait=True a call that no
    car may take stays in line, oldest first. Otherwise it is lost. Invalid
    input raises ValueError.
    """
    fleet: list[_Elevator] = []
    for floor, end in cars:
        _require_int(floor, "car floor")
        _require_int(end, "end floor")
        fleet.append(_Elevator(floor, [end] if end != floor else []))
    checked: list[_Call] = []
    latest = 0
    for pickup, destination, time in calls:
        _require_int(pickup, "pickup")
        _require_int(destination, "destination")
        if pickup == destination:
            raise ValueError("pickup and destination must differ")
        _require_time(time, latest)
        latest = time
        checked.append(_Call(pickup, destination, _direction_between(pickup, destination), time))
    return _simulate(fleet, checked, wait)


class ElevatorDispatcher:
    """Answers timed requests online, under the rules of last_server_timed.

    Cars are kept in sorted lists of (key, car). An idle car is keyed by its
    floor, a rising car by floor - time and a falling car by floor + time, so
    a key stays fixed for as long as the car keeps its state.
    """

    _now: int = 0
    _arrivals: list[tuple[int, int]] = []

    def __init__(self, start_floors: Sequence[int]) -> None:
        """Place idle cars on start_floors at time 0."""
        for floor in start_floors:
            _require_int(floor, "start floor")
        self._floors: dict[int, int] = dict(enumerate(start_floors))
        self._idle = sorted((floor, car) for car, floor in self._floors.items())
        self._moving: dict[str, list[tuple[int, int]]] = {UP: [], DOWN: []}
        # car -> (direction, key, last stop)
        self._trips: dict[int, tuple[str, int, int]] = {}

    def request(self, floor: int, direction: str, time: int) -> int:
        """Return the car that takes this request, or -1.

        Times must not decrease. Invalid input raises ValueError and leaves
        the dispatcher unchanged.
        """
        _require_int(floor, "floor")
        _require_direction(direction)
        _require_time(time, self._now)
        self._now = time
        self._settle_arrivals()

        candidates = self._idle_candidates(floor) + self._moving_candidates(floor, direction)
        if not candidates:
            return -1
        _, car = min(candidates)
        if car in self._trips:
            self._extend_trip(car, floor)
        elif self._floors[car] != floor:
            self._start_trip(car, floor)
        return car

    def _settle_arrivals(self) -> None:
        """Turn every car that has reached its last stop into an idle car."""
        while self._arrivals and self._arrivals[0][0] <= self._now:
            arrival, car = heapq.heappop(self._arrivals)
            trip = self._trips.get(car)
            if trip is None or self._arrival_time(*trip) != arrival:
                continue
            direction, key, stop = self._trips.pop(car)
            self._discard(self._moving[direction], (key, car))
            self._floors[car] = stop
            insort(self._idle, (stop, car))

    def _idle_candidates(self, floor: int) -> list[tuple[int, int]]:
        """Return (distance, car) for the closest idle car on each side."""
        candidates: list[tuple[int, int]] = []
        split = bisect_left(self._idle, (floor, -1))
        if split < len(self._idle):
            level, car = self._idle[split]
            candidates.append((level - floor, car))
        if split > 0:
            level, car = self._idle[split - 1]
            candidates.append((floor - level, car))
        return candidates

    def _moving_candidates(self, floor: int, direction: str) -> list[tuple[int, int]]:
        """Return (distance, car) for the closest car that approaches the floor."""
        group = self._moving[direction]
        if direction == UP:
            target = floor - self._now
            end = bisect_right(group, (target, float("inf")))
            if end == 0:
                return []
            key = group[end - 1][0]
            return [(target - key, group[bisect_left(group, (key, -1))][1])]
        target = floor + self._now
        start = bisect_left(group, (target, -1))
        if start == len(group):
            return []
        key, car = group[start]
        return [(key - target, car)]

    def _start_trip(self, car: int, stop: int) -> None:
        floor = self._floors.pop(car)
        self._discard(self._idle, (floor, car))
        direction = _direction_between(floor, stop)
        key = floor - self._now if direction == UP else floor + self._now
        insort(self._moving[direction], (key, car))
        self._schedule(car, direction, key, stop)

    def _extend_trip(self, car: int, stop: int) -> None:
        direction, key, last_stop = self._trips[car]
        new_stop = max(last_stop, stop) if direction == UP else min(last_stop, stop)
        if new_stop != last_stop:
            self._schedule(car, direction, key, new_stop)

    def _schedule(self, car: int, direction: str, key: int, stop: int) -> None:
        self._trips[car] = (direction, key, stop)
        heapq.heappush(self._arrivals, (self._arrival_time(direction, key, stop), car))

    @staticmethod
    def _arrival_time(direction: str, key: int, stop: int) -> int:
        return stop - key if direction == UP else key - stop

    @staticmethod
    def _discard(entries: list[tuple[int, int]], entry: tuple[int, int]) -> None:
        del entries[bisect_left(entries, entry)]
