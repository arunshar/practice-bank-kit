"""a004: total travel time around a ring of stops."""

from itertools import accumulate
from typing import Iterable, Sequence


def _is_int(value: object) -> bool:
    """Accept real integers only. bool is a subclass of int, so exclude it."""
    return isinstance(value, int) and not isinstance(value, bool)


class _Ring:
    """A ring of hubs labeled 1 to m in clockwise order.

    transition_times[i] is the travel time between hub i + 1 and the next hub
    clockwise. The last entry joins hub m to hub 1. Raise ValueError for fewer
    than two entries, a negative entry or an entry that is not an integer.
    """

    def __init__(self, transition_times: Sequence[int]) -> None:
        if len(transition_times) < 2:
            raise ValueError("a ring needs at least two hubs")
        if any(not _is_int(t) or t < 0 for t in transition_times):
            raise ValueError("transition times must be non-negative integers")
        self._size = len(transition_times)
        # _position[h - 1] is the clockwise time from hub 1 to hub h.
        # The extra last entry is the time of one full loop.
        self._position = list(accumulate(transition_times, initial=0))
        self._loop = self._position[-1]

    def _check(self, hub: int) -> None:
        # Without this check, label 0 would silently read the end of the list.
        if not _is_int(hub) or not 1 <= hub <= self._size:
            raise ValueError(f"hub label must be from 1 to {self._size}: {hub!r}")

    def clockwise_time(self, start: int, end: int) -> int:
        """Return the clockwise travel time from start to end.

        Return 0 when start equals end. Raise ValueError for a bad label.
        """
        self._check(start)
        self._check(end)
        gap = self._position[end - 1] - self._position[start - 1]
        # Compare labels, not times: zero-time edges can make gap 0 when the
        # labels differ, and a repeated hub must never cost a full loop.
        return gap if end >= start else gap + self._loop

    def shortest_time(self, start: int, end: int) -> int:
        """Return the smaller of the two directional times from start to end.

        Return 0 when start equals end. Raise ValueError for a bad label.
        """
        clockwise = self.clockwise_time(start, end)
        return min(clockwise, self._loop - clockwise)


def min_delivery_time(
    transition_times: Sequence[int], requested_hubs: Iterable[int]
) -> int:
    """Return the minimum total time to visit requested_hubs in order from hub 1.

    Each leg may go either way around the ring. An empty route returns 0.
    Raise ValueError for an invalid ring or hub label.
    """
    ring = _Ring(transition_times)
    total, current = 0, 1
    for hub in requested_hubs:
        total += ring.shortest_time(current, hub)
        current = hub
    return total


def clockwise_delivery_time(
    transition_times: Sequence[int], requested_hubs: Iterable[int]
) -> int:
    """Return the total time to visit requested_hubs in order, clockwise only.

    The route starts at hub 1. A repeated hub costs 0 and an empty route
    returns 0. Raise ValueError for an invalid ring or hub label.
    """
    ring = _Ring(transition_times)
    total, current = 0, 1
    for hub in requested_hubs:
        total += ring.clockwise_time(current, hub)
        current = hub
    return total


def total_query_distance(
    transition_times: Sequence[int], queries: Iterable[tuple[int, int]]
) -> int:
    """Return the sum of the shortest times over independent (a, b) pairs.

    queries can be any iterable, including a generator. No pairs return 0.
    Raise ValueError for an invalid ring or stop label.
    """
    ring = _Ring(transition_times)
    return sum(ring.shortest_time(a, b) for a, b in queries)
