"""Smallest ship capacity that delivers an ordered list of packages in time."""

from __future__ import annotations

from collections.abc import Callable, Sequence

MAX_ANY_ORDER_PACKAGES = 12
"""Largest number of packages that min_ship_capacity_any_order accepts."""


def _is_whole(value: object) -> bool:
    # bool is a subclass of int, so it needs its own test.
    return isinstance(value, int) and not isinstance(value, bool)


def _check_positive(name: str, value: int) -> None:
    if not _is_whole(value) or value < 1:
        raise ValueError(f"{name} must be a whole number of at least 1, got {value!r}")


def _check_weights(weights: Sequence[int]) -> None:
    for index, weight in enumerate(weights):
        _check_positive(f"weights[{index}]", weight)


def _greedy_days(
    weights: Sequence[int], capacity: int, max_packages: int | None = None
) -> int:
    """Fill each trip until the next package does not fit, and count the trips.

    The caller guarantees that capacity >= max(weights).
    """
    if not weights:
        return 0
    days, load, count = 1, 0, 0
    for weight in weights:
        if load + weight > capacity or count == max_packages:
            days += 1  # this package opens a new trip
            load, count = 0, 0
        load += weight
        count += 1
    return days


def _smallest_feasible(low: int, high: int, feasible: Callable[[int], bool]) -> int:
    """Return the smallest feasible value in [low, high].

    Requires feasible(high), and that feasibility never turns off as values grow.
    Invariant: every value below low fails, and high works.
    """
    while low < high:
        middle = low + (high - low) // 2  # middle < high, so the range shrinks
        if feasible(middle):
            high = middle  # middle works and may be the answer, so keep it
        else:
            low = middle + 1  # middle fails, so drop it
    return low


def min_ship_capacity(weights: Sequence[int], days: int) -> int:
    """Return the smallest capacity that ships all packages in order within days.

    An empty list gives 0. Raise ValueError for an invalid weight or day count.
    """
    _check_weights(weights)
    _check_positive("days", days)
    if not weights:
        return 0
    return _smallest_feasible(
        max(weights),  # the heaviest package must fit on some trip
        sum(weights),  # this capacity ships everything on day one
        lambda capacity: _greedy_days(weights, capacity) <= days,
    )


def shipping_plan(weights: Sequence[int], days: int) -> list[list[int]]:
    """Return the weights carried on each trip at the smallest capacity.

    Every package leaves on the earliest day that this capacity allows, and no
    trip is empty. An empty list gives []. Raise ValueError for an invalid
    weight or day count.
    """
    capacity = min_ship_capacity(weights, days)
    trips: list[list[int]] = []
    load = 0
    for weight in weights:
        if not trips or load + weight > capacity:
            trips.append([])
            load = 0
        trips[-1].append(weight)
        load += weight
    return trips


def min_ship_capacity_with_limit(
    weights: Sequence[int], days: int, max_packages: int
) -> int | None:
    """Return the smallest capacity when a trip carries at most max_packages.

    Return None when no capacity is enough. An empty list gives 0. Raise
    ValueError for an invalid weight, day count or package limit.
    """
    _check_weights(weights)
    _check_positive("days", days)
    _check_positive("max_packages", max_packages)
    if not weights:
        return 0
    if len(weights) > days * max_packages:
        return None  # there are not enough places, whatever the capacity is
    return _smallest_feasible(
        max(weights),
        sum(weights),
        lambda capacity: _greedy_days(weights, capacity, max_packages) <= days,
    )


def _any_order_days(weights: Sequence[int], capacity: int) -> int:
    """Return the fewest trips when the packages may leave in any order."""
    # best[mask] is the smallest (trips, load of the last trip) for that subset.
    # Fewer trips win first, and then a lighter last trip leaves more room.
    size = 1 << len(weights)
    worst = (len(weights) + 1, 0)
    best = [worst] * size
    best[0] = (0, capacity)  # a "full" trip 0 makes the first package open trip 1
    for mask in range(size):
        trips, load = best[mask]
        for index, weight in enumerate(weights):
            if mask >> index & 1:
                continue
            if load + weight <= capacity:
                option = (trips, load + weight)
            else:
                option = (trips + 1, weight)
            grown = mask | 1 << index
            if option < best[grown]:
                best[grown] = option
    return best[-1][0]


def min_ship_capacity_any_order(weights: Sequence[int], days: int) -> int:
    """Return the smallest capacity when packages may leave in any order.

    An empty list gives 0. Raise ValueError for an invalid weight or day count,
    or for more than MAX_ANY_ORDER_PACKAGES packages.
    """
    _check_weights(weights)
    _check_positive("days", days)
    if len(weights) > MAX_ANY_ORDER_PACKAGES:
        raise ValueError(f"at most {MAX_ANY_ORDER_PACKAGES} packages are supported")
    if not weights:
        return 0
    return _smallest_feasible(
        max(weights),
        sum(weights),
        lambda capacity: _any_order_days(weights, capacity) <= days,
    )


def days_needed(weights: Sequence[int], capacity: int) -> int:
    """Return the fewest days that a ship of this capacity needs, in list order.

    An empty list needs 0 days. Raise ValueError for an invalid weight, or for a
    capacity that is not a whole number, is negative, or is below the heaviest
    package.
    """
    _check_weights(weights)
    if not _is_whole(capacity) or capacity < max(weights, default=0):
        raise ValueError(f"capacity {capacity!r} cannot carry every package")
    return _greedy_days(weights, capacity)
