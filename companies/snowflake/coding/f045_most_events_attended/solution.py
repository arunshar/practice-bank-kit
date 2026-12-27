"""f045: Maximum number of events that can be attended.

An event [startDay, endDay] runs on every day from startDay to endDay, with
both ends included.
"""

from __future__ import annotations

import heapq
from collections.abc import Iterable, Sequence


def _checked_events(events: Iterable[Sequence[int]]) -> list[tuple[int, int]]:
    """Return the events as tuples in input order, or raise ValueError."""
    checked: list[tuple[int, int]] = []
    for entry in events:
        try:
            start, end = entry
        except (TypeError, ValueError):
            raise ValueError(f"each event must be a pair: {entry!r}") from None
        if type(start) is not int or type(end) is not int:
            raise ValueError(f"days must be integers: {entry!r}")
        if start > end:
            raise ValueError(f"an event cannot end before it starts: {entry!r}")
        checked.append((start, end))
    return checked


def _choose_days(events: list[tuple[int, int]], per_day: int) -> list[int | None]:
    """Return the day for each event, or None for a missed one. per_day >= 1."""
    days: list[int | None] = [None] * len(events)
    by_start = sorted(range(len(events)), key=lambda i: events[i][0])
    started: list[tuple[int, int]] = []  # heap of (end day, event index)
    upcoming = 0  # position in by_start of the next event to start
    day = 0
    while upcoming < len(by_start) or started:
        if not started:
            # Skip the idle days. Every event that starts before `day` has left
            # the heap already, so this never moves back to a used day.
            day = events[by_start[upcoming]][0]
        while upcoming < len(by_start) and events[by_start[upcoming]][0] <= day:
            index = by_start[upcoming]
            heapq.heappush(started, (events[index][1], index))
            upcoming += 1
        while started and started[0][0] < day:
            heapq.heappop(started)  # this event is over
        for _ in range(min(per_day, len(started))):
            _, index = heapq.heappop(started)  # the event that ends first
            days[index] = day
        day += 1
    return days


def max_events(events: Iterable[Sequence[int]]) -> int:
    """Return the largest number of events that one person can attend.

    Each event is [startDay, endDay]. Showing up on any one day from startDay
    to endDay attends it, and one day serves only one event. Return 0 if there
    are no events. Raise ValueError unless every event is a pair of integers
    with startDay <= endDay.
    """
    return max_events_with_daily_limit(events, 1)


def plan_days(events: Iterable[Sequence[int]]) -> list[int | None]:
    """Return the day on which to attend each event, in input order.

    The plan attends as many events as possible under the rules of max_events.
    The entry for a missed event is None. Any best plan is a right answer.
    Raise ValueError for the events that max_events rejects.
    """
    return _choose_days(_checked_events(events), 1)


def max_events_with_daily_limit(
    events: Iterable[Sequence[int]], per_day: int
) -> int:
    """Return the largest number of events when one day serves up to per_day.

    Showing up on any one day of an event attends it, and each event counts
    once. Return 0 if per_day is 0. Raise ValueError if per_day is not an
    integer of at least 0, and for the events that max_events rejects.
    """
    if type(per_day) is not int or per_day < 0:
        raise ValueError(f"per_day must be an integer >= 0: {per_day!r}")
    checked = _checked_events(events)
    if per_day == 0:
        return 0
    return sum(day is not None for day in _choose_days(checked, per_day))


def max_whole_events(events: Iterable[Sequence[int]]) -> int:
    """Return the largest number of events that can be attended in full.

    A chosen event uses every day from startDay to endDay, and one day serves
    only one event. Two events that share a boundary day therefore conflict.
    Raise ValueError for the events that max_events rejects.
    """
    count = 0
    last_end: int | None = None  # last day used by the chosen events
    for start, end in sorted(_checked_events(events), key=lambda event: event[1]):
        if last_end is None or start > last_end:
            count += 1
            last_end = end
    return count
