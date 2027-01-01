"""p126: the slowest eating speed that finishes every banana pile in time."""

from __future__ import annotations

from collections.abc import Callable, Sequence


def _check_positive(name: str, value: object) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a whole number of at least 1, got {value!r}")


def _check_piles(piles: Sequence[int]) -> None:
    for pile in piles:
        _check_positive("each pile", pile)


def _hours_for(pile: int, speed: int) -> int:
    """Round pile / speed up, with whole numbers only."""
    return (pile + speed - 1) // speed


def _smallest_speed(highest: int, in_time: Callable[[int], bool]) -> int:
    """Find the first speed in 1..highest that is in time.

    The caller guarantees that highest is in time, and that every speed above
    a speed that is in time is also in time.
    """
    low, high = 1, highest
    while low < high:
        middle = (low + high) // 2
        if in_time(middle):
            high = middle  # middle works, so the answer is middle or lower.
        else:
            low = middle + 1  # middle fails, so the answer is higher.
    return low


def min_eating_speed(piles: Sequence[int], h: int) -> int | None:
    """Return the smallest whole speed that finishes every pile within h hours.

    Return None if no speed can. Raise ValueError if h or a pile is not a
    whole number of at least 1.
    """
    return min_speed_shared(piles, h, 1)


def min_speed_without_loss(piles: Sequence[int], h: int) -> int:
    """Variant 1: Return the smallest speed when the rest of an hour can go to the next pile.

    Raise ValueError if h or a pile is not a whole number of at least 1.
    """
    _check_piles(piles)
    _check_positive("h", h)
    return max(1, _hours_for(sum(piles), h))


def min_speed_shared(piles: Sequence[int], h: int, eaters: int) -> int | None:
    """Variant 2: Return the smallest common speed for several eaters who may share a pile.

    Return None if no speed can finish in time. Raise ValueError if h, eaters
    or a pile is not a whole number of at least 1.
    """
    _check_piles(piles)
    _check_positive("h", h)
    _check_positive("eaters", eaters)
    if not piles:
        return 1
    budget = h * eaters
    if budget < len(piles):  # Each pile uses at least one hour of one eater.
        return None
    return _smallest_speed(
        max(piles), lambda speed: sum(_hours_for(pile, speed) for pile in piles) <= budget
    )


def min_speed_with_deadlines(piles: Sequence[tuple[int, int]]) -> int | None:
    """Variant 3: Return the smallest speed when each (size, deadline) pile has its own deadline.

    Return None if no speed can finish in time. Raise ValueError if a size or
    a deadline is not a whole number of at least 1.
    """
    for size, deadline in piles:
        _check_positive("each pile", size)
        _check_positive("each deadline", deadline)
    if not piles:
        return 1
    by_deadline = sorted(piles, key=lambda pile: pile[1])

    def in_time(speed: int) -> bool:
        clock = 0
        for size, deadline in by_deadline:
            clock += _hours_for(size, speed)
            if clock > deadline:
                return False
        return True

    highest = max(size for size, _ in piles)
    if not in_time(highest):  # A higher speed would not shorten any pile.
        return None
    return _smallest_speed(highest, in_time)
