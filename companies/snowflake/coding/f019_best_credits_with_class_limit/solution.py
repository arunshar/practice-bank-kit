"""f019: most credit from at most K non-overlapping classes, with its variants."""

from __future__ import annotations

import heapq
from bisect import bisect_left, bisect_right
from typing import Sequence


def _check_limit(k: int) -> None:
    if k < 0:
        raise ValueError("the limit must be zero or more")


def _sorted_classes(classes: Sequence[Sequence[int]]) -> list[tuple[int, int, int, int]]:
    """Validate the classes and return (end, start, credit, input position), sorted."""
    rows = []
    for position, (start, end, credit) in enumerate(classes):
        if start >= end:
            raise ValueError("a class must start before it ends")
        if credit < 0:
            raise ValueError("a credit must be zero or more")
        rows.append((end, start, credit, position))
    rows.sort()
    return rows


def _best_total(credits: list[int], before: list[int], k: int) -> int:
    """Run the row-by-row recurrence and return the best total for at most k items.

    Items are sorted by end. before[i] is the number of leading items that finish
    early enough to be combined with item i, so before[i] <= i.
    """
    n = len(credits)
    previous = [0] * (n + 1)  # previous[m]: best total from the first m items, 0 picks
    for _ in range(min(k, n)):
        current = [0] * (n + 1)
        for i in range(n):
            skip = current[i]
            take = credits[i] + previous[before[i]]
            current[i + 1] = take if take > skip else skip
        if current == previous:  # one more pick helped nowhere, so no later row changes
            break
        previous = current
    return previous[n]


def max_credits(classes: Sequence[Sequence[int]], k: int) -> int:
    """Return the largest total credit from at most k classes that do not overlap.

    Each class is (start_time, end_time, credit) with start_time < end_time. A class
    may start at the moment when another one ends. Raise ValueError for a negative
    k, a negative credit, or a class that does not start before it ends.
    """
    _check_limit(k)
    rows = _sorted_classes(classes)
    ends = [row[0] for row in rows]
    before = [bisect_right(ends, start) for _, start, _, _ in rows]  # end <= start
    return _best_total([row[2] for row in rows], before, k)


def max_credits_unlimited(classes: Sequence[Sequence[int]]) -> int:
    """Return the largest total credit when any number of classes may be taken.

    The classes and the errors follow the same rules as in max_credits.
    """
    rows = _sorted_classes(classes)
    ends = [row[0] for row in rows]
    best = [0]  # best[m]: best total from the first m classes
    for _, start, credit, _ in rows:
        best.append(max(best[-1], credit + best[bisect_right(ends, start)]))
    return best[-1]


def pick_classes(classes: Sequence[Sequence[int]], k: int) -> list[int]:
    """Return the input positions of one best choice, in order of start time.

    The choice has at most k classes, no two of them overlap, and its total credit
    equals max_credits(classes, k). Any best choice is accepted. The errors are the
    same as in max_credits.
    """
    _check_limit(k)
    rows = _sorted_classes(classes)
    n = len(rows)
    ends = [row[0] for row in rows]
    before = [bisect_right(ends, start) for _, start, _, _ in rows]
    table = [[0] * (n + 1)]  # table[j][m]: first m classes, at most j picks
    for _ in range(min(k, n)):
        previous, current = table[-1], [0] * (n + 1)
        for i in range(n):
            current[i + 1] = max(current[i], rows[i][2] + previous[before[i]])
        table.append(current)

    chosen: list[int] = []
    m, j = n, len(table) - 1
    while m > 0 and j > 0:
        if table[j][m] == table[j][m - 1]:  # class m - 1 is not needed
            m -= 1
        else:
            chosen.append(rows[m - 1][3])
            m = before[m - 1]
            j -= 1
    chosen.reverse()
    return chosen


def max_event_value(events: Sequence[Sequence[int]], k: int) -> int:
    """Return the largest total value from attending at most k events in full.

    Each event is [startDay, endDay, value], and both days belong to the event, so
    two chosen events cannot share a day. Raise ValueError for a negative k, a
    negative value, or an event whose startDay is after its endDay.
    """
    _check_limit(k)
    rows = sorted((end, start, value) for start, end, value in events)
    for end, start, value in rows:
        if start > end:
            raise ValueError("an event cannot end before it starts")
        if value < 0:
            raise ValueError("a value must be zero or more")
    ends = [row[0] for row in rows]
    before = [bisect_left(ends, start) for _, start, _ in rows]  # end < start
    return _best_total([row[2] for row in rows], before, k)


def max_events_attended(events: Sequence[Sequence[int]]) -> int:
    """Return the largest number of events that one person can attend.

    Each event is [startDay, endDay]. Showing up on any one day from startDay to
    endDay attends it, and one day can serve only one event. Raise ValueError for an
    event whose startDay is after its endDay.
    """
    by_start = sorted((start, end) for start, end in events)
    for start, end in by_start:
        if start > end:
            raise ValueError("an event cannot end before it starts")
    open_ends: list[int] = []  # heap of end days of started, unattended events
    attended = 0
    day = 0
    i = 0
    while i < len(by_start) or open_ends:
        if not open_ends:
            # Jump over idle days. Every event that starts before `day` is already
            # in the heap or gone, so this never returns to a used day.
            day = by_start[i][0]
        while i < len(by_start) and by_start[i][0] <= day:
            heapq.heappush(open_ends, by_start[i][1])
            i += 1
        while open_ends and open_ends[0] < day:
            heapq.heappop(open_ends)  # this event expired
        if open_ends:
            heapq.heappop(open_ends)
            attended += 1
            day += 1
    return attended
