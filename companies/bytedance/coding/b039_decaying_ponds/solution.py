"""b039: best total catch from ponds that shrink each hour.

A pond with yield m offers the catches m, m - 1, ..., 1. The answer is the sum
of the `hours` largest catches over all ponds.

Base problem:
    max_fish                sort and take blocks of hours, O(N log N)
    max_fish_heap           hour by hour with a max-heap, the slow start
    max_fish_binary_search  search for the final level, O(N log max(M))
    max_fish_linear         random pivots, O(N) expected
Variants:
    fishing_plan            hours per pond
    max_fish_must_fish      yields go below zero and every hour is used
    max_fish_with_drops     each pond has its own drop per visit

Every function uses loops only, so the recursion limit does not matter.
"""

import heapq
import random
from typing import List, Optional, Sequence


def _check(yields: Sequence[int], hours: int) -> None:
    """Raise ValueError unless all inputs are non-negative integers."""
    # type(...) is int also rejects Booleans, which are a subclass of int.
    if type(hours) is not int or hours < 0:
        raise ValueError("hours must be a non-negative integer")
    if any(type(value) is not int or value < 0 for value in yields):
        raise ValueError("every yield must be a non-negative integer")


def _series(high: int, count: int) -> int:
    """Return high + (high - 1) + ... with `count` terms."""
    return count * (2 * high - count + 1) // 2


def _sweep(yields: Sequence[int], hours: int, floor: Optional[int]) -> int:
    """Lower the highest ponds together until the hours or the fish run out.

    `floor` is the level where fishing stops. None means that there is no floor.
    """
    levels = sorted(yields, reverse=True)
    total = 0
    for index, level in enumerate(levels):
        width = index + 1  # this many ponds now stand at `level`
        next_level = levels[width] if width < len(levels) else floor
        if next_level is not None:
            depth = level - next_level
            if width * depth <= hours:
                # The whole block down to the next pond fits.
                total += width * _series(level, depth)
                hours -= width * depth
                continue
        # The hours end inside this block: some full rounds, then a partial one.
        rounds, extra = divmod(hours, width)
        total += width * _series(level, rounds)
        total += extra * (level - rounds)
        return total
    return total


def max_fish(yields: Sequence[int], hours: int) -> int:
    """Return the largest total catch. O(N log N) time, O(N) space."""
    _check(yields, hours)
    return _sweep(yields, hours, floor=0)


def max_fish_heap(yields: Sequence[int], hours: int) -> int:
    """Take the best pond in each hour. O(N + K log N) time."""
    _check(yields, hours)
    heap = [-value for value in yields if value > 0]  # negated for a max-heap
    heapq.heapify(heap)
    total = 0
    for _ in range(hours):
        if not heap:
            break
        best = -heap[0]
        total += best
        if best > 1:
            heapq.heapreplace(heap, -(best - 1))
        else:
            heapq.heappop(heap)
    return total


def _final_level(yields: Sequence[int], hours: int) -> int:
    """Return the smallest level T >= 0 such that all catches above T fit.

    A pond with yield m has max(0, m - T) catches above T.
    """
    low, high = 0, max(yields, default=0)
    while low < high:
        middle = (low + high) // 2
        if sum(value - middle for value in yields if value > middle) <= hours:
            high = middle
        else:
            low = middle + 1
    return low


def _total_at_level(yields: Sequence[int], hours: int, level: int) -> int:
    """Add all catches above `level`, then use the spare hours at `level`."""
    total = 0
    spare = hours
    for value in yields:
        if value > level:
            total += _series(value, value - level)
            spare -= value - level
    # At level 0 the spare hours catch nothing, and the product is 0.
    return total + spare * level


def max_fish_binary_search(yields: Sequence[int], hours: int) -> int:
    """Binary search on the final level. O(N log max(M)) time, O(1) space."""
    _check(yields, hours)
    return _total_at_level(yields, hours, _final_level(yields, hours))


def max_fish_linear(yields: Sequence[int], hours: int) -> int:
    """Find the final level with random pivots. O(N) expected time."""
    _check(yields, hours)
    rng = random.Random(39)
    candidates = list(yields)
    count = 0  # ponds known to end at or above the final level
    height = 0  # sum of the yields of those ponds
    while candidates:
        pivot = rng.choice(candidates)
        upper = [value for value in candidates if value >= pivot]
        new_count = count + len(upper)
        new_height = height + sum(upper)
        if new_height - new_count * pivot <= hours:
            # All catches above the pivot fit, so the level is at most the pivot.
            count, height = new_count, new_height
            candidates = [value for value in candidates if value < pivot]
        else:
            # The level is above the pivot, so lower ponds are never fished.
            candidates = [value for value in upper if value > pivot]
    if count == 0:
        return 0  # there are no ponds
    # Smallest T >= 0 with height - count * T <= hours (division rounded up).
    level = max(0, -((hours - height) // count))
    return _total_at_level(yields, hours, level)


def fishing_plan(yields: Sequence[int], hours: int) -> List[int]:
    """Return the hours per pond in a best plan, without useless hours."""
    _check(yields, hours)
    level = _final_level(yields, hours)
    plan = [max(0, value - level) for value in yields]
    spare = hours - sum(plan)
    if level > 0:
        # More than `spare` ponds can still give `level` fish once more.
        for index, value in enumerate(yields):
            if spare == 0:
                break
            if value >= level:
                plan[index] += 1
                spare -= 1
    return plan


def max_fish_must_fish(yields: Sequence[int], hours: int) -> int:
    """Return the best total when yields can go negative and no hour is idle."""
    _check(yields, hours)
    if hours > 0 and len(yields) == 0:
        raise ValueError("there is no pond for the hours that must be used")
    return _sweep(yields, hours, floor=None)


def max_fish_with_drops(
    yields: Sequence[int], drops: Sequence[int], hours: int
) -> int:
    """Return the best total when pond i loses drops[i] fish per visit.

    The yields stop at zero. O(N log max(M)) time, O(1) extra space.
    """
    _check(yields, hours)
    if len(drops) != len(yields):
        raise ValueError("yields and drops must have the same length")
    if any(type(drop) is not int or drop < 1 for drop in drops):
        raise ValueError("every drop must be an integer of at least 1")

    def visits_above(value: int, drop: int, level: int) -> int:
        """Count the catches value, value - drop, ... that exceed level."""
        return 0 if value <= level else (value - level - 1) // drop + 1

    low, high = 0, max(yields, default=0)
    while low < high:
        middle = (low + high) // 2
        needed = sum(visits_above(v, d, middle) for v, d in zip(yields, drops))
        if needed <= hours:
            high = middle
        else:
            low = middle + 1

    total = 0
    spare = hours
    for value, drop in zip(yields, drops):
        visits = visits_above(value, drop, low)
        total += visits * value - drop * (visits * (visits - 1) // 2)
        spare -= visits
    return total + spare * low
