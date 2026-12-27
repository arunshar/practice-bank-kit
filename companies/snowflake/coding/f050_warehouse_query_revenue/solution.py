"""Virtual warehouse revenue: the base problem, two variants and two follow-ups."""

from __future__ import annotations

from collections.abc import Sequence


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_types(revenue: Sequence[int], duration: Sequence[int]) -> None:
    if len(revenue) != len(duration):
        raise ValueError("revenue and duration must have the same length")
    if any(not _is_int(r) or r < 0 for r in revenue):
        raise ValueError("every revenue must be an integer of at least 0")
    if any(not _is_int(d) or d < 1 for d in duration):
        raise ValueError("every duration must be an integer of at least 1")


def _check_window(k: int) -> None:
    if not _is_int(k) or k < 0:
        raise ValueError("the window must be an integer of at least 0")


def best_single_type(
    revenue: Sequence[int], duration: Sequence[int], k: int
) -> tuple[int, int]:
    """Return (type, total) for the one type that earns the most in k minutes.

    Only complete runs count. The lowest type number wins a tie.
    Return (-1, 0) when no type fits. Raise ValueError on invalid input.
    """
    _check_types(revenue, duration)
    _check_window(k)
    best_type, best_total = -1, 0
    for i, (earned, minutes) in enumerate(zip(revenue, duration)):
        if minutes > k:
            continue
        total = (k // minutes) * earned
        # The strict comparison keeps the earlier type on a tie. The first type
        # that fits is accepted even when it earns 0.
        if best_type == -1 or total > best_total:
            best_type, best_total = i, total
    return best_type, best_total


def best_rate_type(revenue: Sequence[int], duration: Sequence[int]) -> int:
    """Return the type with the highest revenue per minute.

    The lowest type number wins a tie. Return -1 when there are no types.
    Raise ValueError on invalid input.
    """
    _check_types(revenue, duration)
    best = -1
    for i in range(len(revenue)):
        # r_i / d_i > r_b / d_b, multiplied out so that no float is needed.
        if best == -1 or revenue[i] * duration[best] > revenue[best] * duration[i]:
            best = i
    return best


def best_each_once(
    revenue: Sequence[int], duration: Sequence[int], k: int
) -> tuple[int, list[int]]:
    """Return (total, positions) when each query can run at most once.

    The chosen queries take at most k minutes together, and total is the largest
    possible revenue. The positions are ascending. Any best set is accepted.
    Raise ValueError on invalid input.
    """
    _check_types(revenue, duration)
    _check_window(k)
    # Minutes beyond the sum of all durations can never be used.
    capacity = min(k, sum(duration))
    best = [0] * (capacity + 1)  # best[c]: most revenue within c minutes so far
    taken: list[bytearray] = []  # taken[i][c]: 1 if query i improved best[c]
    for earned, minutes in zip(revenue, duration):
        row = bytearray(capacity + 1)
        # Go downwards, so best[c - minutes] does not include this query yet.
        for c in range(capacity, minutes - 1, -1):
            candidate = best[c - minutes] + earned
            if candidate > best[c]:
                best[c] = candidate
                row[c] = 1
        taken.append(row)

    chosen: list[int] = []
    c = capacity
    for i in range(len(revenue) - 1, -1, -1):
        if taken[i][c]:
            chosen.append(i)
            c -= duration[i]
    chosen.reverse()
    return best[capacity], chosen


def best_any_mix(revenue: Sequence[int], duration: Sequence[int], k: int) -> int:
    """Return the largest total revenue when types can be mixed and repeated.

    Only complete runs count. Raise ValueError on invalid input.
    """
    _check_types(revenue, duration)
    _check_window(k)
    if not revenue:
        return 0
    # From this limit on, some best plan contains a run of the best-rate type
    # (solution.md has the proof), so those runs can be taken out in advance.
    star = best_rate_type(revenue, duration)
    limit = duration[star] * max(duration)
    base = 0
    if k >= limit:
        runs = (k - limit) // duration[star] + 1
        base = runs * revenue[star]
        k -= runs * duration[star]

    best = [0] * (k + 1)
    for earned, minutes in zip(revenue, duration):
        # Go upwards, so best[c - minutes] may already include this type.
        for c in range(minutes, k + 1):
            candidate = best[c - minutes] + earned
            if candidate > best[c]:
                best[c] = candidate
    return base + best[k]


def best_for_every_window(
    revenue: Sequence[int], duration: Sequence[int], max_k: int
) -> list[tuple[int, int]]:
    """Return a list whose entry t equals best_single_type(revenue, duration, t).

    The list covers t = 0 to max_k. Raise ValueError on invalid input.
    """
    _check_types(revenue, duration)
    _check_window(max_k)
    # Among types with the same duration, only the best payer can win.
    by_duration: dict[int, int] = {}
    for i, minutes in enumerate(duration):
        if minutes <= max_k:
            held = by_duration.get(minutes)
            if held is None or revenue[i] > revenue[held]:
                by_duration[minutes] = i

    # A type's total changes only at multiples of its duration. Record it there.
    answers: list[tuple[int, int]] = [(-1, 0)] * (max_k + 1)
    for minutes, i in by_duration.items():
        total = 0
        for t in range(minutes, max_k + 1, minutes):
            total += revenue[i]
            if _beats((i, total), answers[t]):
                answers[t] = (i, total)
    # Carry the best answer forward to the minutes between the multiples.
    for t in range(1, max_k + 1):
        if _beats(answers[t - 1], answers[t]):
            answers[t] = answers[t - 1]
    return answers


def _beats(a: tuple[int, int], b: tuple[int, int]) -> bool:
    """Tell whether answer a = (type, total) is better than answer b."""
    if a[0] == -1:
        return False
    if b[0] == -1:
        return True
    return a[1] > b[1] or (a[1] == b[1] and a[0] < b[0])
