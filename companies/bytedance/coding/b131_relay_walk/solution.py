"""b131: walking distance with relay points that carry you forward."""
from typing import Iterable, List


def _require_int(value: object, name: str, minimum: int) -> None:
    """Raise ValueError unless value is a plain integer of at least minimum."""
    # bool is a subclass of int, so it is rejected by name.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


def _checked_sorted(points: Iterable[int], name: str) -> List[int]:
    """Validate every position and return them in increasing order."""
    values = list(points)
    for value in values:
        _require_int(value, name, 0)
    return sorted(values)


def relays_used(relays: Iterable[int], target: int, jump: int = 10) -> List[int]:
    """Return, in order, the relay points used on the way from 0 to target."""
    _require_int(target, "target", 0)
    _require_int(jump, "jump", 1)
    used: List[int] = []
    position = 0
    for relay in _checked_sorted(relays, "relay"):
        if position >= target or relay >= target:
            break
        if relay < position:  # already behind us, repeats land here too
            continue
        used.append(relay)
        position = relay + jump
    return used


def walking_distance(relays: Iterable[int], target: int, jump: int = 10) -> int:
    """Return the total distance walked from position 0 until target is reached or passed."""
    position = 0
    walked = 0
    for relay in relays_used(relays, target, jump):
        walked += relay - position
        position = relay + jump
    # The last carry may pass the target, and then nothing is left to walk.
    return walked + max(0, target - position)


def fewest_steps(spots: Iterable[int], target: int, reach: int = 10) -> int:
    """Return the fewest forward steps from 0 to target, or -1 if it cannot be reached.

    Each step covers at most reach units and ends on a listed spot or on target.
    """
    _require_int(target, "target", 0)
    _require_int(reach, "reach", 1)
    stops = [s for s in _checked_sorted(spots, "spot") if s < target]
    stops.append(target)

    steps = 0
    position = 0   # where the current step starts
    furthest = 0   # the furthest stop found so far within reach of position
    for stop in stops:
        if stop - position > reach:
            # Take the step to the furthest stop, then look again from there.
            position = furthest
            steps += 1
            if stop - position > reach:
                return -1
        furthest = stop
    return steps + (1 if furthest > position else 0)
