"""l050: aircraft turnaround with runways and gates.

Part 1 uses runways only. Part 2 adds gates and taxi time. Two variants change
the booking order and the set of gates that an aircraft may use.
"""

from __future__ import annotations

import heapq
from typing import NamedTuple, Sequence


class RunwayUse(NamedTuple):
    """One row of the part 1 answer. The runway is busy in [start, end)."""

    aircraft_id: int
    runway_id: int
    start: int
    end: int


class Turnaround(NamedTuple):
    """One row of the answer for a full visit: land, use a gate, depart."""

    aircraft_id: int
    landing_runway: int
    landing_start: int
    gate_id: int
    gate_start: int
    departure_runway: int
    departure_start: int
    departure_end: int


class _Pool:
    """Interchangeable resources, kept in a heap of (free_time, resource_id)."""

    def __init__(self, resource_ids: Sequence[int]) -> None:
        self._heap = [(0, resource_id) for resource_id in resource_ids]
        heapq.heapify(self._heap)

    def head(self) -> tuple[int, int]:
        """Return (free_time, id) of the resource that the rule picks next."""
        return self._heap[0]

    def book(self, ready: int, duration: int) -> tuple[int, int]:
        """Book the head for `duration` from `ready` on. Return (id, start)."""
        free_time, resource_id = self._heap[0]
        start = max(ready, free_time)
        heapq.heapreplace(self._heap, (start + duration, resource_id))
        return resource_id, start


def _check_int(value: object, name: str) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be an integer of at least 0, got {value!r}")


def _check_ids(ids: Sequence[int], name: str) -> None:
    if not ids:
        raise ValueError(f"at least one {name} is needed")
    for value in ids:
        _check_int(value, f"{name} id")
    if len(set(ids)) != len(ids):
        raise ValueError(f"{name} ids must be distinct")


def _check_aircraft(aircraft: Sequence[tuple[int, ...]], width: int) -> None:
    for row in aircraft:
        if len(row) != width:
            raise ValueError(f"each aircraft row needs {width} values, got {row!r}")
        for value in row:
            _check_int(value, "aircraft value")
    if len({row[0] for row in aircraft}) != len(aircraft):
        raise ValueError("aircraft ids must be distinct")


def assign_runways(
    aircraft: Sequence[tuple[int, int, int, int]], runway_ids: Sequence[int]
) -> list[RunwayUse]:
    """Return one (aircraft_id, runway_id, start, end) row per aircraft.

    Each input row is (aircraft_id, arrival, landing_time, departure_time).
    The aircraft holds one runway for landing_time + departure_time. Rows come
    back in input order. Bad input raises ValueError.
    """
    _check_aircraft(aircraft, 4)
    _check_ids(runway_ids, "runway")
    runways = _Pool(runway_ids)
    answer: dict[int, RunwayUse] = {}
    for aircraft_id, arrival, landing, departure in sorted(
        aircraft, key=lambda row: (row[1], row[0])
    ):
        duration = landing + departure
        runway_id, start = runways.book(arrival, duration)
        answer[aircraft_id] = RunwayUse(aircraft_id, runway_id, start, start + duration)
    return [answer[row[0]] for row in aircraft]


def _simulate(
    aircraft: Sequence[tuple[int, int, int, int, int, int]],
    runways: _Pool,
    gates_for: dict[int, list[_Pool]],
) -> list[Turnaround]:
    """Serve requests in (time, aircraft id) order.

    gates_for[aircraft_id] lists the gate pools that the aircraft may use.
    """
    by_id = {row[0]: row for row in aircraft}
    # booked[aircraft_id] collects id, start, id, start, ... stage by stage, so
    # its length also tells which stage the aircraft has reached.
    booked: dict[int, list[int]] = {row[0]: [] for row in aircraft}
    requests = [(row[1], row[0]) for row in aircraft]
    heapq.heapify(requests)
    while requests:
        now, aircraft_id = heapq.heappop(requests)
        _, _, landing, departure, taxi, turnaround = by_id[aircraft_id]
        done = booked[aircraft_id]
        if len(done) == 0:  # landing
            resource_id, start = runways.book(now, landing)
            heapq.heappush(requests, (start + landing + taxi, aircraft_id))
        elif len(done) == 2:  # gate
            pool = min(gates_for[aircraft_id], key=_Pool.head)
            resource_id, start = pool.book(now, turnaround)
            heapq.heappush(requests, (start + turnaround + taxi, aircraft_id))
        else:  # departure, the last stage
            resource_id, start = runways.book(now, departure)
        done += [resource_id, start]
    return [
        Turnaround(row[0], *booked[row[0]], booked[row[0]][-1] + row[3])
        for row in aircraft
    ]


def schedule_turnarounds(
    aircraft: Sequence[tuple[int, int, int, int, int, int]],
    runway_ids: Sequence[int],
    gate_ids: Sequence[int],
) -> list[Turnaround]:
    """Return one full visit per aircraft when requests are served in time order.

    Each input row is (aircraft_id, arrival, landing_time, departure_time,
    taxi_time, turnaround_time). Each output row is (aircraft_id,
    landing_runway, landing_start, gate_id, gate_start, departure_runway,
    departure_start, departure_end). Rows come back in input order. Bad input
    raises ValueError.
    """
    _check_aircraft(aircraft, 6)
    _check_ids(runway_ids, "runway")
    _check_ids(gate_ids, "gate")
    gates = [_Pool(gate_ids)]
    return _simulate(aircraft, _Pool(runway_ids), {row[0]: gates for row in aircraft})


def schedule_trip_by_trip(
    aircraft: Sequence[tuple[int, int, int, int, int, int]],
    runway_ids: Sequence[int],
    gate_ids: Sequence[int],
) -> list[Turnaround]:
    """Return one full visit per aircraft when each aircraft books its whole visit.

    The aircraft with the smallest (arrival, aircraft_id) books its landing,
    gate and departure first, and then the next aircraft does the same. The row
    formats and errors are those of schedule_turnarounds.
    """
    _check_aircraft(aircraft, 6)
    _check_ids(runway_ids, "runway")
    _check_ids(gate_ids, "gate")
    runways, gates = _Pool(runway_ids), _Pool(gate_ids)
    answer: dict[int, Turnaround] = {}
    for aircraft_id, arrival, landing, departure, taxi, turnaround in sorted(
        aircraft, key=lambda row: (row[1], row[0])
    ):
        in_runway, land = runways.book(arrival, landing)
        gate_id, park = gates.book(land + landing + taxi, turnaround)
        out_runway, leave = runways.book(park + turnaround + taxi, departure)
        answer[aircraft_id] = Turnaround(
            aircraft_id, in_runway, land, gate_id, park, out_runway, leave, leave + departure
        )
    return [answer[row[0]] for row in aircraft]


def schedule_with_gate_sizes(
    aircraft: Sequence[tuple[int, int, int, int, int, int, int]],
    runway_ids: Sequence[int],
    gates: Sequence[tuple[int, int]],
) -> list[Turnaround]:
    """Return one full visit per aircraft when an aircraft must fit its gate.

    Each aircraft row is the row of schedule_turnarounds with a size at the
    end. Each gate is (gate_id, size), and an aircraft may use a gate whose
    size is at least its own. Output rows are those of schedule_turnarounds.
    Bad input, or an aircraft that fits no gate, raises ValueError.
    """
    _check_aircraft(aircraft, 7)
    _check_ids(runway_ids, "runway")
    for gate in gates:
        if len(gate) != 2:
            raise ValueError(f"each gate needs an id and a size, got {gate!r}")
        _check_int(gate[1], "gate size")
    _check_ids([gate[0] for gate in gates], "gate")
    ids_by_size: dict[int, list[int]] = {}
    for gate_id, size in gates:
        ids_by_size.setdefault(size, []).append(gate_id)
    pools = {size: _Pool(ids) for size, ids in ids_by_size.items()}
    gates_for: dict[int, list[_Pool]] = {}
    for row in aircraft:
        gates_for[row[0]] = [pool for size, pool in pools.items() if size >= row[6]]
        if not gates_for[row[0]]:
            raise ValueError(f"aircraft {row[0]} fits no gate")
    return _simulate([row[:6] for row in aircraft], _Pool(runway_ids), gates_for)
