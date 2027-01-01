"""h007: Split stay covered by two listings.

Each listing is reduced to two streaks: the free days in a row from the first requested day
(its head) and the free days in a row up to the last requested day (its tail). A first host
and a second host cover the stay when their streaks meet. All functions read each listed day
into a set once, so they stay fast even when the requested range is very long. Only
`split_stay_pairs_bits` limits the range, because it needs one bit for each requested day.
"""
from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict
from itertools import combinations
from collections.abc import Iterable, Mapping

Listings = Mapping[str, Iterable[int]]

MOST_BIT_DAYS = 10_000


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


def _all_streaks(listings: Listings, start: int, end: int) -> dict[str, tuple[int, int]]:
    """Return the (head, tail) streaks of every listing."""
    return {
        listing: _streaks(_requested_days(days, start, end), start, end)
        for listing, days in listings.items()
    }


def _hosting_pairs(streaks: dict[str, tuple[int, int]], length: int) -> list[tuple[str, str]]:
    """Return every (first host, second host) pair in ascending order."""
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


def split_stay_pairs(
    listings: Listings, start: int, end: int, include_full: bool = False
) -> list[tuple[str, str]]:
    """Return every pair that can share the stay, once, with the smaller name first.

    Unless include_full is True, leave out each listing that is free for the whole range.
    """
    length = _range_length(start, end)
    streaks = _all_streaks(listings, start, end)
    if not include_full:
        streaks = {name: streak for name, streak in streaks.items() if streak[0] < length}
    return sorted({(min(pair), max(pair)) for pair in _hosting_pairs(streaks, length)})


def ordered_split_pairs(listings: Listings, start: int, end: int) -> list[tuple[str, str]]:
    """Return every (first host, second host) pair for the inclusive range, in ascending order."""
    length = _range_length(start, end)
    return _hosting_pairs(_all_streaks(listings, start, end), length)


def split_stay_plans(listings: Listings, start: int, end: int) -> list[tuple[str, str, int]]:
    """Return (first host, second host, earliest split day) for each pair of split_stay_pairs."""
    length = _range_length(start, end)
    streaks = _all_streaks(listings, start, end)
    partial = {name: streak for name, streak in streaks.items() if streak[0] < length}
    return [
        (first, second, end - partial[second][1])
        for first, second in _hosting_pairs(partial, length)
    ]


def split_stay_pairs_bits(listings: Listings, start: int, end: int) -> list[tuple[str, str]]:
    """Return the same pairs as split_stay_pairs, with one integer per listing."""
    length = _range_length(start, end)
    if length > MOST_BIT_DAYS:
        raise ValueError(f"the range may hold at most {MOST_BIT_DAYS} days")
    full = (1 << length) - 1
    masks: dict[str, int] = {}
    for listing in sorted(listings):
        masks[listing] = 0
        for day in _requested_days(listings[listing], start, end):
            masks[listing] |= 1 << (day - start)

    head = {name: (mask ^ (mask + 1)).bit_length() - 1 for name, mask in masks.items()}
    tail = {name: length - (full ^ mask).bit_length() for name, mask in masks.items()}
    return [
        (a, b)
        for a, b in combinations(masks, 2)
        if full not in (masks[a], masks[b])
        and masks[a] | masks[b] == full
        and (head[a] + tail[b] >= length or head[b] + tail[a] >= length)
    ]


def count_split_stay_pairs(
    listings: Listings, start: int, end: int, include_full: bool = False
) -> int:
    """Return the number of pairs of split_stay_pairs without building them."""
    length = _range_length(start, end)
    streaks = _all_streaks(listings, start, end)
    if length < 2:
        return 0

    partial = [streak for streak in streaks.values() if streak[0] < length]
    tails = sorted(tail for _, tail in partial)
    # Two listings with a missing day can share the stay in one direction only.
    total = 0
    for head, _ in partial:
        if head > 0:
            total += len(tails) - bisect_left(tails, length - head)
    if include_full:
        full = len(streaks) - len(partial)
        total += full * (full - 1) // 2
        total += full * sum(1 for streak in partial if max(streak) > 0)
    return total


def disjoint_split_pairs(listings: Listings, start: int, end: int) -> list[tuple[str, str]]:
    """Return the pairs of split_stay_pairs in which no requested day is free in both listings."""
    length = _range_length(start, end)
    streaks = _all_streaks(listings, start, end)

    seconds_by_tail: dict[int, list[str]] = defaultdict(list)
    for listing, (_, tail) in streaks.items():
        if 1 <= tail < length:
            seconds_by_tail[tail].append(listing)

    # The streaks must meet exactly: a longer sum would mean that the listings overlap.
    pairs: list[tuple[str, str]] = []
    for first, (head, _) in streaks.items():
        if 1 <= head < length:
            for second in seconds_by_tail.get(length - head, []):
                pairs.append((min(first, second), max(first, second)))
    return sorted(pairs)


def handover_days(
    listings: Listings, first: str, second: str, start: int, end: int
) -> list[int]:
    """Return each day that can be the last one hosted by `first`, in ascending order."""
    length = _range_length(start, end)
    if first == second:
        raise ValueError("the two listings must be different")
    for listing in (first, second):
        if listing not in listings:
            raise ValueError(f"unknown listing: {listing!r}")

    head, _ = _streaks(_requested_days(listings[first], start, end), start, end)
    _, tail = _streaks(_requested_days(listings[second], start, end), start, end)
    earliest = max(start, end - tail)
    latest = min(start + head - 1, end - 1)
    return list(range(earliest, latest + 1))


def split_stay_triples(listings: Listings, start: int, end: int) -> list[tuple[str, str, str]]:
    """Return every set of three listings that can host one block each, with sorted names."""
    _range_length(start, end)
    free = {listing: _requested_days(days, start, end) for listing, days in listings.items()}
    streaks = {listing: _streaks(days, start, end) for listing, days in free.items()}
    by_head = sorted(streaks, key=lambda listing: streaks[listing][0], reverse=True)
    by_tail = sorted(streaks, key=lambda listing: streaks[listing][1], reverse=True)

    triples: set[tuple[str, ...]] = set()
    for middle, days in free.items():
        for opening in (day for day in days if day - 1 not in days):
            closing = opening
            while closing + 1 in days:
                closing += 1
            # The first host keeps `before` days and the third one keeps `after` days.
            before = max(1, opening - start)
            after = max(1, end - closing)
            if start + before > end - after or streaks[by_tail[0]][1] < after:
                continue  # The middle host would get no day, or nobody can host the end.
            for first in by_head:
                if streaks[first][0] < before:
                    break
                for third in by_tail:
                    if streaks[third][1] < after:
                        break
                    if len({first, middle, third}) == 3:
                        triples.add(tuple(sorted((first, middle, third))))
    return sorted(triples)


def most_distinct_listings(listings: Listings, start: int, end: int) -> int | None:
    """Return the largest number of different listings that can host the range together.

    Each listing tries to get a day of its own. A listing that holds a wanted day may
    move to another one, so the search follows chains of moves.
    """
    length = _range_length(start, end)
    free = {listing: _requested_days(days, start, end) for listing, days in listings.items()}
    if len(set().union(*free.values())) < length:
        return None

    holder: dict[int, str] = {}
    for listing in sorted(free, key=lambda name: len(free[name])):
        asked_by = {day: listing for day in free[listing]}
        own: dict[str, int] = {}  # the day that each listing on a chain gives up
        queue = list(asked_by)
        for day in queue:
            if day not in holder:
                while True:  # Walk back along the chain and move everybody by one day.
                    taker = asked_by[day]
                    holder[day] = taker
                    if taker == listing:
                        break
                    day = own[taker]
                break
            blocker = holder[day]
            own[blocker] = day
            for other in free[blocker]:
                if other not in asked_by:
                    asked_by[other] = blocker
                    queue.append(other)
    return len(holder)


def fewest_stays(listings: Listings, start: int, end: int) -> int | None:
    """Return the smallest number of consecutive stays that fills the range, or None.

    From the current day, the greedy choice is the listing whose free run lasts longest.
    """
    _range_length(start, end)
    # reach[day] is the last day that a single listing can host when its stay begins on `day`.
    reach: dict[int, int] = {}
    for listed in listings.values():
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
