"""h007: Split stay covered by two listings."""
from __future__ import annotations

from bisect import bisect_left
from collections.abc import Iterable, Iterator, Mapping

Listings = Mapping[str, Iterable[int]]

# split_stay_pairs_bits builds one integer with a bit for each requested day.
MOST_BIT_DAYS = 10_000

# The pair functions use two numbers for each listing:
#   head = how many requested days in a row it can host, counted from the first day
#   tail = how many requested days in a row it can host, counted back from the last day
# A first host and a second host can meet when both numbers are at least 1 and
# head(first) + tail(second) reaches the length of the range.
_Streaks = dict[str, tuple[int, int]]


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


def _free_sets(listings: Listings, start: int, end: int) -> dict[str, set[int]]:
    """Validate every day and keep only the requested ones, without duplicates."""
    free: dict[str, set[int]] = {}
    for name, days in listings.items():
        kept: set[int] = set()
        for day in days:
            if not _is_day(day):
                raise ValueError(f"listing {name!r} has an invalid day: {day!r}")
            if start <= day <= end:
                kept.add(day)
        free[name] = kept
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


def _streaks(listings: Listings, start: int, end: int) -> _Streaks:
    free = _free_sets(listings, start, end)
    return {name: (_head(days, start), _tail(days, end)) for name, days in free.items()}


def _without_full(streaks: _Streaks, length: int) -> _Streaks:
    """Leave out the listings that can host the whole range alone."""
    return {name: pair for name, pair in streaks.items() if pair[0] < length}


def _directed_pairs(streaks: _Streaks, length: int) -> Iterator[tuple[str, str]]:
    """Yield every (first host, second host) for a range of `length` days."""
    if length < 2:
        return  # Each host needs at least one day.
    # Listings that can finish the stay, longest tail first.
    finishers = sorted(streaks, key=lambda name: streaks[name][1], reverse=True)
    for first, (head, _) in streaks.items():
        if head == 0:
            continue
        # The second host always takes at least the last day, even when head == length.
        needed = max(1, length - head)
        for second in finishers:
            if streaks[second][1] < needed:
                break  # Every later finisher has a tail that is no longer.
            if second != first:
                yield first, second


def split_stay_pairs(
    listings: Listings, start: int, end: int, include_full: bool = False
) -> list[tuple[str, str]]:
    """Return every pair of different listings that can share the stay, each pair once.

    The smaller name comes first in a pair, and the pairs are in ascending order. A
    pair is left out when one of its listings is free for the whole range, unless
    include_full is True. Raise ValueError for an invalid day or range.
    """
    length = _range_length(start, end)
    streaks = _streaks(listings, start, end)
    if not include_full:
        # A pair now works in one direction at most, so the set below drops nothing.
        streaks = _without_full(streaks, length)
    return sorted({(min(a, b), max(a, b)) for a, b in _directed_pairs(streaks, length)})


def split_stay_pairs_bits(listings: Listings, start: int, end: int) -> list[tuple[str, str]]:
    """Follow-up 1: Return the same pairs as split_stay_pairs(listings, start, end).

    Raise ValueError for an invalid day, an invalid range or more than MOST_BIT_DAYS
    requested days.
    """
    length = _range_length(start, end)
    if length > MOST_BIT_DAYS:
        raise ValueError(f"at most {MOST_BIT_DAYS} requested days, got {length}")
    full = (1 << length) - 1
    rows: list[tuple[str, int, int, int]] = []  # (name, mask, head, tail)
    for name, days in sorted(_free_sets(listings, start, end).items()):
        digits = bytearray(b"0" * length)
        for day in days:
            digits[end - day] = ord("1")  # the first day becomes the lowest bit
        mask = int(digits.decode(), 2)
        if mask == full:
            continue  # this listing needs no partner
        head = (mask ^ (mask + 1)).bit_length() - 1
        tail = length - (full ^ mask).bit_length()
        rows.append((name, mask, head, tail))

    pairs: list[tuple[str, str]] = []
    for i, (a, mask_a, head_a, tail_a) in enumerate(rows):
        for b, mask_b, head_b, tail_b in rows[i + 1:]:
            if mask_a | mask_b != full:
                continue  # some day is free in neither listing
            if head_a + tail_b >= length or head_b + tail_a >= length:
                pairs.append((a, b))
    return pairs


def ordered_split_pairs(listings: Listings, start: int, end: int) -> list[tuple[str, str]]:
    """Return every (first host, second host) pair for the inclusive range, in ascending order.

    (A, B) and (B, A) are different answers, and a listing that is free for the whole
    range may take part.
    """
    length = _range_length(start, end)
    return sorted(_directed_pairs(_streaks(listings, start, end), length))


def split_stay_plans(listings: Listings, start: int, end: int) -> list[tuple[str, str, int]]:
    """Return one (first host, second host, split day) for each pair of split_stay_pairs.

    The split day is the earliest day that can be the last one of the first host. The
    plans are in ascending order.
    """
    length = _range_length(start, end)
    streaks = _without_full(_streaks(listings, start, end), length)
    return sorted(
        (first, second, end - min(streaks[second][1], length - 1))
        for first, second in _directed_pairs(streaks, length)
    )


def count_split_stay_pairs(
    listings: Listings, start: int, end: int, include_full: bool = False
) -> int:
    """Return how many pairs split_stay_pairs would list."""
    length = _range_length(start, end)
    streaks = _streaks(listings, start, end)
    if length < 2:
        return 0
    partial = list(_without_full(streaks, length).values())
    tails = sorted(tail for _, tail in partial)
    # A listing with a missing day has head + tail < length, so it never counts itself,
    # and no pair of such listings works in both directions.
    total = sum(len(tails) - bisect_left(tails, length - head) for head, _ in partial if head > 0)
    if include_full:
        full = len(streaks) - len(partial)
        with_an_end_day = sum(1 for head, tail in partial if head > 0 or tail > 0)
        total += full * (full - 1) // 2 + full * with_an_end_day
    return total


def disjoint_split_pairs(listings: Listings, start: int, end: int) -> list[tuple[str, str]]:
    """Return the pairs of split_stay_pairs in which no requested day is free in both listings."""
    length = _range_length(start, end)
    free = _free_sets(listings, start, end)
    # A listing qualifies only when its free requested days form exactly one end block.
    seconds_by_size: dict[int, list[str]] = {}
    for name, days in free.items():
        size = len(days)
        if 1 <= size < length and _tail(days, end) == size:
            seconds_by_size.setdefault(size, []).append(name)
    pairs: list[tuple[str, str]] = []
    for first, days in free.items():
        size = len(days)
        if 1 <= size < length and _head(days, start) == size:
            # No listing can pair with itself: a proper start block misses the last day.
            for second in seconds_by_size.get(length - size, []):
                pairs.append((min(first, second), max(first, second)))
    return sorted(pairs)


def handover_days(listings: Listings, first: str, second: str, start: int, end: int) -> list[int]:
    """Return every day that can be the last one hosted by the first listing, ascending."""
    length = _range_length(start, end)
    if first == second:
        raise ValueError("the two listings must be different")
    for name in (first, second):
        if name not in listings:
            raise ValueError(f"unknown listing: {name!r}")
    streaks = _streaks({first: listings[first], second: listings[second]}, start, end)
    # The first host keeps between `least` and `most` days.
    most = min(streaks[first][0], length - 1)
    least = max(1, length - streaks[second][1])
    return [start + kept - 1 for kept in range(least, most + 1)]


def split_stay_triples(listings: Listings, start: int, end: int) -> list[tuple[str, str, str]]:
    """Follow-up 2: Return every set of three listings that can share the stay, each set once.

    Each of the three hosts one unbroken block of at least one day. The names in a
    triple are in ascending order, and so are the triples.
    """
    _range_length(start, end)
    free = _free_sets(listings, start, end)
    heads = sorted(((_head(days, start), name) for name, days in free.items()), reverse=True)
    tails = sorted(((_tail(days, end), name) for name, days in free.items()), reverse=True)
    found: set[tuple[str, ...]] = set()
    for middle, days in free.items():
        for run_start in days:
            if run_start - 1 in days:
                continue  # Only the first day of a run starts the loop.
            run_end = run_start
            while run_end + 1 in days:
                run_end += 1
            # Inside this run the middle host takes as many days as it can.
            first_last = max(start, run_start - 1)
            middle_last = min(run_end, end - 1)
            if middle_last <= first_last:
                continue
            if tails[0][0] < end - middle_last:
                continue  # No third host is long enough, so reading the first hosts is useless.
            for head, first in heads:
                if head < first_last - start + 1:
                    break
                for tail, third in tails:
                    if tail < end - middle_last:
                        break
                    if first != middle and third != middle and first != third:
                        found.add(tuple(sorted((first, middle, third))))
    return sorted(found)


def most_distinct_listings(listings: Listings, start: int, end: int) -> int | None:
    """Follow-up 2: Return the largest number of different listings that can host the range.

    Each requested day is hosted by one listing, and a listing may host days that are
    not next to each other. Return None when some day is free in no listing.
    """
    length = _range_length(start, end)
    free = _free_sets(listings, start, end)
    if len(set().union(*free.values())) < length:
        return None

    # Give as many listings as possible a day of their own (Hopcroft-Karp).
    choices = [list(days) for days in free.values() if days]
    own_day: list[int | None] = [None] * len(choices)
    owner: dict[int, int] = {}  # day -> listing that has it as its own
    while True:
        # Breadth-first search for the shortest chains from a listing without a day.
        depth = [0 if day is None else -1 for day in own_day]
        queue = [i for i, d in enumerate(depth) if d == 0]
        last_depth = -1
        for i in queue:
            if last_depth >= 0 and depth[i] > last_depth:
                break
            for day in choices[i]:
                holder = owner.get(day)
                if holder is None:
                    last_depth = depth[i]
                elif depth[holder] < 0:
                    depth[holder] = depth[i] + 1
                    queue.append(holder)
        if last_depth < 0:
            return len(owner)
        # Depth-first search along those chains, without recursion.
        pointer = [0] * len(choices)
        for root in [i for i, day in enumerate(own_day) if day is None]:
            chain = [root]
            while chain:
                i = chain[-1]
                if pointer[i] == len(choices[i]):
                    chain.pop()
                    continue
                day = choices[i][pointer[i]]
                pointer[i] += 1
                holder = owner.get(day)
                if holder is None:
                    if depth[i] == last_depth:
                        for member in chain:  # each member moves to the day it looked at last
                            own_day[member] = choices[member][pointer[member] - 1]
                            owner[own_day[member]] = member
                        break
                elif depth[holder] == depth[i] + 1:
                    chain.append(holder)


def fewest_stays(listings: Listings, start: int, end: int) -> int | None:
    """Follow-up 5: Return the smallest number of consecutive stays that fills the range, or None."""
    _range_length(start, end)
    free = _free_sets(listings, start, end)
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
