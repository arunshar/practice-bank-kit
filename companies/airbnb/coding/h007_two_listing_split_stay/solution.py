"""h007: Split stay covered by two listings."""
from __future__ import annotations

from bisect import bisect_left
from collections.abc import Iterable, Mapping

Availability = Mapping[str, Iterable[int]]

# The pair functions use two numbers for each listing:
#   head = how many requested days in a row it can host, counted from the first day
#   tail = how many requested days in a row it can host, counted back from the last day
# A first host and a second host can meet when both numbers are at least 1 and
# head(first) + tail(second) reaches the length of the range.


def _is_day(value: object) -> bool:
    """A day is an integer of at least 1. bool is a subclass of int, so it is refused by name."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _range_length(start: int, end: int) -> int:
    """Validate the inclusive range and return its number of days."""
    if not _is_day(start) or not _is_day(end):
        raise ValueError("start and end must be integers of at least 1")
    if start > end:
        raise ValueError("start must not be after end")
    return end - start + 1


def _free_sets(availability: Availability, start: int, end: int) -> dict[str, set[int]]:
    """Validate every day and keep only the requested ones, without duplicates."""
    free: dict[str, set[int]] = {}
    for listing, days in availability.items():
        kept: set[int] = set()
        for day in days:
            if not _is_day(day):
                raise ValueError(f"listing {listing!r} has an invalid day: {day!r}")
            if start <= day <= end:
                kept.add(day)
        free[listing] = kept
    return free


def _head(days: set[int], start: int) -> int:
    """Length of the free run that begins on the first requested day. The set holds no later day."""
    day = start
    while day in days:
        day += 1
    return day - start


def _tail(days: set[int], end: int) -> int:
    """Length of the free run that finishes on the last requested day."""
    day = end
    while day in days:
        day -= 1
    return end - day


def split_stay_pairs(availability: Availability, start: int, end: int) -> list[tuple[str, str]]:
    """Return every (first host, second host) pair for the inclusive range, in ascending order."""
    length = _range_length(start, end)
    free = _free_sets(availability, start, end)
    if length < 2:
        return []  # Each host needs at least one day.

    # Listings that can finish the stay, longest tail first.
    finishers = [(_tail(days, end), listing) for listing, days in free.items()]
    finishers.sort(key=lambda item: item[0], reverse=True)

    pairs: list[tuple[str, str]] = []
    for first in sorted(free):
        head = _head(free[first], start)
        if head == 0:
            continue
        # The second host always takes at least the last day, even when head == length.
        needed = max(1, length - head)
        partners: list[str] = []
        for tail, second in finishers:
            if tail < needed:
                break  # Every later finisher has a tail that is no longer.
            if second != first:
                partners.append(second)
        partners.sort()
        pairs.extend((first, second) for second in partners)
    return pairs


def count_split_stay_pairs(availability: Availability, start: int, end: int) -> int:
    """Variant 1: Return how many pairs split_stay_pairs would list."""
    length = _range_length(start, end)
    free = _free_sets(availability, start, end)
    if length < 2:
        return 0
    tail_of = {listing: _tail(days, end) for listing, days in free.items()}
    tails = sorted(tail_of.values())
    total = 0
    for listing, days in free.items():
        head = _head(days, start)
        if head == 0:
            continue
        needed = max(1, length - head)
        total += len(tails) - bisect_left(tails, needed)
        if tail_of[listing] >= needed:
            total -= 1  # The listing counted itself as its own partner.
    return total


def disjoint_split_pairs(availability: Availability, start: int, end: int) -> list[tuple[str, str]]:
    """Variant 2: Return the pairs in which no requested day is free in both listings."""
    length = _range_length(start, end)
    free = _free_sets(availability, start, end)
    # A listing qualifies only when its free requested days form exactly one end block.
    seconds_by_size: dict[int, list[str]] = {}
    for listing in sorted(free):
        size = len(free[listing])
        if 1 <= size < length and _tail(free[listing], end) == size:
            seconds_by_size.setdefault(size, []).append(listing)
    pairs: list[tuple[str, str]] = []
    for first in sorted(free):
        size = len(free[first])
        if 1 <= size < length and _head(free[first], start) == size:
            # No listing can pair with itself: a proper start block misses the last day.
            pairs.extend((first, second) for second in seconds_by_size.get(length - size, []))
    return pairs


def handover_days(
    availability: Availability, first: str, second: str, start: int, end: int
) -> list[int]:
    """Variant 3: Return every day that can be the last one hosted by the first listing, ascending."""
    length = _range_length(start, end)
    if first == second:
        raise ValueError("the two listings must be different")
    for listing in (first, second):
        if listing not in availability:
            raise ValueError(f"unknown listing: {listing!r}")
    free = _free_sets({first: availability[first], second: availability[second]}, start, end)
    # The first host keeps between `least` and `most` days.
    most = min(_head(free[first], start), length - 1)
    least = max(1, length - _tail(free[second], end))
    return [start + kept - 1 for kept in range(least, most + 1)]


def fewest_stays(availability: Availability, start: int, end: int) -> int | None:
    """Follow-up 1: Return the smallest number of consecutive stays that fills the range, or None."""
    _range_length(start, end)
    free = _free_sets(availability, start, end)
    # reach[day] = the last day that one listing can host without a break when it starts on `day`.
    reach: dict[int, int] = {}
    for days in free.values():
        for day in days:
            if day - 1 in days:
                continue  # Only the first day of a run starts the inner loop.
            last = day
            while last + 1 in days:
                last += 1
            for covered in range(day, last + 1):
                reach[covered] = max(reach.get(covered, covered), last)
    stays = 0
    day = start
    while day <= end:
        if day not in reach:
            return None
        day = reach[day] + 1
        stays += 1
    return stays
