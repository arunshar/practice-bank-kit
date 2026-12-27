"""Merchant payout scheduler: group transactions into recurring payouts."""

from __future__ import annotations

from collections import defaultdict
from typing import Iterable, Mapping

Transaction = tuple[str, int, int]          # (merchant, day, amount in cents)
Schedule = Mapping[str, int]                # first_payout, interval, hold_days
Payout = tuple[str, int, int]               # (merchant, payout day, total)

_REQUIRED_KEYS = {"first_payout", "interval"}
_ALLOWED_KEYS = _REQUIRED_KEYS | {"hold_days"}


def _check_int(name: str, value: object, low: int | None = None) -> None:
    """Raise ValueError unless value is a real integer that is at least low."""
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if low is not None and value < low:
        raise ValueError(f"{name} must be at least {low}, got {value}")


def _check_transaction(merchant: object, day: object, amount: object) -> None:
    if not isinstance(merchant, str) or not merchant:
        raise ValueError(f"merchant must be a non-empty string, got {merchant!r}")
    _check_int("day", day, 0)
    _check_int("amount", amount)


def _check_schedules(
    schedules: Mapping[str, Schedule],
) -> dict[str, tuple[int, int, int]]:
    """Return merchant -> (first_payout, interval, hold_days) after checks."""
    clean: dict[str, tuple[int, int, int]] = {}
    for merchant, schedule in schedules.items():
        if not isinstance(merchant, str) or not merchant:
            raise ValueError(f"merchant must be a non-empty string, got {merchant!r}")
        keys = set(schedule)
        if not _REQUIRED_KEYS <= keys <= _ALLOWED_KEYS:
            raise ValueError(f"bad schedule keys for {merchant!r}: {list(schedule)}")
        hold_days = schedule.get("hold_days", 0)
        _check_int("first_payout", schedule["first_payout"], 0)
        _check_int("interval", schedule["interval"], 1)
        _check_int("hold_days", hold_days, 0)
        clean[merchant] = (schedule["first_payout"], schedule["interval"], hold_days)
    return clean


def next_payout_day(day: int, first_payout: int, interval: int) -> int:
    """Return the first payout day that is on or after day.

    Payout days are first_payout, first_payout + interval, and so on.
    Raise ValueError when day or first_payout is negative or interval is
    below 1.
    """
    _check_int("day", day, 0)
    _check_int("first_payout", first_payout, 0)
    _check_int("interval", interval, 1)
    if day <= first_payout:
        return first_payout
    # Integer ceiling division. Floats would lose precision on large days.
    steps = -(-(day - first_payout) // interval)
    return first_payout + steps * interval


def batch_payouts(
    transactions: Iterable[Transaction], payout_interval: int
) -> list[tuple[int, int]]:
    """Return (payout_day, total) pairs for all merchants, sorted by day.

    Payouts happen on payout_interval, 2 * payout_interval, and so on. A
    transaction on a payout day joins that payout. Raise ValueError on bad
    input.
    """
    _check_int("payout_interval", payout_interval, 1)
    totals: defaultdict[int, int] = defaultdict(int)
    for merchant, day, amount in transactions:
        _check_transaction(merchant, day, amount)
        totals[next_payout_day(day, payout_interval, payout_interval)] += amount
    return sorted(totals.items())


def merchant_payouts(
    transactions: Iterable[Transaction],
    schedules: Mapping[str, Schedule],
    same_day: bool = True,
) -> list[Payout]:
    """Return (merchant, payout_day, total) tuples, sorted by merchant and day.

    Each schedule has first_payout, interval and an optional hold_days. A
    transaction is eligible hold_days after its day. When same_day is True, it
    joins the first payout on or after the eligible day. When same_day is
    False, it joins the first payout strictly after the eligible day. Raise
    ValueError on bad input or on a merchant without a schedule.
    """
    clean = _check_schedules(schedules)
    totals: defaultdict[tuple[str, int], int] = defaultdict(int)
    for merchant, day, amount in transactions:
        _check_transaction(merchant, day, amount)
        if merchant not in clean:
            raise ValueError(f"no schedule for merchant {merchant!r}")
        first_payout, interval, hold_days = clean[merchant]
        # "Strictly after day d" is the same as "on or after day d + 1".
        earliest = day + hold_days + (0 if same_day else 1)
        totals[merchant, next_payout_day(earliest, first_payout, interval)] += amount
    return [(merchant, day, total) for (merchant, day), total in sorted(totals.items())]


def balances_as_of(
    transactions: Iterable[Transaction],
    schedules: Mapping[str, Schedule],
    day: int,
) -> dict[str, tuple[int, int, int]]:
    """Return merchant -> (paid, pending, held) at the end of the given day.

    Every merchant in schedules is a key. Paid money has a payout day on or
    before day. Held money is not eligible yet. Pending money is eligible and
    waits for a payout. A transaction after day is not counted. Raise
    ValueError on bad input.
    """
    _check_int("day", day, 0)
    clean = _check_schedules(schedules)
    balances = {merchant: [0, 0, 0] for merchant in clean}
    for merchant, transaction_day, amount in transactions:
        _check_transaction(merchant, transaction_day, amount)
        if merchant not in clean:
            raise ValueError(f"no schedule for merchant {merchant!r}")
        if transaction_day > day:
            continue
        first_payout, interval, hold_days = clean[merchant]
        eligible = transaction_day + hold_days
        if eligible > day:
            slot = 2
        elif next_payout_day(eligible, first_payout, interval) > day:
            slot = 1
        else:
            slot = 0
        balances[merchant][slot] += amount
    return {m: (paid, pending, held) for m, (paid, pending, held) in balances.items()}


def payouts_with_minimum(
    transactions: Iterable[Transaction],
    schedules: Mapping[str, Schedule],
    minimum: int,
) -> tuple[list[Payout], dict[str, int]]:
    """Return (payouts, leftover) when a payout needs at least minimum cents.

    A balance below minimum carries over to the merchant's next payout.
    Payouts are sorted by merchant and day. Leftover maps a merchant to its
    final unpaid balance and leaves out zero balances. Raise ValueError on bad
    input or when minimum is below 1.
    """
    _check_int("minimum", minimum, 1)
    payouts: list[Payout] = []
    balance: defaultdict[str, int] = defaultdict(int)
    # A balance changes only on a day that some transaction joins. A balance
    # that was too small stays too small until then, so other days can be
    # skipped safely.
    for merchant, day, total in merchant_payouts(transactions, schedules):
        balance[merchant] += total
        if balance[merchant] >= minimum:
            payouts.append((merchant, day, balance[merchant]))
            balance[merchant] = 0
    return payouts, {m: left for m, left in balance.items() if left != 0}
