"""u097: balance elevator time and stair time under an energy limit."""

from typing import Callable, Optional, Tuple

StairTime = Callable[[int], int]


def _check(**values: int) -> None:
    for name, value in values.items():
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"{name} must be a non-negative integer, got {value!r}")


def _first_valid(n: int, e1: int, e2: int) -> int:
    """Smallest valid m. Every larger m up to n is valid too."""
    if n == 0:
        return 0
    if e1 == 0:
        return n  # No energy is ever gained, so no stair floor can be climbed.
    if e2 == 0:
        return 1  # One ride gives positive energy that is never used up.
    # m * e1 >= (n - m) * e2, rearranged and rounded up.
    return (n * e2 + e1 + e2 - 1) // (e1 + e2)


def _sum_by_steps(n: int, m: int, e1: int, e2: int, c: int) -> int:
    """Stair time of a valid split, one floor at a time, rounding up."""
    energy = m * e1
    total = 0
    for _ in range(n - m):
        total += (c + energy - 1) // energy
        energy -= e2
    return total


def _sum_by_steps_down(n: int, m: int, e1: int, e2: int, c: int) -> int:
    """Stair time of a valid split, one floor at a time, rounding down."""
    energy = m * e1
    total = 0
    for _ in range(n - m):
        total += c // energy
        energy -= e2
    return total


def _sum_grouped(n: int, m: int, e1: int, e2: int, c: int) -> int:
    """Same value as _sum_by_steps, adding equal-cost floors in one go."""
    floors, energy = n - m, m * e1
    if floors == 0 or c == 0:
        return 0
    if e2 == 0:
        return floors * ((c + energy - 1) // energy)
    total = done = 0
    while done < floors:
        current = energy - done * e2
        quotient = (c - 1) // current  # ceil(c / current) is quotient + 1
        lowest = (c - 1) // (quotient + 1) + 1  # lowest energy with that cost
        last = min(floors - 1, (energy - lowest) // e2)
        total += (last - done + 1) * (quotient + 1)
        done = last + 1
    return total


def _first_at_least(low: int, high: int, target: int, diff: StairTime) -> int:
    """First m in [low, high] with diff(m) >= target; diff(high) must qualify."""
    while low < high:
        mid = (low + high) // 2
        if diff(mid) >= target:
            high = mid
        else:
            low = mid + 1
    return low


def _solve(n: int, e1: int, t1: int, e2: int, stair: StairTime) -> Tuple[int, int]:
    """(smallest best m, gap). The difference below never decreases with m."""

    def diff(m: int) -> int:
        return m * t1 - stair(m)

    low = _first_valid(n, e1, e2)
    cross = _first_at_least(low, n, 0, diff)  # diff(n) = n * t1 >= 0
    after = diff(cross)
    if cross > low:
        before = diff(cross - 1)  # negative, the closest value from below
        if -before <= after:
            # This needs t1 > 0, so diff strictly increases and no earlier m ties.
            return cross - 1, -before
    return cross, after


def stair_time(n: int, m: int, e1: int, e2: int, c: int) -> Optional[int]:
    """Return the stair time after riding m floors, or None if m is not valid."""
    _check(n=n, m=m, e1=e1, e2=e2, c=c)
    if m > n:
        raise ValueError(f"m must be at most n, got m={m}, n={n}")
    if m < _first_valid(n, e1, e2):
        return None
    return _sum_grouped(n, m, e1, e2, c)


def min_time_gap(n: int, e1: int, t1: int, e2: int, c: int) -> int:
    """Return the smallest |elevator time - stair time| over all valid splits."""
    _check(n=n, e1=e1, t1=t1, e2=e2, c=c)
    return _solve(n, e1, t1, e2, lambda m: _sum_by_steps(n, m, e1, e2, c))[1]


def min_time_gap_round_down(n: int, e1: int, t1: int, e2: int, c: int) -> int:
    """Like min_time_gap, but each stair floor takes floor(c / E) time."""
    _check(n=n, e1=e1, t1=t1, e2=e2, c=c)
    return _solve(n, e1, t1, e2, lambda m: _sum_by_steps_down(n, m, e1, e2, c))[1]


def best_split(n: int, e1: int, t1: int, e2: int, c: int) -> Tuple[int, int]:
    """Return (m, gap): the smallest gap and the smallest valid m that has it."""
    _check(n=n, e1=e1, t1=t1, e2=e2, c=c)
    return _solve(n, e1, t1, e2, lambda m: _sum_grouped(n, m, e1, e2, c))


def min_time_gap_large(n: int, e1: int, t1: int, e2: int, c: int) -> int:
    """Same answer as min_time_gap, for n up to 10**12 and c up to 10**8."""
    return best_split(n, e1, t1, e2, c)[1]
