"""a074: spread car registrations evenly over the open slots of an office."""

from calendar import monthrange
from datetime import date, datetime, time, timedelta
from typing import Dict, Iterable, List, Sequence

Plan = Dict[datetime, List[str]]


def _check_count(value: int, name: str) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")


def _check_date(value: date, name: str) -> None:
    # datetime is a subclass of date, but it never compares equal to a date.
    # A datetime holiday would therefore be ignored without any error.
    if isinstance(value, datetime) or not isinstance(value, date):
        raise ValueError(f"{name} must be a date without a time")


def _check_fit(n_cars: int, n_slots: int) -> None:
    _check_count(n_cars, "n_cars")
    _check_count(n_slots, "n_slots")
    if n_cars and not n_slots:
        raise ValueError("there are cars but no open slots")


def _check_slots(slots: Sequence[datetime]) -> None:
    if any(a >= b for a, b in zip(slots, slots[1:])):
        raise ValueError("slots must be strictly increasing")


def _add_months(day: date, months: int) -> date:
    """Return the same day number `months` calendar months later.

    When the target month is shorter, return its last day.
    Raise ValueError for a negative or non-integer `months`.
    """
    _check_date(day, "day")
    _check_count(months, "months")
    years, month_index = divmod(day.month - 1 + months, 12)
    year, month = day.year + years, month_index + 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def open_slots(
    start: date,
    end: date,
    holidays: Iterable[date],
    open_hour: int = 10,
    close_hour: int = 16,
) -> List[datetime]:
    """Return the start of every one-hour slot in time order.

    The window includes `start` and excludes `end`. Holidays have no slots.
    The last slot of a day ends at `close_hour`.
    Raise ValueError for bad dates, a reversed window or bad hours.
    """
    _check_date(start, "start")
    _check_date(end, "end")
    if start > end:
        raise ValueError("start must not be after end")
    _check_count(open_hour, "open_hour")
    _check_count(close_hour, "close_hour")
    if not open_hour < close_hour <= 24:
        raise ValueError("hours must satisfy 0 <= open_hour < close_hour <= 24")
    closed = set()
    for holiday in holidays:
        _check_date(holiday, "holiday")
        closed.add(holiday)

    slots: List[datetime] = []
    for offset in range((end - start).days):
        day = start + timedelta(days=offset)
        if day not in closed:
            slots.extend(
                datetime.combine(day, time(hour))
                for hour in range(open_hour, close_hour)
            )
    return slots


def even_loads(n_cars: int, n_slots: int) -> List[int]:
    """Return the number of cars for each slot.

    Loads differ by at most one, and the earliest slots get the larger loads.
    Raise ValueError for bad counts, or for cars without any slot.
    """
    _check_fit(n_cars, n_slots)
    if n_slots == 0:
        return []
    base, extra = divmod(n_cars, n_slots)
    return [base + 1] * extra + [base] * (n_slots - extra)


def schedule(
    cars: Sequence[str], slots: Sequence[datetime], spread: bool = False
) -> Plan:
    """Return a dictionary from every slot to its list of cars.

    Cars keep their waiting order across the slots. The loads are those of
    `even_loads`, or of `spread_loads` when `spread` is true.
    Raise ValueError for repeated cars, slots that are not strictly
    increasing, or cars without any slot.
    """
    if len(set(cars)) != len(cars):
        raise ValueError("cars must be distinct")
    _check_slots(slots)
    make_loads = spread_loads if spread else even_loads
    plan: Plan = {}
    first = 0
    for slot, load in zip(slots, make_loads(len(cars), len(slots))):
        plan[slot] = list(cars[first:first + load])
        first += load
    return plan


def plan_registrations(
    cars: Sequence[str],
    start: date,
    holidays: Iterable[date],
    open_hour: int = 10,
    close_hour: int = 16,
) -> Plan:
    """Return the schedule of `cars` for the six months that begin on `start`.

    Raise ValueError for any input that the helper functions reject.
    """
    end = _add_months(start, 6)
    return schedule(cars, open_slots(start, end, holidays, open_hour, close_hour))


def spread_loads(n_cars: int, n_slots: int) -> List[int]:
    """Return slot loads that also keep the day totals even.

    Loads differ by at most one. For any fixed length, the totals of two runs
    of neighboring slots with that length also differ by at most one.
    The first slot gets a car whenever there is at least one car.
    Raise ValueError for bad counts, or for cars without any slot.
    """
    _check_fit(n_cars, n_slots)
    # The first i slots together hold ceil(i * n_cars / n_slots) cars.
    # -(-a // b) is an exact integer ceiling.
    totals = [-(-i * n_cars // n_slots) for i in range(n_slots + 1)] if n_slots else []
    return [after - before for before, after in zip(totals, totals[1:])]


def top_up_loads(existing: Sequence[int], n_cars: int) -> List[int]:
    """Return the final loads after adding `n_cars` as evenly as possible.

    No load goes down. Among equally loaded slots, the earliest get the
    remaining cars. Raise ValueError for bad counts, or cars without a slot.
    """
    for load in existing:
        _check_count(load, "existing load")
    _check_fit(n_cars, len(existing))
    if not existing:
        return []

    order = sorted(range(len(existing)), key=lambda i: existing[i])
    # Raise the k lowest slots together. Add the next slot to the group only
    # when there are enough cars to bring the whole group up to its load.
    k = 1
    left = n_cars
    level = existing[order[0]]
    while k < len(order):
        step = existing[order[k]] - level
        if step * k > left:
            break
        left -= step * k
        level += step
        k += 1

    rise, extra = divmod(left, k)
    result = list(existing)
    # Sorting the group by index gives the extra cars to the earliest slots.
    for rank, i in enumerate(sorted(order[:k])):
        result[i] = level + rise + (1 if rank < extra else 0)
    return result


def move_closed_slots(plan: Plan, slots: Sequence[datetime]) -> Plan:
    """Return a new plan over `slots` that moves only the cars that must move.

    A car whose slot is still in `slots` stays there. The other cars are added
    as evenly as possible, in their old order. The input plan is not changed.
    Raise ValueError for slots that are not strictly increasing, or for cars
    without any slot.
    """
    _check_slots(slots)
    still_open = set(slots)
    homeless = [
        car for slot in sorted(plan) if slot not in still_open for car in plan[slot]
    ]
    kept = [list(plan.get(slot, [])) for slot in slots]
    targets = top_up_loads([len(group) for group in kept], len(homeless))
    first = 0
    for group, target in zip(kept, targets):
        need = target - len(group)
        group.extend(homeless[first:first + need])
        first += need
    return dict(zip(slots, kept))
