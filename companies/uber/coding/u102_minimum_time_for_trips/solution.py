"""u102: the smallest time by which a fleet finishes a number of trips."""

from typing import Callable, Sequence


def _check_int(value: int, lowest: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < lowest:
        raise ValueError(f"{name} must be an integer of at least {lowest}")


def _check_fleet(time: Sequence[int]) -> None:
    if len(time) == 0:
        raise ValueError("time must not be empty")
    for duration in time:
        _check_int(duration, 1, "every trip duration")


def _first_true(low: int, high: int, holds: Callable[[int], bool]) -> int:
    """Binary search. `holds` is false then true, and holds(high) is true."""
    while low < high:
        middle = (low + high) // 2
        if holds(middle):
            high = middle
        else:
            low = middle + 1
    return low


def minimum_time(time: Sequence[int], total_trips: int) -> int:
    """Return the smallest time by which at least `total_trips` trips are finished."""
    _check_fleet(time)
    _check_int(total_trips, 1, "total_trips")
    # The fastest bus alone is enough by this time.
    high = min(time) * total_trips
    return _first_true(
        0, high, lambda t: sum(t // d for d in time) >= total_trips
    )


def minimum_time_with_ready_times(
    time: Sequence[int], ready: Sequence[int], total_trips: int
) -> int:
    """Same answer as `minimum_time` when bus i cannot start before ready[i]."""
    _check_fleet(time)
    _check_int(total_trips, 1, "total_trips")
    if len(ready) != len(time):
        raise ValueError("ready must have one entry per bus")
    for start in ready:
        _check_int(start, 0, "every ready time")
    buses = list(zip(time, ready))
    # The earliest time at which some single bus could do all the trips.
    high = min(start + d * total_trips for d, start in buses)
    # A bus that is not ready yet has finished 0 trips, never a negative number.
    return _first_true(
        0,
        high,
        lambda t: sum(max(0, t - start) // d for d, start in buses) >= total_trips,
    )


def minimum_time_with_rest(
    time: Sequence[int], rest: int, total_trips: int
) -> int:
    """Same answer as `minimum_time` when a bus rests `rest` units between trips."""
    _check_fleet(time)
    _check_int(rest, 0, "rest")
    _check_int(total_trips, 1, "total_trips")
    high = min(time) * total_trips + rest * (total_trips - 1)
    # k trips end at k * d + (k - 1) * rest, so k <= (t + rest) // (d + rest).
    return _first_true(
        0,
        high,
        lambda t: sum((t + rest) // (d + rest) for d in time) >= total_trips,
    )
