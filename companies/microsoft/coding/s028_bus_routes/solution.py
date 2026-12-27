"""s028: fewest buses between two stops, with the itinerary."""

from collections import defaultdict, deque
from typing import Dict, List, NamedTuple, Optional, Sequence


class Leg(NamedTuple):
    """One ride: the route number, the stop to get on, the stop to get off."""

    route: int
    board: int
    alight: int


def _check_stops(routes: Sequence[Sequence[int]], *stops: int) -> None:
    """Raise ValueError unless every stop label is a plain int."""
    for group in (stops, *routes):
        for stop in group:
            if not isinstance(stop, int) or isinstance(stop, bool):
                raise ValueError(f"a stop must be an int, got {stop!r}")


def _routes_by_stop(routes: Sequence[Sequence[int]]) -> Dict[int, List[int]]:
    """Map each stop to the routes that serve it."""
    serving: Dict[int, List[int]] = defaultdict(list)
    for route, stops in enumerate(routes):
        for stop in stops:
            serving[stop].append(route)
    return serving


def min_buses(source: int, destination: int, routes: Sequence[Sequence[int]]) -> int:
    """Return the fewest buses from source to destination, or -1 if unreachable.

    Return 0 when source equals destination. Raise ValueError for a stop that
    is not an int.
    """
    _check_stops(routes, source, destination)
    if source == destination:
        return 0
    serving = _routes_by_stop(routes)
    # BFS over routes. buses[r] is the number of buses used once we sit in r.
    buses = {route: 1 for route in serving.get(source, ())}
    queue = deque(buses)
    used_stops = {source}  # stops whose route list was already expanded
    while queue:
        route = queue.popleft()
        for stop in routes[route]:
            if stop == destination:
                return buses[route]
            if stop in used_stops:
                continue
            used_stops.add(stop)
            for next_route in serving[stop]:
                if next_route not in buses:
                    buses[next_route] = buses[route] + 1
                    queue.append(next_route)
    return -1


def find_itinerary(
    source: int, destination: int, routes: Sequence[Sequence[int]]
) -> Optional[List[Leg]]:
    """Return the rides of one trip that uses the fewest buses, in order.

    Return an empty list when source equals destination, and None when the
    destination is unreachable. Any trip with the fewest buses is a correct
    answer. Raise ValueError for a stop that is not an int.
    """
    _check_stops(routes, source, destination)
    if source == destination:
        return []
    serving = _routes_by_stop(routes)
    # parent[r] is the route we left to board r, and transfer[r] is the stop
    # where we boarded r. A first route has no parent.
    parent: Dict[int, Optional[int]] = {r: None for r in serving.get(source, ())}
    transfer = {route: source for route in parent}
    queue = deque(parent)
    used_stops = {source}
    while queue:
        route = queue.popleft()
        for stop in routes[route]:
            if stop == destination:
                return _rebuild(route, destination, parent, transfer)
            if stop in used_stops:
                continue
            used_stops.add(stop)
            for next_route in serving[stop]:
                if next_route not in parent:
                    parent[next_route] = route
                    transfer[next_route] = stop
                    queue.append(next_route)
    return None


def _rebuild(
    last_route: int,
    destination: int,
    parent: Dict[int, Optional[int]],
    transfer: Dict[int, int],
) -> List[Leg]:
    """Walk back from the last route to the first one and return the rides."""
    legs: List[Leg] = []
    route: Optional[int] = last_route
    alight = destination
    while route is not None:
        board = transfer[route]
        legs.append(Leg(route, board, alight))
        alight = board  # the previous bus dropped us where we boarded this one
        route = parent[route]
    legs.reverse()
    return legs


def format_itinerary(legs: Optional[Sequence[Leg]]) -> str:
    """Return one line of text for an itinerary.

    Rides read "take route 0, 10 -> 30, transfer to route 1, 30 -> 50".
    An empty itinerary reads "already at the destination", and None reads
    "the destination cannot be reached". Raise ValueError for a negative route
    number, a ride of zero length, or two rides that do not meet.
    """
    if legs is None:
        return "the destination cannot be reached"
    if not legs:
        return "already at the destination"
    parts: List[str] = []
    previous: Optional[Leg] = None
    for leg in legs:
        if leg.route < 0:
            raise ValueError(f"negative route number: {leg.route}")
        if leg.board == leg.alight:
            raise ValueError(f"zero-length ride at stop {leg.board}")
        if previous is not None and previous.alight != leg.board:
            raise ValueError(f"rides do not meet: {previous} then {leg}")
        verb = "take" if previous is None else "transfer to"
        parts.append(f"{verb} route {leg.route}, {leg.board} -> {leg.alight}")
        previous = leg
    return ", ".join(parts)


def buses_to_all_stops(source: int, routes: Sequence[Sequence[int]]) -> Dict[int, int]:
    """Return the fewest buses from source to every reachable stop.

    The source itself maps to 0, and an unreachable stop is absent. Raise
    ValueError for a stop that is not an int.
    """
    _check_stops(routes, source)
    serving = _routes_by_stop(routes)
    buses = {source: 0}
    ridden = set()
    queue = deque([source])
    while queue:
        here = queue.popleft()
        for route in serving.get(here, ()):
            if route in ridden:
                continue
            ridden.add(route)
            for stop in routes[route]:
                if stop not in buses:
                    buses[stop] = buses[here] + 1
                    queue.append(stop)
    return buses


def min_buses_one_way(
    source: int, destination: int, routes: Sequence[Sequence[int]]
) -> int:
    """Return the fewest buses when each route runs only from front to back.

    Return 0 when source equals destination and -1 when the destination is
    unreachable. Raise ValueError for a stop that is not an int.
    """
    _check_stops(routes, source, destination)
    places = defaultdict(list)  # stop -> every (route, position) of that stop
    for route, stops in enumerate(routes):
        for position, stop in enumerate(stops):
            places[stop].append((route, position))
    buses = {source: 0}
    # Everything from position scanned_from[r] to the end of r is already
    # reached, so a later boarding only scans the part in front of it.
    scanned_from = [len(stops) for stops in routes]
    queue = deque([source])
    while queue:
        here = queue.popleft()
        if here == destination:
            return buses[here]
        for route, position in places.get(here, ()):
            for ahead in range(position + 1, scanned_from[route]):
                stop = routes[route][ahead]
                if stop not in buses:
                    buses[stop] = buses[here] + 1
                    queue.append(stop)
            scanned_from[route] = min(scanned_from[route], position + 1)
    return -1
