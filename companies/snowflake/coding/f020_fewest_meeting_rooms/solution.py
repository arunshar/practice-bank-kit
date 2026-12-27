"""f020: Minimum meeting rooms, with a bus fleet variant.

A meeting (start, end) uses its room from start up to, but not including, end.
A bus that arrives at time t can leave again from time t + turnaround.
"""

from __future__ import annotations

import heapq
from collections import defaultdict, deque
from collections.abc import Iterable, Mapping, Sequence

Interval = tuple[int, int]
StationTrip = tuple[int, int, str, str]


def _checked_times(start: object, end: object, entry: object) -> Interval:
    """Return (start, end), or raise ValueError."""
    if type(start) is not int or type(end) is not int:
        raise ValueError(f"times must be integers: {entry!r}")
    if start >= end:
        raise ValueError(f"the start must come before the end: {entry!r}")
    return start, end


def _checked_intervals(intervals: Iterable[Sequence[int]]) -> list[Interval]:
    """Return the intervals as tuples, or raise ValueError."""
    checked: list[Interval] = []
    for entry in intervals:
        try:
            start, end = entry
        except (TypeError, ValueError):
            raise ValueError(f"each entry must be a pair: {entry!r}") from None
        checked.append(_checked_times(start, end, entry))
    return checked


def _check_station(name: object) -> None:
    if not isinstance(name, str) or not name:
        raise ValueError(f"a station must be a non-empty string: {name!r}")


def _checked_station_trips(trips: Iterable[Sequence[object]]) -> list[StationTrip]:
    """Return the station trips as tuples, or raise ValueError."""
    checked: list[StationTrip] = []
    for entry in trips:
        try:
            departure, arrival, origin, target = entry
        except (TypeError, ValueError):
            raise ValueError(f"each trip must have four parts: {entry!r}") from None
        _check_station(origin)
        _check_station(target)
        checked.append((*_checked_times(departure, arrival, entry), origin, target))
    return checked


def _check_turnaround(turnaround: object) -> None:
    if type(turnaround) is not int or turnaround < 0:
        raise ValueError(f"turnaround must be an integer >= 0: {turnaround!r}")


def _largest_shortfall(needed: Iterable[int], freed: Iterable[int]) -> int:
    """Return the most by which needs outnumber frees at any moment.

    A free at time t counts for a need at time t. The result is at least 0.
    """
    freed_times = sorted(freed)
    worst = 0
    returned = 0  # how many frees the sweep has passed
    for opened, time in enumerate(sorted(needed), 1):
        while returned < len(freed_times) and freed_times[returned] <= time:
            returned += 1
        worst = max(worst, opened - returned)
    return worst


def min_meeting_rooms(intervals: Iterable[Sequence[int]]) -> int:
    """Return the fewest rooms that can hold every meeting.

    Each entry is (start, end). A meeting that ends at time t frees its room
    for one that starts at t. Return 0 if there are no meetings. Raise
    ValueError unless every entry is a pair of integers with start < end.
    """
    checked = _checked_intervals(intervals)
    return _largest_shortfall(
        (start for start, _ in checked), (end for _, end in checked)
    )


def min_buses(trips: Iterable[Sequence[int]], *, turnaround: int) -> int:
    """Return the fewest buses that can run every trip, ignoring stations.

    Each entry is (departure, arrival). A bus that arrives at time t can leave
    again at any time from t + turnaround. Return 0 if there are no trips.
    Raise ValueError unless every entry is a pair of integers with
    departure < arrival, and turnaround is an integer of at least 0.
    """
    _check_turnaround(turnaround)
    in_use: list[int] = []  # heap of the times at which used buses are ready
    fleet = 0
    for departure, arrival in sorted(_checked_intervals(trips)):
        while in_use and in_use[0] <= departure:
            heapq.heappop(in_use)
        heapq.heappush(in_use, arrival + turnaround)
        fleet = max(fleet, len(in_use))
    return fleet


def min_buses_with_stations(
    trips: Iterable[Sequence[object]], *, turnaround: int
) -> int:
    """Return the fewest buses when a bus never moves without passengers.

    Each entry is (departure, arrival, from_station, to_station). A bus can
    start the day anywhere. After that, it can only leave from the station
    where its last trip ended, from time arrival + turnaround. Return 0 if
    there are no trips. Raise ValueError unless times are integers with
    departure < arrival, stations are non-empty strings, and turnaround is an
    integer of at least 0.
    """
    _check_turnaround(turnaround)
    departures: defaultdict[str, list[int]] = defaultdict(list)
    ready: defaultdict[str, list[int]] = defaultdict(list)
    for departure, arrival, origin, target in _checked_station_trips(trips):
        departures[origin].append(departure)
        ready[target].append(arrival + turnaround)
    # Every trip runs, so the times at which buses become ready at a station
    # are known in advance. Each station is therefore a separate count.
    return sum(
        _largest_shortfall(times, ready.get(station, ()))
        for station, times in departures.items()
    )


def min_buses_with_empty_moves(
    trips: Iterable[Sequence[object]],
    travel_time: Mapping[tuple[str, str], int],
    *,
    turnaround: int,
) -> int:
    """Return the fewest buses when a bus may drive empty between two trips.

    Each entry is (departure, arrival, from_station, to_station), and
    travel_time[(a, b)] is the time to drive empty from a to b. A missing pair
    is not allowed, and staying at one station takes 0. After a trip that
    arrives at a, a bus can start a trip at b from time
    arrival + turnaround + travel_time[(a, b)]. Return 0 if there are no trips.
    Raise ValueError for the bad trips and turnaround values that
    min_buses_with_stations rejects, for a key that is not a pair of
    non-empty strings, for a time that is not an integer of at least 0, and
    for a nonzero time from a station to itself.
    """
    _check_turnaround(turnaround)
    for pair, time in travel_time.items():
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError(f"each key must be a pair of stations: {pair!r}")
        _check_station(pair[0])
        _check_station(pair[1])
        if type(time) is not int or time < 0:
            raise ValueError(f"a travel time must be an integer >= 0: {time!r}")
        if pair[0] == pair[1] and time != 0:
            raise ValueError(f"staying at a station must take 0: {pair!r}")

    ordered = sorted(_checked_station_trips(trips))
    # followers[i] lists the trips that the bus of trip i could run next.
    followers: list[list[int]] = []
    for _, arrival, _, here in ordered:
        options: list[int] = []
        for j, (departure, _, there, _) in enumerate(ordered):
            move = 0 if here == there else travel_time.get((here, there))
            if move is not None and arrival + turnaround + move <= departure:
                options.append(j)
        followers.append(options)
    # Each link "the bus of i runs j next" saves one bus.
    return len(ordered) - _max_matching(followers)


def _max_matching(options: list[list[int]]) -> int:
    """Return the most left items that can each get a different right item.

    Left item i may take any right item in options[i]. Both sides have the
    same size. The search uses a queue, so there is no recursion limit.
    """
    size = len(options)
    owner = [-1] * size  # right item -> left item that holds it
    held = [-1] * size  # left item -> right item that it holds
    matched = 0
    for root in range(size):
        reached_from: dict[int, int] = {}  # right item -> left item before it
        queue = deque([root])
        end = -1
        while queue and end < 0:
            left = queue.popleft()
            for right in options[left]:
                if right in reached_from:
                    continue
                reached_from[right] = left
                if owner[right] < 0:
                    end = right
                    break
                queue.append(owner[right])
        if end < 0:
            continue
        matched += 1
        while end >= 0:  # walk back and shift every choice along the path
            left = reached_from[end]
            owner[end] = left
            held[left], end = end, held[left]
    return matched


def assign_rooms(intervals: Iterable[Sequence[int]]) -> list[int]:
    """Return a room number for each meeting, in input order.

    Handle meetings by start time, with equal starts in input order. Give each
    one the lowest room number, counting from 0, that is free at its start.
    Raise ValueError unless every entry has start < end.
    """
    checked = _checked_intervals(intervals)
    rooms = [0] * len(checked)
    free: list[int] = []
    busy: list[tuple[int, int]] = []  # (end time, room)
    opened = 0
    for index in sorted(range(len(checked)), key=lambda i: checked[i][0]):
        start, end = checked[index]
        while busy and busy[0][0] <= start:
            heapq.heappush(free, heapq.heappop(busy)[1])
        if free:
            room = heapq.heappop(free)
        else:
            room = opened
            opened += 1
        rooms[index] = room
        heapq.heappush(busy, (end, room))
    return rooms
