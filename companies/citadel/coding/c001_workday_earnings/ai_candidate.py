"""Maximum pay for a work schedule after turning at most k days off into workdays.

The pay of a schedule is workdays * wage + (workdays - blocks) * bonus, where a block is
a maximal run of consecutive workdays. Filling the days off between two blocks merges
them, so the solution spends its changes on those gaps and then extends a block.
Everything here runs in O(n log n), except the varied-wage version, which is O(n * k).
"""
from __future__ import annotations

import sys
from typing import Sequence


def _validate(schedule: str, k: int, *amounts: int) -> None:
    """Raise ValueError if the schedule, k or any money amount is illegal."""
    if not schedule:
        raise ValueError("schedule must not be empty")
    if any(mark not in ("0", "1") for mark in schedule):
        raise ValueError("schedule must contain only 0 and 1")
    if k < 0 or k > len(schedule):
        raise ValueError("k must be in the range 0..n")
    if any(amount < 0 for amount in amounts):
        raise ValueError("wage and bonus must not be negative")


def _find_gaps(schedule: str) -> list[tuple[int, int]]:
    """Return (start, length) for every run of days off between two workdays."""
    workdays = [day for day, mark in enumerate(schedule) if mark == "1"]
    return [
        (left + 1, right - left - 1)
        for left, right in zip(workdays, workdays[1:])
        if right - left > 1
    ]


def max_earnings(schedule: str, k: int, wage: int, bonus: int) -> int:
    """Return the largest total pay after changing at most k days off into workdays."""
    _validate(schedule, k, wage, bonus)
    worked = schedule.count("1")
    budget = min(k, len(schedule) - worked)
    total_workdays = worked + budget
    if total_workdays == 0:
        return 0
    if worked == 0:
        return total_workdays * wage + (total_workdays - 1) * bonus

    gaps = _find_gaps(schedule)
    blocks = len(gaps) + 1
    for _, length in gaps:
        if length <= budget:
            budget -= length
            blocks -= 1
    return total_workdays * wage + (total_workdays - blocks) * bonus


def solve(text: str) -> int:
    """Parse one test case in either input layout and return the largest pay."""
    tokens = text.split()
    if len(tokens) != 5:
        raise ValueError("expected n, k, wage, bonus and the schedule")
    *numbers, schedule = tokens
    if not all(token.isascii() and token.isdigit() for token in numbers):
        raise ValueError("n, k, wage and bonus must be non-negative integers")
    n, k, wage, bonus = map(int, numbers)
    if n != len(schedule):
        raise ValueError("n must equal the schedule length")
    return max_earnings(schedule, k, wage, bonus)


def _next_day_to_extend(days: list[str]) -> int:
    """Return the first day off that touches a workday."""
    last = len(days) - 1
    for day, mark in enumerate(days):
        if mark == "0":
            if day > 0 and days[day - 1] == "1":
                return day
            if day < last and days[day + 1] == "1":
                return day
    raise ValueError("no day off touches a workday")


def best_schedule(schedule: str, k: int) -> str:
    """Return one schedule that reaches the largest pay with at most k changes."""
    _validate(schedule, k)
    n = len(schedule)
    budget = min(k, schedule.count("0"))
    if "1" not in schedule:
        return "1" * budget + "0" * (n - budget)

    days = list(schedule)
    for start, length in sorted(_find_gaps(schedule), key=lambda gap: gap[1]):
        if length > budget:
            break
        for day in range(start, start + length):
            days[day] = "1"
        budget -= length

    while budget > 0:
        days[_next_day_to_extend(days)] = "1"
        budget -= 1
    return "".join(days)


def earnings_for_every_k(schedule: str, wage: int, bonus: int) -> list[int]:
    """Return the largest pay for each k from 0 to n."""
    _validate(schedule, 0, wage, bonus)
    n = len(schedule)
    worked = schedule.count("1")
    if worked == 0:
        return [0] + [k * wage + (k - 1) * bonus for k in range(1, n + 1)]

    lengths = sorted(length for _, length in _find_gaps(schedule))
    blocks = len(lengths) + 1
    filled = 0
    used = 0
    answers: list[int] = []
    for k in range(n + 1):
        while filled < len(lengths) and used + lengths[filled] <= k:
            used += lengths[filled]
            filled += 1
        total_workdays = min(worked + k, n)
        answers.append(total_workdays * wage + (total_workdays - blocks + filled) * bonus)
    return answers


def max_earnings_varied_wages(schedule: str, k: int, wages: Sequence[int], bonus: int) -> int:
    """Return the largest total pay when day i pays wages[i] if it is worked.

    rest[j] and work[j] hold the best pay with at most j changes when the latest day is
    a day off or a workday.
    """
    _validate(schedule, k, bonus, *wages)
    if len(wages) != len(schedule):
        raise ValueError("wages must have one entry per day")

    limit = min(k, schedule.count("0"))
    impossible = float("-inf")
    rest: list[float] = [0] * (limit + 1)
    work: list[float] = [0] * (limit + 1)
    for mark, wage in zip(schedule, wages):
        new_rest: list[float] = [impossible] * (limit + 1)
        new_work: list[float] = [impossible] * (limit + 1)
        for j in range(limit + 1):
            if mark == "1":
                new_work[j] = max(rest[j], work[j] + bonus) + wage
            else:
                new_rest[j] = max(rest[j], work[j])
                if j > 0:
                    new_work[j] = max(rest[j - 1], work[j - 1] + bonus) + wage
        rest, work = new_rest, new_work
    return int(max(rest[limit], work[limit]))


if __name__ == "__main__":
    print(solve(sys.stdin.read()))
