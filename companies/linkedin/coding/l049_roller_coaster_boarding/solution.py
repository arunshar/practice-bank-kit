"""Roller coaster boarding simulation: the base problem and its variants."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

RULES = ("own_rows", "share_rows", "same_row", "split")


def _check_int(name: str, value: object, minimum: int) -> None:
    """Raise ValueError unless value is a plain int that is at least minimum."""
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


@dataclass(frozen=True)
class Coaster:
    """The fixed facts about one coaster. Bad values raise ValueError.

    seats_per_row, rows and ride_time are integers of at least 1.
    turnaround_time is an integer of at least 0.
    """

    seats_per_row: int
    rows: int
    ride_time: int
    turnaround_time: int

    def __post_init__(self) -> None:
        for name in ("seats_per_row", "rows", "ride_time", "turnaround_time"):
            value = getattr(self, name)
            minimum = 0 if name == "turnaround_time" else 1
            if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
                raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


@dataclass(frozen=True)
class Report:
    """The result of one simulation.

    rides: for each ride, the indices of its groups in boarding order.
    ride_starts: the start time of each ride.
    ride_count: the number of rides.
    total_time: the time at which the last ride ends, or 0 with no rides.
    seat_utilization: people carried / seats offered, or 0.0 with no rides.
    wait_times: for each group, the time from its arrival to the start of the
        ride that carries its last member.
    """

    rides: tuple[tuple[int, ...], ...]
    ride_starts: tuple[int, ...]
    ride_count: int
    total_time: int
    seat_utilization: float
    wait_times: tuple[int, ...]


def simulate(
    coaster: Coaster, groups: Sequence[int], rule: str = "own_rows"
) -> Report:
    """Return the Report for groups that all wait at time 0, in line order.

    rule is one of RULES. Raise ValueError for an unknown rule, a group size
    below 1, or a group that can never ride under the rule.
    """
    if rule not in RULES:
        raise ValueError(f"unknown rule {rule!r}")
    _check_groups(groups)
    if rule == "own_rows":
        rides = _fill_in_order(_row_needs(coaster, groups), coaster.rows)
    elif rule == "share_rows":
        seats = coaster.seats_per_row * coaster.rows
        _check_fits(groups, seats)
        rides = _fill_in_order(groups, seats)
    elif rule == "same_row":
        # Walk over rows first, then cut the rows into trains.
        _check_fits(groups, coaster.seats_per_row)
        filled_rows = _fill_in_order(groups, coaster.seats_per_row)
        rides = [
            [index for row in filled_rows[k : k + coaster.rows] for index in row]
            for k in range(0, len(filled_rows), coaster.rows)
        ]
    else:
        rides = _fill_with_splits(groups, coaster.seats_per_row * coaster.rows)
    return _back_to_back_report(coaster, groups, rides)


def simulate_with_skipping(coaster: Coaster, groups: Sequence[int]) -> Report:
    """Return the Report when smaller groups may pass a group that cannot fit.

    Groups never share a row. For each ride the operator walks the line once
    from the front and seats every group that still fits. All groups wait at
    time 0. Raise ValueError as simulate does.
    """
    _check_groups(groups)
    needs = _row_needs(coaster, groups)
    # Each group goes to the earliest ride with enough free rows. That gives
    # the same rides as walking the line once per ride (see solution.md).
    size = 1
    while size < len(needs):
        size *= 2
    most_free = [coaster.rows] * (2 * size)  # max tree over candidate rides
    rides: list[list[int]] = []
    for index, need in enumerate(needs):
        node = 1
        while node < size:
            node *= 2
            if most_free[node] < need:
                node += 1
        ride = node - size
        if ride == len(rides):
            rides.append([])
        rides[ride].append(index)
        most_free[node] -= need
        node //= 2
        while node:
            most_free[node] = max(most_free[2 * node], most_free[2 * node + 1])
            node //= 2
    return _back_to_back_report(coaster, groups, rides)


def simulate_with_arrivals(
    coaster: Coaster, groups: Sequence[int], arrivals: Sequence[int]
) -> Report:
    """Return the Report when group i joins the line at time arrivals[i].

    Groups never share a row and board in line order. A ride starts as soon as
    the train is ready and at least one group is waiting. A group that arrives
    exactly at the start may board. Time starts at 0. Raise ValueError as
    simulate does, and also when arrivals has the wrong length, holds a
    negative time, or decreases.
    """
    _check_groups(groups)
    if len(arrivals) != len(groups):
        raise ValueError("arrivals and groups must have the same length")
    for index, moment in enumerate(arrivals):
        _check_int(f"arrivals[{index}]", moment, 0)
        if index and moment < arrivals[index - 1]:
            raise ValueError("arrivals must not decrease")
    needs = _row_needs(coaster, groups)
    rides: list[list[int]] = []
    starts: list[int] = []
    ready = 0
    front = 0
    while front < len(groups):
        start = max(ready, arrivals[front])
        free = coaster.rows
        ride: list[int] = []
        while (
            front < len(groups)
            and arrivals[front] <= start
            and needs[front] <= free
        ):
            free -= needs[front]
            ride.append(front)
            front += 1
        rides.append(ride)
        starts.append(start)
        ready = start + coaster.ride_time + coaster.turnaround_time
    return _make_report(coaster, groups, rides, starts, arrivals)


def min_rides_any_order(coaster: Coaster, groups: Sequence[int]) -> int:
    """Return the fewest rides that carry all groups when order is free.

    Groups never share a row and never split. At most 16 groups are accepted.
    Raise ValueError for more, and also as simulate does.
    """
    _check_groups(groups)
    if len(groups) > 16:
        raise ValueError("at most 16 groups are accepted")
    needs = _row_needs(coaster, groups)
    full = 1 << len(needs)
    # best[mask] = (rides used, rows used on the last ride), smallest first.
    # Starting from a "full" ride 0 makes the first group open ride 1.
    best = [(len(needs) + 1, 0)] * full
    best[0] = (0, coaster.rows)
    for mask in range(full):
        used_rides, used_rows = best[mask]
        for index, need in enumerate(needs):
            if mask >> index & 1:
                continue
            if used_rows + need <= coaster.rows:
                candidate = (used_rides, used_rows + need)
            else:
                candidate = (used_rides + 1, need)
            larger = mask | 1 << index
            if candidate < best[larger]:
                best[larger] = candidate
    return best[full - 1][0]


def riders_with_rejoin(
    coaster: Coaster, groups: Sequence[int], ride_limit: int
) -> int:
    """Return how many people ride in total over exactly ride_limit rides.

    Groups never share a row and board in line order. After each ride its
    groups go to the back of the line in the same order, before the next ride
    boards. A group rides at most once per ride, and a person who rides twice
    counts twice. Raise ValueError for a negative ride_limit, and also as
    simulate does.
    """
    _check_groups(groups)
    _check_int("ride_limit", ride_limit, 0)
    needs = _row_needs(coaster, groups)
    n = len(groups)
    if n == 0:
        return 0
    # For each possible front group: who is next, and how many people ride.
    next_front = [0] * n
    people = [0] * n
    end = used_rows = seated = 0  # the window is groups front .. end - 1
    for front in range(n):
        while end - front < n and used_rows + needs[end % n] <= coaster.rows:
            used_rows += needs[end % n]
            seated += groups[end % n]
            end += 1
        next_front[front] = end % n
        people[front] = seated
        used_rows -= needs[front]
        seated -= groups[front]
    # Follow the fronts until one repeats, then jump over whole cycles.
    seen_at = [-1] * n
    totals = [0]  # totals[k] = people carried by the first k rides
    front = 0
    while len(totals) <= ride_limit and seen_at[front] < 0:
        seen_at[front] = len(totals) - 1
        totals.append(totals[-1] + people[front])
        front = next_front[front]
    done = len(totals) - 1
    if done == ride_limit:
        return totals[-1]
    first = seen_at[front]
    cycles, extra = divmod(ride_limit - first, done - first)
    return cycles * (totals[done] - totals[first]) + totals[first + extra]


def total_time(
    ride_count: int,
    ride_time: int,
    turnaround_time: int,
    charge_every_ride: bool = False,
) -> int:
    """Return the length of the whole session, or 0 with no rides.

    By default the turnaround is counted only between two rides. When
    charge_every_ride is True, it is counted once for every ride.
    """
    _check_int("ride_count", ride_count, 0)
    _check_int("ride_time", ride_time, 1)
    _check_int("turnaround_time", turnaround_time, 0)
    if ride_count == 0:
        return 0
    turnarounds = ride_count if charge_every_ride else ride_count - 1
    return ride_count * ride_time + turnarounds * turnaround_time


# Private helpers


def _check_groups(groups: Sequence[int]) -> None:
    for index, size in enumerate(groups):
        _check_int(f"groups[{index}]", size, 1)


def _check_fits(needs: Sequence[int], budget: int) -> None:
    for index, need in enumerate(needs):
        if need > budget:
            raise ValueError(f"group {index} can never ride under this rule")


def _row_needs(coaster: Coaster, groups: Sequence[int]) -> list[int]:
    """Whole rows that each group takes when it shares none of them."""
    seats = coaster.seats_per_row
    needs = [(size + seats - 1) // seats for size in groups]
    _check_fits(needs, coaster.rows)
    return needs


def _fill_in_order(needs: Sequence[int], budget: int) -> list[list[int]]:
    """Pack items into bins in order, and close a bin at the first misfit."""
    bins: list[list[int]] = []
    free = 0
    for index, need in enumerate(needs):
        if not bins or need > free:
            bins.append([])
            free = budget
        bins[-1].append(index)
        free -= need
    return bins


def _fill_with_splits(groups: Sequence[int], seats: int) -> list[list[int]]:
    """Fill every train, so a group may continue on the next ride."""
    rides: list[list[int]] = []
    free = 0
    for index, size in enumerate(groups):
        left = size
        while left:
            if free == 0:
                rides.append([])
                free = seats
            taken = min(left, free)
            rides[-1].append(index)
            left -= taken
            free -= taken
    return rides


def _back_to_back_report(
    coaster: Coaster, groups: Sequence[int], rides: list[list[int]]
) -> Report:
    step = coaster.ride_time + coaster.turnaround_time
    starts = [k * step for k in range(len(rides))]
    return _make_report(coaster, groups, rides, starts, [0] * len(groups))


def _make_report(
    coaster: Coaster,
    groups: Sequence[int],
    rides: list[list[int]],
    starts: list[int],
    arrivals: Sequence[int],
) -> Report:
    waits = [0] * len(groups)
    for ride, start in zip(rides, starts):
        for index in ride:  # a split group keeps the value of its last ride
            waits[index] = start - arrivals[index]
    offered = len(rides) * coaster.rows * coaster.seats_per_row
    return Report(
        rides=tuple(tuple(ride) for ride in rides),
        ride_starts=tuple(starts),
        ride_count=len(rides),
        total_time=starts[-1] + coaster.ride_time if starts else 0,
        seat_utilization=sum(groups) / offered if offered else 0.0,
        wait_times=tuple(waits),
    )
