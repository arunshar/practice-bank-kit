"""Minimum number of refueling stops, with three variants."""

import heapq
from typing import List, Optional, Sequence, Tuple

Station = Tuple[int, int]  # (position, fuel)

_ASCII_DIGITS = frozenset("0123456789")


def _validate(target: int, start_fuel: int, stations: Sequence[Station]) -> None:
    """Raise ValueError when the input breaks a stated rule."""
    if target < 1:
        raise ValueError("target must be at least 1")
    if start_fuel < 0:
        raise ValueError("start_fuel must not be negative")
    previous = 0
    for position, fuel in stations:
        if position <= previous:
            raise ValueError("positions must be at least 1 and strictly increase")
        if position >= target:
            raise ValueError("every station must lie before the target")
        if fuel < 1:
            raise ValueError("fuel must be at least 1")
        previous = position


def min_refuel_stops(
    target: int, start_fuel: int, stations: Sequence[Station]
) -> int:
    """Return the fewest stops needed to reach target, or -1 if it is out of reach.

    Raise ValueError for invalid input. The stations are not modified.
    """
    _validate(target, start_fuel, stations)
    passed: List[int] = []  # negated fuel of stations in reach and not used yet
    reach = start_fuel  # farthest position that the fuel taken so far allows
    stops = 0
    index = 0
    while reach < target:
        # Every station within reach becomes a candidate.
        while index < len(stations) and stations[index][0] <= reach:
            heapq.heappush(passed, -stations[index][1])
            index += 1
        if not passed:
            return -1
        reach += -heapq.heappop(passed)
        stops += 1
    return stops


def min_refuel_stops_reordering(
    target: int, start_fuel: int, stations: List[Station]
) -> int:
    """Return the fewest stops needed to reach target, or -1 if it is out of reach.

    The call may reorder the stations list, but it keeps every station in it.
    It builds no second list. Raise ValueError for invalid input, and leave the
    list unchanged in that case.
    """
    _validate(target, start_fuel, stations)
    # The list has three parts:
    #   stations[:size]       max-heap by fuel of stations in reach, not used
    #   stations[size:index]  stations already used
    #   stations[index:]      stations not looked at yet, still in road order
    size = 0
    index = 0
    reach = start_fuel
    stops = 0
    while reach < target:
        while index < len(stations) and stations[index][0] <= reach:
            stations[size], stations[index] = stations[index], stations[size]
            _sift_up(stations, size)
            size += 1
            index += 1
        if size == 0:
            return -1
        size -= 1
        stations[0], stations[size] = stations[size], stations[0]
        _sift_down(stations, size)
        reach += stations[size][1]
        stops += 1
    return stops


def _sift_up(heap: List[Station], child: int) -> None:
    """Move heap[child] up until its parent holds at least as much fuel."""
    while child > 0:
        parent = (child - 1) // 2
        if heap[parent][1] >= heap[child][1]:
            return
        heap[parent], heap[child] = heap[child], heap[parent]
        child = parent


def _sift_down(heap: List[Station], size: int) -> None:
    """Move heap[0] down inside heap[:size] until no child holds more fuel."""
    parent = 0
    while True:
        child = 2 * parent + 1
        if child >= size:
            return
        if child + 1 < size and heap[child + 1][1] > heap[child][1]:
            child += 1
        if heap[parent][1] >= heap[child][1]:
            return
        heap[parent], heap[child] = heap[child], heap[parent]
        parent = child


def refuel_plan(
    target: int, start_fuel: int, stations: Sequence[Station]
) -> Optional[List[int]]:
    """Return the positions of a plan with the fewest stops, in increasing order.

    Return an empty list when no stop is needed, and None when the target is out
    of reach. Raise ValueError for invalid input.
    """
    _validate(target, start_fuel, stations)
    passed: List[Tuple[int, int]] = []  # (-fuel, position)
    chosen: List[int] = []
    reach = start_fuel
    index = 0
    while reach < target:
        while index < len(stations) and stations[index][0] <= reach:
            position, fuel = stations[index]
            heapq.heappush(passed, (-fuel, position))
            index += 1
        if not passed:
            return None
        negated_fuel, position = heapq.heappop(passed)
        reach -= negated_fuel
        chosen.append(position)
    chosen.sort()
    return chosen


def min_refuel_stops_with_capacity(
    target: int, start_fuel: int, stations: Sequence[Station], capacity: int
) -> int:
    """Return the fewest stops when the tank holds at most capacity units.

    A stop fills the tank by the station's fuel, and anything above capacity is
    lost. Return -1 if the target is out of reach. Raise ValueError for invalid
    input, for capacity below 1, and for start_fuel above capacity.
    """
    _validate(target, start_fuel, stations)
    if capacity < 1:
        raise ValueError("capacity must be at least 1")
    if start_fuel > capacity:
        raise ValueError("start_fuel must not exceed capacity")

    # best[k] is the most fuel left at the current position after exactly k
    # stops. A negative value means that k stops cannot get the car here.
    best = [start_fuel]
    here = 0
    for position, fuel in stations:
        distance = position - here
        here = position
        best = [left - distance if left >= distance else -1 for left in best]
        best.append(-1)
        # Going down in k uses each station at most once.
        for k in range(len(best) - 2, -1, -1):
            if best[k] >= 0:
                best[k + 1] = max(best[k + 1], min(capacity, best[k] + fuel))
    for k, left in enumerate(best):
        if left >= target - here:
            return k
    return -1


def solve(text: str) -> str:
    """Read "target start_fuel", n and n lines of "position fuel" from text.

    Return the fewest stops as a string, or "-1". Raise ValueError when a token
    is not made of the digits 0 to 9, when the number of tokens does not match
    n, or when the values are invalid.
    """
    tokens = text.split()
    for token in tokens:
        if not _ASCII_DIGITS.issuperset(token):
            raise ValueError(f"not a whole number: {token!r}")
    numbers = [int(token) for token in tokens]
    if len(numbers) < 3 or len(numbers) != 3 + 2 * numbers[2]:
        raise ValueError("the number of values does not match n")
    target, start_fuel = numbers[0], numbers[1]
    stations = list(zip(numbers[3::2], numbers[4::2]))
    return str(min_refuel_stops(target, start_fuel, stations))
