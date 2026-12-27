"""q052: phone batteries used in a fixed cycle until a usage target."""

from __future__ import annotations


def _check(t: int, capacity: list[int], recharge: list[int]) -> None:
    """Raise ValueError when the input breaks the rules of the problem."""
    if t < 1:
        raise ValueError("t must be at least 1")
    if not capacity or len(capacity) != len(recharge):
        raise ValueError("capacity and recharge must be non-empty and equal in length")
    if min(capacity) < 1:
        raise ValueError("every capacity must be at least 1")
    if min(recharge) < 0:
        raise ValueError("no recharge time may be negative")


def _simulate(t: int, capacity: list[int], recharge: list[int]) -> tuple[list[int], int]:
    """Play every insertion in order. Return the emptied indices and the finish time."""
    _check(t, capacity, recharge)
    ready = [0] * len(capacity)  # real time at which each battery is full again
    drained: list[int] = []
    clock = 0
    left = t  # usage minutes still needed
    i = 0
    while left > 0:
        clock = max(clock, ready[i])  # the phone is off until battery i is ready
        run = min(capacity[i], left)
        clock += run
        left -= run
        if run == capacity[i]:  # emptied, also when this lands exactly on the target
            drained.append(i)
            ready[i] = clock + recharge[i]
        i = (i + 1) % len(capacity)
    return drained, clock


def full_drains(t: int, capacity: list[int], recharge: list[int]) -> list[int]:
    """Return the indices of completely emptied batteries, in the order they emptied."""
    return _simulate(t, capacity, recharge)[0]


def finish_time(t: int, capacity: list[int], recharge: list[int]) -> int:
    """Return the real time at which the phone reaches t minutes of usage."""
    return _simulate(t, capacity, recharge)[1]


def drain_count_and_finish_time(
    t: int, capacity: list[int], recharge: list[int]
) -> tuple[int, int]:
    """Return how many times a battery was emptied, and the finish time, for large t."""
    _check(t, capacity, recharge)
    one_pass = sum(capacity)  # usage minutes in one round
    slowest = max(c + r for c, r in zip(capacity, recharge))
    pace = max(one_pass, slowest)  # length of every round after the first
    k = (t - 1) // one_pass  # rounds that are complete before the last use
    rest = t - k * one_pass  # usage minutes in round k, from 1 to one_pass
    before = 0  # usage minutes of the batteries ahead of i in one round
    own = 0  # largest capacity + recharge among batteries 0 to i
    for i, (minutes, wait) in enumerate(zip(capacity, recharge)):
        own = max(own, minutes + wait)
        if rest <= before + minutes:
            break
        before += minutes
    # Battery i starts its use in round k at time before + delay.
    delay = max(k * own, (k - 1) * pace + one_pass) if k else 0
    emptied = rest == before + minutes
    return k * len(capacity) + i + emptied, delay + rest
