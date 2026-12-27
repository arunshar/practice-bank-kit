"""Find conflicting events per user (a098)."""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from typing import Iterable, Sequence

Event = tuple[str, str, int]  # (user, region, timestamp)


def _is_int(value: object) -> bool:
    """bool is a subclass of int, so it needs its own check."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_threshold(threshold: int) -> None:
    if not _is_int(threshold) or threshold < 0:
        raise ValueError("threshold must be an integer of at least 0")


def _check_fields(user: str, region: str, timestamp: int) -> None:
    for name in (user, region):
        if not isinstance(name, str) or not name:
            raise ValueError("user and region must be non-empty strings")
    if not _is_int(timestamp):
        raise ValueError("timestamp must be an integer")


def _timelines(
    events: Iterable[Event], threshold: int
) -> dict[str, list[tuple[int, str, int]]]:
    """Validate the input and map each user to (timestamp, region, index), by time."""
    _check_threshold(threshold)
    by_user: dict[str, list[tuple[int, str, int]]] = defaultdict(list)
    for index, event in enumerate(events):
        if not isinstance(event, (tuple, list)) or len(event) != 3:
            raise ValueError("each event must be (user, region, timestamp)")
        user, region, timestamp = event
        _check_fields(user, region, timestamp)
        by_user[user].append((timestamp, region, index))
    for timeline in by_user.values():
        timeline.sort()
    return by_user


def find_conflicts(events: Sequence[Event], threshold: int) -> list[tuple[int, int]]:
    """Return every conflicting pair of positions, once each, as (i, j) with i < j.

    Two events conflict when they have the same user, different regions, and
    timestamps that differ by strictly less than threshold. The pairs may come
    in any order. Bad input raises ValueError.
    """
    pairs: list[tuple[int, int]] = []
    for timeline in _timelines(events, threshold).values():
        # live[region] holds the indices of window events in that region, oldest
        # first. A region is deleted as soon as it is empty, so every key other
        # than the current region contributes at least one pair.
        live: dict[str, deque[int]] = {}
        left = 0
        for timestamp, region, index in timeline:
            # Drop events that are too old. An empty window ends the loop, which
            # matters for threshold 0, where even the current event is "too old".
            while live and timestamp - timeline[left][0] >= threshold:
                old_region = timeline[left][1]
                live[old_region].popleft()
                if not live[old_region]:
                    del live[old_region]
                left += 1
            for other_region, indices in live.items():
                if other_region != region:
                    for other in indices:
                        pairs.append((min(other, index), max(other, index)))
            live.setdefault(region, deque()).append(index)
    return pairs


def count_conflicts(events: Sequence[Event], threshold: int) -> int:
    """Return the number of conflicting pairs, without listing them.

    The conflict rule and the errors are the same as in find_conflicts.
    """
    total = 0
    for timeline in _timelines(events, threshold).values():
        in_region: Counter[str] = Counter()
        left = 0
        for right, (timestamp, region, _) in enumerate(timeline):
            while left < right and timestamp - timeline[left][0] >= threshold:
                in_region[timeline[left][1]] -= 1
                left += 1
            # Everyone in the window conflicts except those in the same region.
            total += (right - left) - in_region[region]
            in_region[region] += 1
    return total


def users_with_conflicts(events: Sequence[Event], threshold: int) -> set[str]:
    """Return the set of users who have at least one conflicting pair.

    The conflict rule and the errors are the same as in find_conflicts.
    """
    flagged: set[str] = set()
    for user, timeline in _timelines(events, threshold).items():
        # For a yes/no answer, neighbors in time are enough (see solution.md).
        for (t1, region1, _), (t2, region2, _) in zip(timeline, timeline[1:]):
            if region1 != region2 and t2 - t1 < threshold:
                flagged.add(user)
                break
    return flagged


def events_in_conflict(events: Sequence[Event], threshold: int) -> set[int]:
    """Return the set of positions of events that are in at least one conflicting pair.

    The conflict rule and the errors are the same as in find_conflicts.
    """
    flagged: set[int] = set()
    for timeline in _timelines(events, threshold).values():
        # Walk forward and then backward. Each walk compares an event with the
        # closest event behind it that has a different region.
        for walk in (timeline, timeline[::-1]):
            closest_other: int | None = None  # its timestamp
            previous: tuple[int, str] | None = None
            for timestamp, region, index in walk:
                if previous is not None and previous[1] != region:
                    closest_other = previous[0]
                # If the region did not change, closest_other is still right.
                if (
                    closest_other is not None
                    and abs(timestamp - closest_other) < threshold
                ):
                    flagged.add(index)
                previous = (timestamp, region)
    return flagged


def has_conflict(events: Sequence[Event], threshold: int) -> bool:
    """Return True if any two events conflict, and False otherwise.

    The conflict rule and the errors are the same as in find_conflicts.
    """
    return bool(users_with_conflicts(events, threshold))


class ConflictMonitor:
    """Report conflicts while events arrive one at a time.

    Arrival numbers start at 0 and count accepted events only. The conflict rule
    is the same as in find_conflicts. A bad threshold raises ValueError.
    """

    def __init__(self, threshold: int) -> None:
        _check_threshold(threshold)
        self._threshold = threshold
        self._next_number = 0
        self._latest: int | None = None
        # Every event that can still conflict, oldest first, for all users.
        self._recent: deque[tuple[int, str, str]] = deque()
        # user -> region -> arrival numbers of recent events, oldest first.
        self._live: dict[str, dict[str, deque[int]]] = {}

    def add(self, user: str, region: str, timestamp: int) -> list[int]:
        """Accept one event and return the arrival numbers that conflict with it.

        Only earlier arrivals are returned, in any order. A bad field, or a
        timestamp below the latest accepted one, raises ValueError and leaves
        the monitor unchanged.
        """
        _check_fields(user, region, timestamp)
        if self._latest is not None and timestamp < self._latest:
            raise ValueError("timestamps must not go down")
        self._latest = timestamp
        self._drop_expired(timestamp)
        regions = self._live.setdefault(user, {})
        conflicts = [
            number
            for other_region, numbers in regions.items()
            if other_region != region
            for number in numbers
        ]
        regions.setdefault(region, deque()).append(self._next_number)
        self._recent.append((timestamp, user, region))
        self._next_number += 1
        return conflicts

    def _drop_expired(self, now: int) -> None:
        while self._recent and now - self._recent[0][0] >= self._threshold:
            _, user, region = self._recent.popleft()
            regions = self._live[user]
            regions[region].popleft()
            if not regions[region]:
                del regions[region]
            if not regions:
                del self._live[user]
