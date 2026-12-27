"""Reference solution for d017: slowest speed that still meets the deadline."""
from __future__ import annotations

import heapq
from collections.abc import Callable, Sequence

# The largest number of orders that minimum_speed_one_owner accepts.
MAX_ONE_OWNER_ORDERS = 12


def _check_positive(name: str, value: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a whole number of at least 1, got {value!r}")


def _check_workloads(workloads: Sequence[int]) -> None:
    for workload in workloads:
        _check_positive("each workload", workload)


def _hours_for(workload: int, speed: int) -> int:
    """Round workload / speed up. The workload is at least 1."""
    return (workload + speed - 1) // speed


def _smallest_speed(highest: int, in_time: Callable[[int], bool]) -> int:
    """Find the first speed in 1..highest that is in time.

    The caller guarantees that `highest` is in time, and that every speed
    above a speed that is in time is also in time.
    """
    low, high = 1, highest
    while low < high:
        middle = (low + high) // 2
        if in_time(middle):
            high = middle  # middle works, so the answer is middle or lower.
        else:
            low = middle + 1  # middle fails, so the answer is higher.
    return low


def minimum_speed(workloads: Sequence[int], hours: int) -> int | None:
    """Return the smallest speed that finishes every order in time, or None if no speed can."""
    _check_workloads(workloads)
    _check_positive("hours", hours)
    if not workloads:
        return 1
    if hours < len(workloads):  # Each order takes at least one hour of its own.
        return None

    def in_time(speed: int) -> bool:
        return sum(_hours_for(workload, speed) for workload in workloads) <= hours

    return _smallest_speed(max(workloads), in_time)


def minimum_speed_without_loss(workloads: Sequence[int], hours: int) -> int:
    """Variant 1: Return the smallest speed when a finished hour's spare time can be used."""
    _check_workloads(workloads)
    _check_positive("hours", hours)
    return max(1, _hours_for(sum(workloads), hours))


def _minimum_speed_for_team(
    workloads: Sequence[int],
    hours: int,
    dashers: int,
    durations_fit: Callable[[list[int]], bool],
) -> int | None:
    """Shared frame of variants 2 to 5. Only the test on the order durations differs."""
    _check_workloads(workloads)
    _check_positive("hours", hours)
    _check_positive("dashers", dashers)
    if not workloads:
        return 1
    # At the largest workload every order takes one hour, and one dasher
    # can do `hours` of those, so this test is exact for all four variants.
    if len(workloads) > hours * dashers:
        return None
    return _smallest_speed(
        max(workloads),
        lambda speed: durations_fit([_hours_for(workload, speed) for workload in workloads]),
    )


def minimum_speed_shared(workloads: Sequence[int], hours: int, dashers: int) -> int | None:
    """Variant 2: Return the smallest speed when several dashers may share an order in the same hour.

    Return None if no speed can finish in time.
    """
    return _minimum_speed_for_team(
        workloads, hours, dashers, lambda durations: sum(durations) <= hours * dashers
    )


def minimum_speed_handoff(workloads: Sequence[int], hours: int, dashers: int) -> int | None:
    """Variant 3: Return the smallest speed when an order may change hands only between hours.

    Return None if no speed can finish in time.
    """
    return _minimum_speed_for_team(
        workloads,
        hours,
        dashers,
        lambda durations: max(durations) <= hours and sum(durations) <= hours * dashers,
    )


def _fits_one_owner(durations: list[int], hours: int, dashers: int) -> bool:
    """Decide exactly whether the durations fit into `dashers` shifts of `hours` hours."""
    if max(durations) > hours or sum(durations) > hours * dashers:
        return False
    # best[done] is the least (closed shifts, hours used in the open shift)
    # over all ways to place the set of orders in the bit mask `done`.
    # Tuples compare left to right, and a smaller tuple is never worse.
    count = len(durations)
    best = [(count + 1, 0)] * (1 << count)
    best[0] = (0, 0)
    for done in range(1 << count):
        closed, used = best[done]
        for order, duration in enumerate(durations):
            if done >> order & 1:
                continue
            if used + duration <= hours:
                candidate = (closed, used + duration)
            else:
                candidate = (closed + 1, duration)
            after = done | 1 << order
            if candidate < best[after]:
                best[after] = candidate
    return best[-1][0] + 1 <= dashers


def minimum_speed_one_owner(workloads: Sequence[int], hours: int, dashers: int) -> int | None:
    """Variant 4: Return the smallest speed when each order stays with one dasher.

    Return None if no speed can finish in time. Raise ValueError for more
    than MAX_ONE_OWNER_ORDERS orders.
    """
    if len(workloads) > MAX_ONE_OWNER_ORDERS:
        raise ValueError(f"at most {MAX_ONE_OWNER_ORDERS} orders are supported")
    return _minimum_speed_for_team(
        workloads, hours, dashers, lambda durations: _fits_one_owner(durations, hours, dashers)
    )


def _fits_priority_list(durations: list[int], hours: int, dashers: int) -> bool:
    # Dashers beyond the number of orders would stay idle, so skip them.
    free_at = [0] * min(dashers, len(durations))  # All zeros is already a heap.
    for duration in durations:
        finish = free_at[0] + duration  # The first dasher to become free takes it.
        if finish > hours:
            return False
        heapq.heapreplace(free_at, finish)
    return True


def minimum_speed_priority_list(workloads: Sequence[int], hours: int, dashers: int) -> int | None:
    """Variant 5: Return the smallest speed when free dashers take whole orders in list order.

    Return None if no speed can finish in time.
    """
    return _minimum_speed_for_team(
        workloads, hours, dashers, lambda durations: _fits_priority_list(durations, hours, dashers)
    )


def minimum_speed_with_deadlines(orders: Sequence[tuple[int, int]]) -> int | None:
    """Follow-up 5: Return the smallest speed when each (workload, deadline) pair has its own deadline.

    One dasher does all the work and chooses the order. Return None if no speed can finish in time.
    """
    for workload, deadline in orders:
        _check_positive("each workload", workload)
        _check_positive("each deadline", deadline)
    if not orders:
        return 1
    by_deadline = sorted(orders, key=lambda order: order[1])

    def in_time(speed: int) -> bool:
        clock = 0
        for workload, deadline in by_deadline:
            clock += _hours_for(workload, speed)
            if clock > deadline:
                return False
        return True

    highest = max(workload for workload, _ in orders)
    if not in_time(highest):  # A higher speed would not shorten any order.
        return None
    return _smallest_speed(highest, in_time)
