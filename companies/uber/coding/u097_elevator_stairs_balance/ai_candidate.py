"""u097: balance elevator time and stair time under an energy limit.

The signed difference (elevator time minus stair time) never decreases as the
number of elevator floors grows, so we binary search for its sign change and
compare the two neighbouring splits.
"""

from typing import Callable, Optional, Tuple


def _validate(*values: int) -> None:
    for value in values:
        if type(value) is not int or value < 0:
            raise ValueError(f"expected a non-negative integer, got {value!r}")


def _is_valid(n: int, m: int, e1: int, e2: int, c: int) -> bool:
    """Can the remaining n - m floors be climbed after riding m floors?"""
    energy = m * e1
    if energy < (n - m) * e2:
        return False
    return m == n or energy > 0 or c == 0


def _first_true(low: int, high: int, predicate: Callable[[int], bool]) -> int:
    """First value in [low, high] satisfying a monotone predicate."""
    while low < high:
        mid = (low + high) // 2
        if predicate(mid):
            high = mid
        else:
            low = mid + 1
    return low


def _climb(n: int, m: int, e1: int, e2: int, c: int, round_up: bool) -> int:
    """Simulate the stairs floor by floor."""
    if c == 0:
        return 0
    energy = m * e1
    total = 0
    for _ in range(n - m):
        total += (c + energy - 1) // energy if round_up else c // energy
        energy -= e2
    return total


def _climb_grouped(n: int, m: int, e1: int, e2: int, c: int) -> int:
    """Stair time, adding consecutive floors that share a cost in one step."""
    if c == 0:
        return 0
    energy = m * e1
    remaining = n - m
    total = 0
    while remaining > 0:
        cost = (c + energy - 1) // energy
        lowest = (c + cost - 1) // cost
        count = (energy - lowest) // e2 + 1 if e2 else 1
        count = min(count, remaining)
        total += count * cost
        remaining -= count
        energy -= count * e2
    return total


def _search(
    n: int, e1: int, t1: int, e2: int, c: int, stairs: Callable[[int], int]
) -> Tuple[int, int]:
    """Return (m, gap) for the split closest to balance."""

    def diff(m: int) -> int:
        return m * t1 - stairs(m)

    start = _first_true(0, n, lambda m: _is_valid(n, m, e1, e2, c))
    cross = _first_true(start, n, lambda m: diff(m) >= 0)
    after = diff(cross)
    if cross == start:
        return cross, after
    before = -diff(cross - 1)
    if after <= before:
        return cross, after
    return cross - 1, before


def stair_time(n: int, m: int, e1: int, e2: int, c: int) -> Optional[int]:
    """Stair time after riding m floors, or None if the split is not valid."""
    _validate(n, m, e1, e2, c)
    if m > n:
        raise ValueError(f"m={m} exceeds n={n}")
    if not _is_valid(n, m, e1, e2, c):
        return None
    return _climb_grouped(n, m, e1, e2, c)


def min_time_gap(n: int, e1: int, t1: int, e2: int, c: int) -> int:
    """Smallest |elevator time - stair time| over all valid splits."""
    _validate(n, e1, t1, e2, c)
    return _search(n, e1, t1, e2, c, lambda m: _climb(n, m, e1, e2, c, True))[1]


def min_time_gap_round_down(n: int, e1: int, t1: int, e2: int, c: int) -> int:
    """Variant in which each stair floor takes floor(c / E) time."""
    _validate(n, e1, t1, e2, c)
    return _search(n, e1, t1, e2, c, lambda m: _climb(n, m, e1, e2, c, False))[1]


def best_split(n: int, e1: int, t1: int, e2: int, c: int) -> Tuple[int, int]:
    """(m, gap) with the smallest gap, preferring the smallest m on ties."""
    _validate(n, e1, t1, e2, c)
    return _search(n, e1, t1, e2, c, lambda m: _climb_grouped(n, m, e1, e2, c))


def min_time_gap_large(n: int, e1: int, t1: int, e2: int, c: int) -> int:
    """min_time_gap for very tall buildings (n up to 10**12, c up to 10**8)."""
    return best_split(n, e1, t1, e2, c)[1]
