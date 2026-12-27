"""i005: pick the nearest eligible elevator, then simulate timed requests.

nearest_elevator         base problem: one snapshot of the cars and one request
last_server_timed        variant 1: timed requests that hold only a direction
last_server_sequential   variant 2: all cars start on floor 1, calls never overlap
last_server_overlapping  variant 3: cars start in any state, calls may overlap
ElevatorDispatcher       variant 4: the rules of variant 1, one request at a time

Cars are numbered from 0. The answer -1 means that no car serves the request.
"""

from __future__ import annotations

import heapq
from bisect import bisect_left, bisect_right, insort
from collections.abc import Sequence
from typing import NamedTuple, Optional

_UP = "up"
_DOWN = "down"
_IDLE = "idle"


# ---------------------------------------------------------------------------
# Input checks.
# ---------------------------------------------------------------------------

def _check_int(value: object, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")


def _check_direction(direction: object) -> None:
    if direction not in (_UP, _DOWN):
        raise ValueError(f"direction must be 'up' or 'down', got {direction!r}")


def _check_time(time: object, previous: int) -> None:
    _check_int(time, "time")
    if time < previous:
        raise ValueError(f"time {time} comes before {previous}")


def _heading(start: int, end: int) -> str:
    """Return the state of a car that goes from start to end."""
    if start == end:
        return _IDLE
    return _UP if end > start else _DOWN


# ---------------------------------------------------------------------------
# Base problem.
# ---------------------------------------------------------------------------

def _is_eligible(car_floor: int, state: str, floor: int, direction: str) -> bool:
    if state == _IDLE:
        return True
    if state != direction:
        return False
    # The passenger must be ahead of the car. The car's own floor counts.
    return floor >= car_floor if state == _UP else floor <= car_floor


def nearest_elevator(elevators: Sequence[tuple[int, str]], floor: int, direction: str) -> int:
    """Return the index of the closest car that may take the request, or -1.

    Each elevator is (floor, state), where state is "up", "down" or "idle".
    A tie goes to the lowest index. Bad input raises ValueError.
    """
    _check_int(floor, "floor")
    _check_direction(direction)
    best_index, best_distance = -1, 0
    for index, (car_floor, state) in enumerate(elevators):
        _check_int(car_floor, "car floor")
        if state not in (_UP, _DOWN, _IDLE):
            raise ValueError(f"unknown state {state!r}")
        if not _is_eligible(car_floor, state, floor, direction):
            continue
        distance = abs(car_floor - floor)
        # Strictly smaller, so the lowest index keeps a tie.
        if best_index == -1 or distance < best_distance:
            best_index, best_distance = index, distance
    return best_index


# ---------------------------------------------------------------------------
# The simulation that variants 1 and 3 share.
# ---------------------------------------------------------------------------

class _Car:
    """A car that moves one floor per second through a list of turning points.

    turns holds the floors where the car turns around or stops for good. The
    first entry is never the current floor. An empty list means idle. The list
    never has more than two entries.
    """

    def __init__(self, floor: int, end: int) -> None:
        self.floor = floor
        self.clock = 0
        self.turns = [] if floor == end else [end]

    @property
    def state(self) -> str:
        return _heading(self.floor, self.turns[0]) if self.turns else _IDLE

    def next_change(self) -> Optional[int]:
        """Return the time of the next turn or final stop, or None when idle."""
        if not self.turns:
            return None
        return self.clock + abs(self.turns[0] - self.floor)

    def advance(self, time: int) -> None:
        """Move the car to where it is at time, and never past its last stop."""
        left = time - self.clock
        self.clock = time
        while self.turns:
            step = abs(self.turns[0] - self.floor)
            if step > left:
                self.floor += left if self.turns[0] > self.floor else -left
                return
            left -= step
            self.floor = self.turns.pop(0)

    def accept(self, pickup: int, destination: int) -> None:
        """Add a request for which this car is eligible."""
        if self.turns:
            # The pickup is ahead and the destination is not behind it, so
            # only the end of the current run can change.
            farther = max if self.state == _UP else min
            self.turns[0] = farther(self.turns[0], destination)
            return
        previous = self.floor
        for stop in (pickup, destination):
            heading = _heading(previous, stop)
            if heading == _IDLE:
                continue
            if self.turns and heading == self.state:
                self.turns[-1] = stop  # same direction, so there is no turn
            else:
                self.turns.append(stop)
            previous = stop


class _Request(NamedTuple):
    pickup: int
    direction: str
    destination: int
    time: int


def _last_server(cars: list[_Car], requests: list[_Request], wait: bool) -> int:
    """Return the car of the last request, or -1."""
    if not cars:
        return -1
    line: list[int] = []  # request indices without a car, oldest first
    arrived = 0
    while arrived < len(requests) or line:
        # Only an arrival, a turn or a stop can change what is possible.
        times = [car.next_change() for car in cars] if line else []
        times = [time for time in times if time is not None]
        if arrived < len(requests):
            times.append(requests[arrived].time)
        now = min(times)
        for car in cars:
            car.advance(now)
        while arrived < len(requests) and requests[arrived].time == now:
            line.append(arrived)
            arrived += 1

        still_waiting = []
        for number in line:
            request = requests[number]
            snapshot = [(car.floor, car.state) for car in cars]
            chosen = nearest_elevator(snapshot, request.pickup, request.direction)
            if chosen == -1:
                still_waiting.append(number)
                continue
            cars[chosen].accept(request.pickup, request.destination)
            if number == len(requests) - 1:
                return chosen
        line = still_waiting if wait else []
    return -1


# ---------------------------------------------------------------------------
# Variants 1 to 3.
# ---------------------------------------------------------------------------

def last_server_timed(start_floors: Sequence[int], requests: Sequence[tuple[int, str, int]]) -> int:
    """Return the index of the car that serves the last request, or -1.

    All cars are idle at time 0. Each request is (floor, direction, time), in
    order of time. No requests gives -1. Bad input raises ValueError.
    """
    for floor in start_floors:
        _check_int(floor, "start floor")
    checked, previous = [], 0
    for floor, direction, time in requests:
        _check_int(floor, "floor")
        _check_direction(direction)
        _check_time(time, previous)
        previous = time
        # The job ends at the pickup, so the pickup is also the destination.
        checked.append(_Request(floor, direction, floor, time))
    return _last_server([_Car(floor, floor) for floor in start_floors], checked, wait=False)


def last_server_sequential(n: int, calls: Sequence[tuple[int, int]]) -> int:
    """Return the index of the car that serves the last call, or -1.

    All n cars start on floor 1, the lowest floor. Each call is (pickup,
    destination) and ends before the next one starts. No cars or no calls
    gives -1. Bad input raises ValueError.
    """
    _check_int(n, "n")
    if n < 0:
        raise ValueError("n must not be negative")
    floors = [1] * n
    chosen = -1
    for pickup, destination in calls:
        for floor in (pickup, destination):
            _check_int(floor, "floor")
            if floor < 1:
                raise ValueError("the lowest floor is 1")
        if pickup == destination:
            raise ValueError("pickup and destination must differ")
        snapshot = [(floor, _IDLE) for floor in floors]
        chosen = nearest_elevator(snapshot, pickup, _heading(pickup, destination))
        if chosen != -1:
            floors[chosen] = destination
    return chosen


def last_server_overlapping(
    cars: Sequence[tuple[int, int]],
    calls: Sequence[tuple[int, int, int]],
    wait: bool = False,
) -> int:
    """Return the index of the car that serves the last call, or -1.

    Each car is (floor, end_floor) at time 0, and equal floors mean an idle
    car. Each call is (pickup, destination, time), in order of time. With
    wait, a call that no car may take stays in line until one may. Without
    it, the call is lost. No cars or no calls gives -1. Bad input raises
    ValueError.
    """
    for floor, end in cars:
        _check_int(floor, "car floor")
        _check_int(end, "end floor")
    checked, previous = [], 0
    for pickup, destination, time in calls:
        _check_int(pickup, "pickup")
        _check_int(destination, "destination")
        if pickup == destination:
            raise ValueError("pickup and destination must differ")
        _check_time(time, previous)
        previous = time
        checked.append(_Request(pickup, _heading(pickup, destination), destination, time))
    return _last_server([_Car(floor, end) for floor, end in cars], checked, wait)


# ---------------------------------------------------------------------------
# Variant 4: do not touch every car on every request.
# ---------------------------------------------------------------------------

class ElevatorDispatcher:
    """Answers requests one at a time, under the rules of last_server_timed."""

    def __init__(self, start_floors: Sequence[int]) -> None:
        """Create idle cars on start_floors at time 0."""
        for floor in start_floors:
            _check_int(floor, "start floor")
        self._now = 0
        # Each group is a sorted list of (key, car). A key never changes while
        # its car stays in the group:
        #   idle: floor.  up: floor - time.  down: floor + time.
        self._groups: dict[str, list[tuple[int, int]]] = {
            _IDLE: sorted((floor, car) for car, floor in enumerate(start_floors)),
            _UP: [],
            _DOWN: [],
        }
        self._idle_floor = dict(enumerate(start_floors))
        # For a moving car: (direction, key, last stop).
        self._trips: dict[int, tuple[str, int, int]] = {}
        # (arrival time, car). An entry is out of date if the trip got longer.
        self._arrivals: list[tuple[int, int]] = []

    def request(self, floor: int, direction: str, time: int) -> int:
        """Return the index of the car that takes this request, or -1.

        Times must not decrease from one request to the next. Bad input raises
        ValueError and changes nothing.
        """
        _check_int(floor, "floor")
        _check_direction(direction)
        _check_time(time, self._now)
        self._now = time
        self._stop_arrived_cars()

        options = self._closest_idle(floor)
        moving = self._closest_moving(floor, direction)
        if moving is not None:
            options.append(moving)
        if not options:
            return -1
        _, car = min(options)
        if car in self._trips:
            self._extend(car, floor)
        elif self._idle_floor[car] != floor:
            self._start(car, floor)
        return car

    @staticmethod
    def _arrival_time(direction: str, key: int, stop: int) -> int:
        # Solve key + t = stop for a rising car and key - t = stop for a falling one.
        return stop - key if direction == _UP else key - stop

    def _remove(self, group: str, entry: tuple[int, int]) -> None:
        cars = self._groups[group]
        del cars[bisect_left(cars, entry)]

    def _stop_arrived_cars(self) -> None:
        while self._arrivals and self._arrivals[0][0] <= self._now:
            arrival, car = heapq.heappop(self._arrivals)
            trip = self._trips.get(car)
            if trip is None or self._arrival_time(*trip) != arrival:
                continue  # the trip was extended after this entry was made
            direction, key, stop = trip
            del self._trips[car]
            self._remove(direction, (key, car))
            insort(self._groups[_IDLE], (stop, car))
            self._idle_floor[car] = stop

    def _closest_idle(self, floor: int) -> list[tuple[int, int]]:
        """Return up to two (distance, car) pairs, one from each side."""
        idle = self._groups[_IDLE]
        found = []
        above = bisect_left(idle, (floor, -1))
        if above < len(idle):
            found.append((idle[above][0] - floor, idle[above][1]))
        if above > 0:
            level = idle[above - 1][0]
            # Several cars can share that floor, so step back to the first one.
            car = idle[bisect_left(idle, (level, -1))][1]
            found.append((floor - level, car))
        return found

    def _closest_moving(self, floor: int, direction: str) -> Optional[tuple[int, int]]:
        cars = self._groups[direction]
        if direction == _UP:
            # The car is at key + now, and it must not be above the floor.
            limit = floor - self._now
            end = bisect_right(cars, (limit, float("inf")))
            if end == 0:
                return None
            key = cars[end - 1][0]
            return limit - key, cars[bisect_left(cars, (key, -1))][1]
        # The car is at key - now, and it must not be below the floor.
        limit = floor + self._now
        start = bisect_left(cars, (limit, -1))
        if start == len(cars):
            return None
        return cars[start][0] - limit, cars[start][1]

    def _start(self, car: int, stop: int) -> None:
        """Send an idle car to stop, which is not its current floor."""
        level = self._idle_floor.pop(car)
        self._remove(_IDLE, (level, car))
        direction = _heading(level, stop)
        key = level - self._now if direction == _UP else level + self._now
        insort(self._groups[direction], (key, car))
        self._set_trip(car, direction, key, stop)

    def _extend(self, car: int, stop: int) -> None:
        direction, key, old_stop = self._trips[car]
        farther = max(old_stop, stop) if direction == _UP else min(old_stop, stop)
        if farther != old_stop:
            self._set_trip(car, direction, key, farther)

    def _set_trip(self, car: int, direction: str, key: int, stop: int) -> None:
        self._trips[car] = (direction, key, stop)
        heapq.heappush(self._arrivals, (self._arrival_time(direction, key, stop), car))


if __name__ == "__main__":
    print(nearest_elevator([(1, _UP), (9, _DOWN), (4, _IDLE), (6, _UP)], 5, _UP))
    print(last_server_timed([1, 10], [(5, _UP, 0), (8, _UP, 2), (9, _DOWN, 7)]))
