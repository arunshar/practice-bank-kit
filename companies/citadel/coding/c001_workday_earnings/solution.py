"""c001: Best pay after changing at most k days off into workdays."""
from __future__ import annotations

import sys
from typing import Sequence

DAY_OFF = "0"
WORKDAY = "1"


def _check_inputs(schedule: str, k: int, bonus: int) -> None:
    """Raise ValueError unless the schedule, k and the bonus are legal."""
    if not schedule:
        raise ValueError("schedule must hold at least one day")
    if not set(schedule) <= {DAY_OFF, WORKDAY}:
        raise ValueError("schedule may hold only the characters 0 and 1")
    if not 0 <= k <= len(schedule):
        raise ValueError("k must be between 0 and the number of days")
    if bonus < 0:
        raise ValueError("bonus must not be negative")


def _inner_gaps(schedule: str) -> list[tuple[int, int]]:
    """Return (length, start) for each run of days off with a workday on both sides."""
    gaps: list[tuple[int, int]] = []
    previous_workday = -1  # -1 means that no workday has been seen yet
    for day, mark in enumerate(schedule):
        if mark == WORKDAY:
            length = day - previous_workday - 1
            if previous_workday >= 0 and length > 0:
                gaps.append((length, previous_workday + 1))
            previous_workday = day
    return gaps


def max_earnings(schedule: str, k: int, wage: int, bonus: int) -> int:
    """Return the largest total pay after changing at most k days off into workdays.

    A workday pays wage, and it also pays bonus when the day before it is a workday.
    Raise ValueError when the schedule is empty or holds a character other than 0 and 1,
    when k is outside 0..len(schedule), or when wage or bonus is negative.
    """
    _check_inputs(schedule, k, bonus)
    if wage < 0:
        raise ValueError("wage must not be negative")

    ones = schedule.count(WORKDAY)
    changes = min(k, len(schedule) - ones)
    workdays = ones + changes
    if workdays == 0:
        return 0

    # Every workday earns a bonus except the first day of each work block.
    if ones == 0:
        blocks = 1  # Put all new workdays side by side.
    else:
        gaps = sorted(length for length, _ in _inner_gaps(schedule))
        blocks = len(gaps) + 1
        budget = changes
        for length in gaps:
            if length > budget:
                break
            budget -= length
            blocks -= 1  # A filled gap joins two blocks.
        # Leftover changes extend an existing block, so they add no block.
    return workdays * wage + (workdays - blocks) * bonus


def solve(text: str) -> int:
    """Return the largest total pay for one test case given as text.

    The text holds n, k, the wage, the bonus and the schedule, in that order. Any
    whitespace may separate them, so both reported layouts are legal. Raise ValueError
    when there are not exactly five fields, when one of the four numbers has a character
    other than the ASCII digits 0 to 9, when n differs from the length of the schedule,
    or when max_earnings would reject the values.
    """
    fields = text.split()
    if len(fields) != 5:
        raise ValueError("expected five fields: n, k, wage, bonus, schedule")
    for field in fields[:4]:
        if not set(field) <= set("0123456789"):
            raise ValueError(f"not a non-negative whole number: {field!r}")
    n, k, wage, bonus = (int(field) for field in fields[:4])
    schedule = fields[4]
    if n != len(schedule):
        raise ValueError("n does not match the length of the schedule")
    return max_earnings(schedule, k, wage, bonus)


def best_schedule(schedule: str, k: int) -> str:
    """Return a changed schedule that reaches the largest total pay.

    The result has the same length, keeps every workday, and changes at most k days off.
    It must reach the largest pay for every non-negative wage and bonus. Any such
    schedule is accepted. Raise ValueError under the same rules as max_earnings.
    """
    _check_inputs(schedule, k, 0)
    days = list(schedule)
    budget = min(k, days.count(DAY_OFF))
    if WORKDAY not in days:
        return WORKDAY * budget + DAY_OFF * (len(days) - budget)

    for length, start in sorted(_inner_gaps(schedule)):
        if length > budget:
            break
        days[start:start + length] = WORKDAY * length
        budget -= length

    # Grow blocks to the right, then grow the first block to the left.
    for day in range(1, len(days)):
        if budget and days[day] == DAY_OFF and days[day - 1] == WORKDAY:
            days[day] = WORKDAY
            budget -= 1
    for day in range(len(days) - 2, -1, -1):
        if budget and days[day] == DAY_OFF and days[day + 1] == WORKDAY:
            days[day] = WORKDAY
            budget -= 1
    return "".join(days)


def earnings_for_every_k(schedule: str, wage: int, bonus: int) -> list[int]:
    """Return a list whose entry k is the largest total pay with at most k changes.

    The list covers k = 0, 1, ..., len(schedule), so it has len(schedule) + 1 entries.
    Raise ValueError under the same rules as max_earnings.
    """
    _check_inputs(schedule, 0, bonus)
    if wage < 0:
        raise ValueError("wage must not be negative")

    ones = schedule.count(WORKDAY)
    zeros = len(schedule) - ones
    gaps = sorted(length for length, _ in _inner_gaps(schedule))
    blocks = len(gaps) + 1
    joined = 0  # how many of the shortest gaps are filled
    spent = 0  # how many changes those gaps used
    answers: list[int] = []
    for k in range(len(schedule) + 1):
        workdays = ones + min(k, zeros)
        while joined < len(gaps) and spent + gaps[joined] <= k:
            spent += gaps[joined]
            joined += 1
        pairs = workdays - (blocks - joined) if workdays else 0
        answers.append(workdays * wage + pairs * bonus)
    return answers


def max_earnings_varied_wages(schedule: str, k: int, wages: Sequence[int], bonus: int) -> int:
    """Return the largest total pay when day i pays wages[i] if it is worked.

    The bonus is still the same for every workday that follows a workday. Raise
    ValueError when wages does not have one entry per day or holds a negative number,
    and otherwise under the same rules as max_earnings.
    """
    _check_inputs(schedule, k, bonus)
    if len(wages) != len(schedule):
        raise ValueError("wages must have one entry per day")
    if any(wage < 0 for wage in wages):
        raise ValueError("wages must not be negative")

    changes = min(k, schedule.count(DAY_OFF))
    unreachable = float("-inf")
    # off[j] and on[j] hold the best pay so far with at most j changes, when the
    # latest day is a day off or a workday. "Off" also describes the time before day 0.
    off: list[float] = [0] * (changes + 1)
    on: list[float] = [unreachable] * (changes + 1)
    for mark, wage in zip(schedule, wages):
        worked = [max(rest, work + bonus) + wage for rest, work in zip(off, on)]
        if mark == WORKDAY:
            off = [unreachable] * (changes + 1)
            on = worked
        else:
            off = [max(rest, work) for rest, work in zip(off, on)]
            on = [unreachable] + worked[:-1]  # A new workday uses one change.
    return int(max(off[changes], on[changes]))


if __name__ == "__main__":
    print(solve(sys.stdin.read()))
