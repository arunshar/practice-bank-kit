"""m133: estimated delivery time per order from a log of driver events."""
from __future__ import annotations

import heapq
from typing import Iterable

Step = tuple[str, str, int]
TravelTime = tuple[int, int, int]

_DIGITS = frozenset("0123456789")


def _check_count(value: object, name: str) -> int:
    """Return value if it is a non-negative int (bool is refused)."""
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} must be a non-negative integer, got {value!r}")
    return value


class LiveDeliveryBoard:
    """Takes driver events one at a time and reports the drive minutes of each order."""

    def __init__(self, travel_times: Iterable[TravelTime]) -> None:
        """Take (a, b, t) tuples: locations a and b are t minutes apart."""
        # Idea: every driver has an odometer in minutes. An order remembers the
        # reading at its pickup, so its time is the difference of two readings.
        self._pair_minutes: dict[tuple[int, int], int] = {}
        for a, b, t in travel_times:
            self._add_pair(a, b, t)
        self._position: dict[str, int] = {}
        self._odometer: dict[str, int] = {}
        self._load: dict[str, int] = {}                    # orders now held
        self._open: dict[int, tuple[str, int]] = {}        # order -> (driver, reading)
        self._done: dict[int, int] = {}                    # order -> final minutes

    def _add_pair(self, a: int, b: int, t: int) -> None:
        a, b = _check_count(a, "location id"), _check_count(b, "location id")
        t = _check_count(t, "travel time")
        key = (a, b) if a <= b else (b, a)
        if self._pair_minutes.setdefault(key, t) != t and a != b:
            raise ValueError(f"two different times for locations {key}")

    def _drive_minutes(self, start: int, end: int) -> int:
        """Minutes for a drive between two different locations."""
        key = (start, end) if start <= end else (end, start)
        if key not in self._pair_minutes:
            raise ValueError(f"no travel time for locations {key}")
        return self._pair_minutes[key]

    def record(self, driver_id: str, action: str, value: int) -> None:
        """Take the next event. Raise ValueError, and change nothing, if it is invalid."""
        if not isinstance(driver_id, str) or not driver_id:
            raise ValueError(f"driver id must be a non-empty string, got {driver_id!r}")
        if action == "travel":
            self._travel(driver_id, _check_count(value, "location id"))
        elif action == "pickup":
            self._pickup(driver_id, _check_count(value, "order id"))
        elif action == "dropoff":
            self._dropoff(driver_id, _check_count(value, "order id"))
        else:
            raise ValueError(f"unknown action {action!r}")

    def _travel(self, driver: str, location: int) -> None:
        previous = self._position.get(driver)        # None: this is the first travel
        if previous is not None and previous != location and self._load.get(driver, 0):
            # Look up before any write, so that a failure leaves the state alone.
            minutes = self._drive_minutes(previous, location)
            self._odometer[driver] = self._odometer.get(driver, 0) + minutes
        self._position[driver] = location

    def _pickup(self, driver: str, order: int) -> None:
        if order in self._open or order in self._done:
            raise ValueError(f"order {order} was already picked up")
        self._open[order] = (driver, self._odometer.get(driver, 0))
        self._load[driver] = self._load.get(driver, 0) + 1

    def _dropoff(self, driver: str, order: int) -> None:
        holder = self._open.get(order)
        if holder is None or holder[0] != driver:
            raise ValueError(f"driver {driver!r} does not hold order {order}")
        del self._open[order]
        self._load[driver] -= 1
        self._done[order] = self._odometer.get(driver, 0) - holder[1]

    def minutes_so_far(self, order_id: int) -> int:
        """Return the drive minutes of an order up to now, or its final time."""
        if order_id in self._done:
            return self._done[order_id]
        if order_id in self._open:
            driver, reading = self._open[order_id]
            return self._odometer.get(driver, 0) - reading
        raise ValueError(f"order {order_id!r} was never picked up")

    def finished(self) -> dict[int, int]:
        """Return {order_id: minutes} for delivered orders, keys ascending."""
        return {order: self._done[order] for order in sorted(self._done)}

    def _finish_batch(self) -> dict[int, int]:
        if self._open:
            raise ValueError(f"{len(self._open)} order(s) were never dropped off")
        return self.finished()


class _RoadBoard(LiveDeliveryBoard):
    """Same bookkeeping, but a drive takes the quickest route over the roads."""

    def __init__(self, roads: Iterable[TravelTime]) -> None:
        self._roads: dict[int, list[tuple[int, int]]] = {}
        self._from: dict[int, dict[int, int]] = {}         # start -> quickest times
        super().__init__(roads)

    def _add_pair(self, a: int, b: int, t: int) -> None:
        a, b = _check_count(a, "location id"), _check_count(b, "location id")
        t = _check_count(t, "travel time")
        self._roads.setdefault(a, []).append((b, t))
        self._roads.setdefault(b, []).append((a, t))

    def _drive_minutes(self, start: int, end: int) -> int:
        if start not in self._from:
            self._from[start] = self._quickest_from(start)
        if end not in self._from[start]:
            raise ValueError(f"no route from {start} to {end}")
        return self._from[start][end]

    def _quickest_from(self, start: int) -> dict[int, int]:
        """Dijkstra's algorithm. Travel times are never negative."""
        best = {start: 0}
        queue = [(0, start)]
        while queue:
            so_far, here = heapq.heappop(queue)
            if so_far > best[here]:
                continue                                   # stale queue entry
            for there, cost in self._roads.get(here, ()):
                total = so_far + cost
                if there not in best or total < best[there]:
                    best[there] = total
                    heapq.heappush(queue, (total, there))
        return best


def estimate_delivery_times(order_steps: Iterable[Step],
                            travel_times: Iterable[TravelTime]) -> dict[int, int]:
    """Return {order_id: estimated delivery minutes}, keys ascending."""
    board = LiveDeliveryBoard(travel_times)
    for driver_id, action, value in order_steps:
        board.record(driver_id, action, value)
    return board._finish_batch()


def estimate_delivery_times_by_roads(order_steps: Iterable[Step],
                                     roads: Iterable[TravelTime]) -> dict[int, int]:
    """Like estimate_delivery_times, but each drive takes the quickest route over roads."""
    board = _RoadBoard(roads)
    for driver_id, action, value in order_steps:
        board.record(driver_id, action, value)
    return board._finish_batch()


def _number(token: str) -> int:
    """Parse a non-negative integer written with ASCII digits only."""
    if not token or not set(token) <= _DIGITS:
        raise ValueError(f"not a non-negative integer: {token!r}")
    return int(token)


def _block(lines: list[list[str]], start: int) -> tuple[list[list[str]], int]:
    """Read a count line and that many 3-token rows. Return the rows and next index."""
    if start >= len(lines) or len(lines[start]) != 1:
        raise ValueError("expected a count line")
    count = _number(lines[start][0])
    end = start + 1 + count
    rows = lines[start + 1:end]
    if len(rows) != count or any(len(row) != 3 for row in rows):
        raise ValueError(f"expected {count} rows of three fields")
    return rows, end


def estimate_from_text(text: str) -> str:
    """Read the text input form and return one 'order_id time' line per order."""
    lines = [line.split() for line in text.splitlines() if line.strip()]
    step_rows, after_steps = _block(lines, 0)
    time_rows, end = _block(lines, after_steps)
    if end != len(lines):
        raise ValueError("unexpected lines after the travel times")
    steps = [(driver, action, _number(value)) for driver, action, value in step_rows]
    times = [(_number(a), _number(b), _number(t)) for a, b, t in time_rows]
    result = estimate_delivery_times(steps, times)
    return "\n".join(f"{order} {minutes}" for order, minutes in result.items())
