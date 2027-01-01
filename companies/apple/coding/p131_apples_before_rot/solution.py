"""p131: the most apples you can eat when each batch rots on a known day."""
from __future__ import annotations

import heapq
from typing import Iterable, Sequence


def _check(apples: Sequence[int], days: Sequence[int]) -> None:
    """Raise ValueError for lists of different lengths or a negative number."""
    if len(apples) != len(days):
        raise ValueError("apples and days must have the same length")
    if any(x < 0 for x in apples) or any(x < 0 for x in days):
        raise ValueError("counts and lifetimes must not be negative")


def max_apples(apples: Sequence[int], days: Sequence[int]) -> int:
    """Return the largest number of apples you can eat at one per day."""
    _check(apples, days)
    batches: list[list[int]] = []  # min-heap of [rot day, apples left]
    eaten = 0
    for today, (count, life) in enumerate(zip(apples, days)):
        if count:
            heapq.heappush(batches, [today + life, count])
        while batches and batches[0][0] <= today:
            heapq.heappop(batches)
        if batches:
            # Lowering the count of the smallest entry keeps it the smallest,
            # so the heap stays valid without a push or a pop.
            batches[0][1] -= 1
            eaten += 1
            if batches[0][1] == 0:
                heapq.heappop(batches)

    # Nothing grows any more, so each batch can be eaten in one step. Every batch that
    # is still here has a rot day of at least `today`, so bite is never negative.
    today = len(apples)
    while batches:
        rot, left = heapq.heappop(batches)
        bite = min(left, rot - today)
        today += bite
        eaten += bite
    return eaten


def eating_plan(apples: Sequence[int], days: Sequence[int]) -> list[tuple[int, int]]:
    """Return (day, grown_on) for each apple of a longest plan, in order of day."""
    _check(apples, days)
    batches: list[list[int]] = []  # min-heap of [rot day, grown on, apples left]
    plan: list[tuple[int, int]] = []
    today = 0
    while today < len(apples) or batches:
        if today < len(apples) and apples[today]:
            heapq.heappush(batches, [today + days[today], today, apples[today]])
        while batches and batches[0][0] <= today:
            heapq.heappop(batches)
        if batches:
            batch = batches[0]
            plan.append((today, batch[1]))
            batch[2] -= 1
            if batch[2] == 0:
                heapq.heappop(batches)
        today += 1
    return plan


def max_apples_with_limit(apples: Sequence[int], days: Sequence[int], limit: int) -> int:
    """Return the largest number of apples you can eat at up to limit per day."""
    _check(apples, days)
    if limit < 0:
        raise ValueError("limit must not be negative")
    batches: list[list[int]] = []  # min-heap of [rot day, apples left]
    eaten = 0
    for today, (count, life) in enumerate(zip(apples, days)):
        if count:
            heapq.heappush(batches, [today + life, count])
        room = limit
        while batches and room:
            rot, left = batches[0]
            bite = min(left, room) if rot > today else 0
            eaten += bite
            room -= bite
            if rot <= today or bite == left:
                heapq.heappop(batches)
            else:
                batches[0][1] -= bite

    end = len(apples)
    later = 0  # apples eaten from day `end` on, which fill the days without a gap
    while batches:
        rot, left = heapq.heappop(batches)
        later += min(left, (rot - end) * limit - later)
    return eaten + later


def max_apples_sparse(batches: Iterable[tuple[int, int, int]]) -> int:
    """Return the largest number of apples you can eat at one per day.

    Each batch is a triple (grown_on, count, life), and the triples may be in any order.
    """
    waiting = sorted(batches)
    if any(x < 0 for batch in waiting for x in batch):
        raise ValueError("days, counts and lifetimes must not be negative")
    good: list[tuple[int, int]] = []  # min-heap of (rot day, apples left)
    eaten = today = i = 0
    while i < len(waiting) or good:
        if not good:
            today = waiting[i][0]  # skip the days with nothing to eat
        while i < len(waiting) and waiting[i][0] <= today:
            grown_on, count, life = waiting[i]
            heapq.heappush(good, (grown_on + life, count))
            i += 1
        rot, left = heapq.heappop(good)
        # Eat from this batch until it ends, rots, or a new batch grows.
        stop = rot if i == len(waiting) else min(rot, waiting[i][0])
        bite = min(left, stop - today)
        eaten += bite
        today += bite
        if bite < left and today < rot:
            heapq.heappush(good, (rot, left - bite))
    return eaten
