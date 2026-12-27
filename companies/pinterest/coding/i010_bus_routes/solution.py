"""i010: Fewest buses between two stops."""

from __future__ import annotations

import heapq
from collections import defaultdict, deque
from typing import Optional, Sequence

Ride = tuple[int, int, int]  # (bus, board_stop, exit_stop)


def _check_stop(stop: int) -> None:
    """Raise ValueError unless stop is an integer of at least 0."""
    if type(stop) is not int or stop < 0:
        raise ValueError(f"invalid stop id: {stop!r}")


def _buses_by_stop(routes: Sequence[Sequence[int]]) -> dict[int, list[int]]:
    """Map each stop to the buses that serve it, and check every stop id."""
    buses_at: dict[int, list[int]] = defaultdict(list)
    for bus, route in enumerate(routes):
        for stop in route:
            _check_stop(stop)
            buses_at[stop].append(bus)
    return dict(buses_at)  # a plain dict, so a lookup never adds a key


def numBusesToDestination(
    routes: Sequence[Sequence[int]], source: int, target: int
) -> int:
    """Return the fewest buses to board from source to target.

    Return 0 when source equals target and -1 when no trip exists.
    Raise ValueError for a stop id that is not an integer of at least 0.
    """
    _check_stop(source)
    _check_stop(target)
    if source == target:
        return 0

    buses_at = _buses_by_stop(routes)
    if target not in buses_at:
        return -1

    # Breadth-first search in which a node is a bus, not a stop.
    boarded = set(buses_at.get(source, ()))
    seen_stops = {source}
    queue = deque((bus, 1) for bus in boarded)
    while queue:
        bus, count = queue.popleft()
        for stop in routes[bus]:
            if stop == target:
                return count
            if stop in seen_stops:
                continue  # its buses are already in the queue
            seen_stops.add(stop)
            for next_bus in buses_at[stop]:
                if next_bus not in boarded:
                    boarded.add(next_bus)
                    queue.append((next_bus, count + 1))
    return -1


def bus_itinerary(
    routes: Sequence[Sequence[int]], source: int, target: int
) -> Optional[list[Ride]]:
    """Return one trip with the fewest buses as (bus, board_stop, exit_stop).

    Return [] when source equals target and None when no trip exists.
    Raise ValueError for a stop id that is not an integer of at least 0.
    """
    _check_stop(source)
    _check_stop(target)
    if source == target:
        return []

    buses_at = _buses_by_stop(routes)
    # came_from[bus] = (stop where we board it, bus that took us there)
    came_from: dict[int, tuple[int, Optional[int]]] = {
        bus: (source, None) for bus in buses_at.get(source, ())
    }
    seen_stops = {source}
    queue = deque(came_from)
    while queue:
        bus = queue.popleft()
        for stop in routes[bus]:
            if stop == target:
                rides: list[Ride] = []
                exit_stop, current = target, bus
                while current is not None:
                    board_stop, previous = came_from[current]
                    rides.append((current, board_stop, exit_stop))
                    exit_stop, current = board_stop, previous
                return rides[::-1]
            if stop in seen_stops:
                continue
            seen_stops.add(stop)
            for next_bus in buses_at[stop]:
                if next_bus not in came_from:
                    came_from[next_bus] = (stop, bus)
                    queue.append(next_bus)
    return None


def buses_to_all_stops(
    routes: Sequence[Sequence[int]], source: int
) -> dict[int, int]:
    """Return {stop: fewest buses from source} for every reachable stop.

    The source itself maps to 0. Unreachable stops are left out.
    Raise ValueError for a stop id that is not an integer of at least 0.
    """
    _check_stop(source)
    buses_at = _buses_by_stop(routes)
    fewest = {source: 0}
    boarded: set[int] = set()
    queue = deque([source])
    while queue:
        here = queue.popleft()
        for bus in buses_at.get(here, ()):
            if bus in boarded:
                continue
            boarded.add(bus)
            for stop in routes[bus]:
                if stop not in fewest:
                    fewest[stop] = fewest[here] + 1
                    queue.append(stop)
    return fewest


def num_one_way_buses(
    routes: Sequence[Sequence[int]], source: int, target: int
) -> int:
    """Return the fewest buses when each bus drives its list once, forward.

    Return 0 when source equals target and -1 when no trip exists.
    Raise ValueError for a stop id that is not an integer of at least 0.
    """
    _check_stop(source)
    _check_stop(target)
    if source == target:
        return 0

    visits: dict[int, list[tuple[int, int]]] = defaultdict(list)
    for bus, route in enumerate(routes):
        for position, stop in enumerate(route):
            _check_stop(stop)
            visits[stop].append((bus, position))

    # Positions from scanned_from[bus] to the end were already handled.
    scanned_from = [len(route) for route in routes]
    fewest = {source: 0}
    queue = deque([source])
    while queue:
        here = queue.popleft()
        for bus, position in visits.get(here, ()):
            # Only the part between this boarding and the scanned end is new.
            for later in range(position + 1, scanned_from[bus]):
                stop = routes[bus][later]
                if stop not in fewest:
                    fewest[stop] = fewest[here] + 1
                    if stop == target:
                        return fewest[stop]
                    queue.append(stop)
            scanned_from[bus] = min(scanned_from[bus], position + 1)
    return -1


def cheapest_fare(
    routes: Sequence[Sequence[int]],
    fares: Sequence[int],
    source: int,
    target: int,
) -> int:
    """Return the lowest total fare when boarding bus i costs fares[i].

    Return 0 when source equals target and -1 when no trip exists.
    Raise ValueError for a stop id or a fare that is not an integer of at
    least 0, or a fare list whose length differs from routes.
    """
    _check_stop(source)
    _check_stop(target)
    if len(fares) != len(routes):
        raise ValueError("there must be exactly one fare per route")
    if any(type(fare) is not int or fare < 0 for fare in fares):
        raise ValueError("fares must be integers of at least 0")
    if source == target:
        return 0

    buses_at = _buses_by_stop(routes)
    best = {source: 0}
    boarded: set[int] = set()
    heap = [(0, source)]
    while heap:
        cost, here = heapq.heappop(heap)
        if here == target:
            return cost
        if cost > best[here]:
            continue  # an older, more expensive entry
        for bus in buses_at.get(here, ()):
            # Stops leave the heap in cost order, so the first boarding of a
            # bus is also its cheapest boarding.
            if bus in boarded:
                continue
            boarded.add(bus)
            new_cost = cost + fares[bus]
            for stop in routes[bus]:
                if stop not in best or new_cost < best[stop]:
                    best[stop] = new_cost
                    heapq.heappush(heap, (new_cost, stop))
    return -1
