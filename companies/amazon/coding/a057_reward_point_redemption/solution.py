"""a057: cover a dollar target with the fewest reward points."""

import re
from collections import deque
from decimal import Decimal
from fractions import Fraction
from math import ceil, gcd, lcm
from typing import NamedTuple, Optional, Sequence, Union

Amount = Union[int, str, Decimal, Fraction]

# Only the ten ASCII digits count, with an optional fraction part.
_PLAIN_DECIMAL = re.compile(r"[0-9]+(\.[0-9]+)?")


class RewardProgram(NamedTuple):
    """One reward program: its name, its whole-point balance and its dollars per point."""

    name: str
    balance: int
    dollars_per_point: Amount


def redeem_points(
    target: Amount, programs: Sequence[RewardProgram]
) -> Optional[dict[str, int]]:
    """Return points to spend per program, worth at least target, with the fewest total points.

    The dict has one entry per program, and unused programs map to 0.
    Return None when all balances together are worth less than target.
    Raise ValueError for invalid input.
    """
    goal, rates = _validate(target, programs)
    plan = {program.name: 0 for program in programs}
    remaining = goal

    # Most valuable points first. The sort is stable, so equal rates keep input order.
    order = sorted(range(len(programs)), key=lambda i: rates[i], reverse=True)
    for i in order:
        if remaining <= 0:
            break
        needed = ceil(remaining / rates[i])  # exact, because both are Fractions
        spent = min(needed, programs[i].balance)
        plan[programs[i].name] = spent
        remaining -= spent * rates[i]

    return plan if remaining <= 0 else None


def redeem_points_exactly(
    target: Amount, programs: Sequence[RewardProgram]
) -> Optional[dict[str, int]]:
    """Return points to spend per program, worth exactly target, with the fewest total points.

    The dict has one entry per program, and unused programs map to 0.
    Return None when no choice of whole points is worth exactly target.
    Raise ValueError for invalid input.
    """
    goal, rates = _validate(target, programs)
    plan = {program.name: 0 for program in programs}
    if goal == 0:
        return plan
    if sum(p.balance * rate for p, rate in zip(programs, rates)) < goal:
        return None

    # Turn every amount into an integer number of one shared money unit.
    scale = lcm(goal.denominator, *(rate.denominator for rate in rates))
    goal_units = int(goal * scale)
    rate_units = [int(rate * scale) for rate in rates]
    # Every reachable sum is a multiple of the gcd, so use the gcd as the unit.
    unit = gcd(*rate_units)
    if goal_units % unit:
        return None
    goal_units //= unit
    rate_units = [value // unit for value in rate_units]

    # best[v] is the fewest points worth exactly v units, using the programs seen so far.
    unreachable = goal_units + 1  # a real answer never needs more than goal_units points
    best = [0] + [unreachable] * goal_units
    choices: list[list[int]] = []
    for program, value in zip(programs, rate_units):
        best, taken = _add_program(best, value, program.balance, unreachable)
        choices.append(taken)

    if best[goal_units] == unreachable:
        return None

    # Walk back through the programs to recover how many points each one gave.
    amount = goal_units
    for i in range(len(programs) - 1, -1, -1):
        spent = choices[i][amount]
        plan[programs[i].name] = spent
        amount -= spent * rate_units[i]
    return plan


def _add_program(
    best: list[int], value: int, balance: int, unreachable: int
) -> tuple[list[int], list[int]]:
    """Allow 0 to balance points worth value units each, and record the points taken."""
    size = len(best)
    updated = [unreachable] * size
    taken = [0] * size
    # Amounts that differ by a multiple of value form one independent chain.
    for start in range(min(value, size)):
        # The window holds (step, key), with keys increasing from left to right.
        window: deque[tuple[int, int]] = deque()
        for step, amount in enumerate(range(start, size, value)):
            if best[amount] != unreachable:
                key = best[amount] - step
                while window and window[-1][1] > key:
                    window.pop()
                window.append((step, key))
            # Going from an older step to this one spends (step - older) points.
            while window and step - window[0][0] > balance:
                window.popleft()
            if window:
                older, key = window[0]
                updated[amount] = key + step
                taken[amount] = step - older
    return updated, taken


def _validate(
    target: Amount, programs: Sequence[RewardProgram]
) -> tuple[Fraction, list[Fraction]]:
    """Check the input, and return the target and the rates as exact fractions."""
    goal = _to_fraction(target, "target")
    if goal < 0:
        raise ValueError("target must not be negative")
    rates = []
    names = set()
    for name, balance, dollars_per_point in programs:
        if not isinstance(name, str) or not name:
            raise ValueError("a program name must be a non-empty string")
        if name in names:
            raise ValueError(f"duplicate program name: {name!r}")
        names.add(name)
        if isinstance(balance, bool) or not isinstance(balance, int) or balance < 0:
            raise ValueError(f"balance of {name!r} must be a non-negative integer")
        rate = _to_fraction(dollars_per_point, f"rate of {name!r}")
        if rate <= 0:
            raise ValueError(f"rate of {name!r} must be positive")
        rates.append(rate)
    return goal, rates


def _to_fraction(amount: Amount, label: str) -> Fraction:
    """Convert one amount without any rounding. Floats are rejected on purpose."""
    if isinstance(amount, str):
        if not _PLAIN_DECIMAL.fullmatch(amount):
            raise ValueError(f"{label} must be a plain decimal such as '0.012'")
        return Fraction(amount)
    if isinstance(amount, Decimal):
        if not amount.is_finite():
            raise ValueError(f"{label} must be finite")
        return Fraction(amount)
    if isinstance(amount, (int, Fraction)) and not isinstance(amount, bool):
        return Fraction(amount)
    raise ValueError(f"{label} must be an int, a decimal string, a Decimal or a Fraction")
