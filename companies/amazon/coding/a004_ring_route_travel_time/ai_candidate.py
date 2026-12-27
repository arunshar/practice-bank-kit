"""Total travel time around a ring of hubs.

The ring is cut open at hub 1 and stored as prefix sums of the edge times, so
the time of any arc comes from a subtraction. All three public functions share
the same helpers for validation and for the time of a single leg.
"""

from itertools import accumulate
from typing import Iterable, List, Sequence, Tuple

START_HUB = 1


def _validate_times(transition_times: Sequence[int]) -> None:
    """Raise ValueError unless the edge times describe a valid ring."""
    if len(transition_times) < 2:
        raise ValueError("the ring must contain at least two hubs")
    for time in transition_times:
        if isinstance(time, bool) or not isinstance(time, int) or time < 0:
            raise ValueError(f"invalid transition time: {time!r}")


def _validate_hub(hub: int, hub_count: int) -> None:
    """Raise ValueError unless hub is an integer label from 1 to hub_count."""
    if isinstance(hub, bool) or not isinstance(hub, int):
        raise ValueError(f"hub label must be an integer: {hub!r}")
    if hub < 1 or hub > hub_count:
        raise ValueError(f"hub label out of range 1..{hub_count}: {hub}")


def _build_prefix(transition_times: Sequence[int]) -> List[int]:
    """Return clockwise times from hub 1, followed by the full loop time."""
    return list(accumulate(transition_times, initial=0))


def _clockwise_time(prefix: List[int], start: int, end: int) -> int:
    """Return the clockwise travel time from start to end."""
    hub_count = len(prefix) - 1
    _validate_hub(start, hub_count)
    _validate_hub(end, hub_count)
    if end > start:
        return prefix[end - 1] - prefix[start - 1]
    # Travel to the end of the ring, then on from hub 1.
    return prefix[-1] - prefix[start - 1] + prefix[end - 1]


def _shortest_time(prefix: List[int], start: int, end: int) -> int:
    """Return the travel time from start to end in the shorter direction."""
    clockwise = _clockwise_time(prefix, start, end)
    if start == end:
        return 0
    hub_count = len(prefix) - 1
    hops = (end - start) % hub_count
    if hops <= hub_count - hops:
        return clockwise
    return prefix[-1] - clockwise


def _pair_distance(transition_times: Sequence[int], a: int, b: int) -> int:
    """Return the shortest distance between two stops on the ring."""
    prefix = _build_prefix(transition_times)
    return _shortest_time(prefix, a, b)


def min_delivery_time(
    transition_times: Sequence[int], requested_hubs: Iterable[int]
) -> int:
    """Return the minimum time to visit requested_hubs in order from hub 1.

    The drone may fly in either direction on each leg. An empty route takes 0.
    Raise ValueError for an invalid ring or hub label.
    """
    _validate_times(transition_times)
    prefix = _build_prefix(transition_times)
    total = 0
    current = START_HUB
    for hub in requested_hubs:
        total += _shortest_time(prefix, current, hub)
        current = hub
    return total


def clockwise_delivery_time(
    transition_times: Sequence[int], requested_hubs: Iterable[int]
) -> int:
    """Return the time to visit requested_hubs in order, flying clockwise only.

    The route starts at hub 1. An empty route takes 0.
    Raise ValueError for an invalid ring or hub label.
    """
    _validate_times(transition_times)
    prefix = _build_prefix(transition_times)
    total = 0
    current = START_HUB
    for hub in requested_hubs:
        total += _clockwise_time(prefix, current, hub)
        current = hub
    return total


def total_query_distance(
    transition_times: Sequence[int], queries: Iterable[Tuple[int, int]]
) -> int:
    """Return the sum of shortest distances over independent (a, b) pairs.

    The pairs are consumed one at a time, so queries may be a generator.
    Raise ValueError for an invalid ring or stop label.
    """
    _validate_times(transition_times)
    return sum(_pair_distance(transition_times, a, b) for a, b in queries)
