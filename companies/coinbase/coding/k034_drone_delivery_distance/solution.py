"""Drone delivery along a line with charging stations (bank entry k034).

The package starts at position 0 and must reach ``target``. A person carries it
to a station, and a drone flies it forward from there.
"""

from bisect import bisect_left

FLIGHT_RANGE = 10
"""The default largest forward distance of one flight."""

_ASCII_DIGITS = "0123456789"


def _require_int(value: object, minimum: int, name: str) -> None:
    """Raise ValueError unless value is a plain integer of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


def _ordered(stations: list[int], flight_range: int) -> list[int]:
    """Validate the inputs and return a sorted copy of the stations."""
    _require_int(flight_range, 1, "flight_range")
    for station in stations:
        _require_int(station, 0, "station")
    return sorted(stations)


def _simulate(target: int, stations: list[int], flight_range: int) -> tuple[int, int]:
    """Run the fixed process and return (carried distance, number of flights)."""
    _require_int(target, 1, "target")
    current = walked = flights = 0
    for station in _ordered(stations, flight_range):
        if current >= target or station >= target:
            break
        if station < current:  # the package already passed this station
            continue
        walked += station - current
        current = station + flight_range
        flights += 1
    # No usable station is left, so the person covers whatever remains.
    walked += max(0, target - current)
    return walked, flights


def walking_distance(
    target: int, stations: list[int], flight_range: int = FLIGHT_RANGE
) -> int:
    """Return the distance the person carries the package under the fixed process."""
    walked, _ = _simulate(target, stations, flight_range)
    return walked


def total_distance(
    target: int, stations: list[int], flight_range: int = FLIGHT_RANGE
) -> int:
    """Return the carried distance plus the flown distance.

    Every flight counts its full length, including any part past ``target``.
    """
    walked, flights = _simulate(target, stations, flight_range)
    return walked + flights * flight_range


def least_walking_distance(
    target: int, stations: list[int], flight_range: int = FLIGHT_RANGE
) -> int:
    """Return the smallest carried distance when each landing point is free.

    A flight may land anywhere from its station up to ``flight_range`` ahead.
    """
    _require_int(target, 1, "target")
    flown = 0
    covered_to = 0  # every flyable unit below this point is already counted
    for station in _ordered(stations, flight_range):
        if station >= target:
            break
        end = min(station + flight_range, target)
        if end > covered_to:
            flown += end - max(station, covered_to)
            covered_to = end
    return target - flown


def walking_distances(
    targets: list[int], stations: list[int], flight_range: int = FLIGHT_RANGE
) -> list[int]:
    """Return the carried distance for each target, in the order given."""
    for target in targets:
        _require_int(target, 1, "target")
    # One run with no target records every flight that any target could use.
    takeoffs: list[int] = []
    landings = [0]  # landings[k] is the position after k flights
    walked = [0]  # walked[k] is the carried distance up to the k-th takeoff
    for station in _ordered(stations, flight_range):
        if station >= landings[-1]:
            takeoffs.append(station)
            walked.append(walked[-1] + station - landings[-1])
            landings.append(station + flight_range)

    answers = []
    for target in targets:
        used = bisect_left(takeoffs, target)  # takeoffs strictly before target
        answers.append(walked[used] + max(0, target - landings[used]))
    return answers


def parse_delivery(text: str) -> tuple[int, list[int]]:
    """Read "target, count, positions" text and return (target, stations)."""
    tokens = text.split()
    for token in tokens:
        if any(char not in _ASCII_DIGITS for char in token):
            raise ValueError(f"not a non-negative integer: {token!r}")
    if len(tokens) < 2:
        raise ValueError("the input needs a target and a station count")
    target, count, *stations = (int(token) for token in tokens)
    _require_int(target, 1, "target")
    if count != len(stations):
        raise ValueError(f"expected {count} positions, got {len(stations)}")
    return target, stations
