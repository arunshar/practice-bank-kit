"""h007: Split stay covered by two listings.

Each listing is reduced to two streaks: the free days in a row from the first requested day
(its head) and the free days in a row up to the last requested day (its tail). A first host
and a second host cover the stay when their streaks meet. All functions read each listed day
into a set once, so they stay fast even when the requested range is very long.
"""
from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict
from collections.abc import Iterable, Mapping

Availability = Mapping[str, Iterable[int]]


def _is_day(value: object) -> bool:
    """Return True for an integer of at least 1. Booleans are not days."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _range_length(start: int, end: int) -> int:
    """Validate the inclusive range and return its number of days."""
    if not _is_day(start) or not _is_day(end):
        raise ValueError("start and end must be integers of at least 1")
    if start > end:
        raise ValueError("start must not be after end")
    return end - start + 1


def _requested_days(days: Iterable[int], start: int, end: int) -> set[int]:
    """Validate the days of one listing and keep those inside the range."""
    kept: set[int] = set()
    for day in days:
        if not _is_day(day):
            raise ValueError(f"invalid day: {day!r}")
        if start <= day <= end:
            kept.add(day)
    return kept


def _streaks(days: set[int], start: int, end: int) -> tuple[int, int]:
    """Return (head, tail) for the requested days of one listing."""
    head = 0
    while start + head in days:
        head += 1
    tail = 0
    while end - tail in days:
        tail += 1
    return head, tail


def _all_streaks(availability: Availability, start: int, end: int) -> dict[str, tuple[int, int]]:
    """Return the (head, tail) streaks of every listing."""
    return {
        listing: _streaks(_requested_days(days, start, end), start, end)
        for listing, days in availability.items()
    }


def split_stay_pairs(availability: Availability, start: int, end: int) -> list[tuple[str, str]]:
    """Return every (first host, second host) pair for the inclusive range, in ascending order."""
    length = _range_length(start, end)
    streaks = _all_streaks(availability, start, end)
    if length < 2:
        return []

    by_tail = sorted(streaks, key=lambda listing: streaks[listing][1], reverse=True)
    pairs: list[tuple[str, str]] = []
    for first, (head, _) in streaks.items():
        if head == 0:
            continue
        needed = length - head
        for second in by_tail:
            if streaks[second][1] < needed:
                break
            if second != first:
                pairs.append((first, second))
    return sorted(pairs)


def count_split_stay_pairs(availability: Availability, start: int, end: int) -> int:
    """Return the number of valid pairs without building them."""
    length = _range_length(start, end)
    streaks = _all_streaks(availability, start, end)
    if length < 2:
        return 0

    tails = sorted(tail for _, tail in streaks.values() if tail > 0)
    total = 0
    for head, tail in streaks.values():
        if head == 0:
            continue
        total += len(tails) - bisect_left(tails, length - head)
        if head == length:
            total -= 1  # A listing cannot be its own partner.
    return total


def disjoint_split_pairs(availability: Availability, start: int, end: int) -> list[tuple[str, str]]:
    """Return the pairs in which no requested day is free in both listings."""
    length = _range_length(start, end)
    streaks = _all_streaks(availability, start, end)

    seconds_by_tail: dict[int, list[str]] = defaultdict(list)
    for listing, (_, tail) in streaks.items():
        if 1 <= tail < length:
            seconds_by_tail[tail].append(listing)

    # The streaks must meet exactly: a longer sum would mean that the listings overlap.
    pairs: list[tuple[str, str]] = []
    for first, (head, _) in streaks.items():
        if 1 <= head < length:
            pairs.extend((first, second) for second in seconds_by_tail.get(length - head, []))
    return sorted(pairs)


def handover_days(
    availability: Availability, first: str, second: str, start: int, end: int
) -> list[int]:
    """Return each day that can be the last one hosted by `first`, in ascending order."""
    length = _range_length(start, end)
    if first == second:
        raise ValueError("the two listings must be different")
    for listing in (first, second):
        if listing not in availability:
            raise ValueError(f"unknown listing: {listing!r}")

    head, _ = _streaks(_requested_days(availability[first], start, end), start, end)
    _, tail = _streaks(_requested_days(availability[second], start, end), start, end)
    earliest = max(start, end - tail)
    latest = min(start + head - 1, end - 1)
    return list(range(earliest, latest + 1))


def fewest_stays(availability: Availability, start: int, end: int) -> int | None:
    """Return the smallest number of consecutive stays that fills the range, or None.

    From the current day, the greedy choice is the listing whose free run lasts longest.
    """
    _range_length(start, end)
    # reach[day] is the last day that a single listing can host when its stay begins on `day`.
    reach: dict[int, int] = {}
    for listed in availability.values():
        days = _requested_days(listed, start, end)
        for day in days:
            last = day
            while last + 1 in days:
                last += 1
            reach[day] = max(reach.get(day, day), last)

    stays = 0
    day = start
    while day <= end:
        if day not in reach:
            return None
        day = reach[day] + 1
        stays += 1
    return stays
