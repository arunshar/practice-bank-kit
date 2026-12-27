"""Walking distance on a line where relay points carry a package forward.

Sort the points once and sweep from left to right, taking each relay point that
is still usable. The fewest-steps variant is solved greedily.
"""
from typing import Iterable, List


def _check(value: object, name: str, minimum: int) -> None:
    """Raise ValueError unless value is a non-boolean integer >= minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


def _prepare(points: Iterable[int], target: int, length: int) -> List[int]:
    """Validate the arguments and return the positions in increasing order."""
    values = list(points)
    for value in values:
        _check(value, "position", 0)
    _check(target, "target", 0)
    _check(length, "length", 1)
    return sorted(values)


def relays_used(relays: Iterable[int], target: int, jump: int = 10) -> List[int]:
    """Return the relay points used, in order, on the way from 0 to target."""
    ordered = _prepare(relays, target, jump)
    used: List[int] = []
    position = 0
    for relay in ordered:
        if position >= target or relay >= target:
            break
        if relay <= position:  # skip points we have already passed
            continue
        used.append(relay)
        position = relay + jump
    return used


def walking_distance(relays: Iterable[int], target: int, jump: int = 10) -> int:
    """Return the total distance walked to reach or pass target."""
    position = 0
    walked = 0
    for relay in relays_used(relays, target, jump):
        walked += relay - position
        position = relay + jump
    # Walk whatever remains after the last ride.
    return walked + (target - position)


def fewest_steps(spots: Iterable[int], target: int, reach: int = 10) -> int:
    """Return the fewest steps of at most reach units from 0 to target, or -1."""
    stops = [s for s in _prepare(spots, target, reach) if s < target]
    stops.append(target)

    position = 0
    steps = 0
    while position < target:
        # Greedy choice: jump to the furthest stop within reach.
        reachable = [s for s in stops if position < s <= position + reach]
        if not reachable:
            return -1
        position = reachable[-1]
        steps += 1
    return steps
