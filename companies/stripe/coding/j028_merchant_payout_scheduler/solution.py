"""Merchant payout scheduler: group transactions into recurring payouts."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable, Mapping

Transaction = Mapping[str, Any]             # id, amount (cents), day, and merchant from Part 2 on
Merchant = Mapping[str, Any]                # name, first_payout, payout_interval, optional hold_days
DayPayout = tuple[int, str, list[str]]      # (payout day, dollars, transaction ids)
Payout = tuple[int, str, str, list[str]]    # (payout day, merchant name, dollars, transaction ids)

BOUNDARIES = ("after", "hold_end", "same_day")

_REQUIRED_KEYS = {"name", "first_payout", "payout_interval"}
_ALLOWED_KEYS = _REQUIRED_KEYS | {"hold_days"}


def _check_int(name: str, value: object, low: int | None = None) -> None:
    """Raise ValueError unless value is a real integer that is at least low."""
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if low is not None and value < low:
        raise ValueError(f"{name} must be at least {low}, got {value}")


def _check_text(name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")


def _read_transactions(transactions: Iterable[Transaction], with_merchant: bool):
    """Yield (id, amount, day, merchant) for each checked row."""
    seen: set[str] = set()
    for row in transactions:
        needed = ("id", "amount", "day") + (("merchant",) if with_merchant else ())
        missing = [key for key in needed if key not in row]
        if missing:
            raise ValueError(f"transaction without {missing}: {row!r}")
        _check_text("id", row["id"])
        _check_int("amount", row["amount"])
        _check_int("day", row["day"], 0)
        if with_merchant:
            _check_text("merchant", row["merchant"])
        if row["id"] in seen:
            raise ValueError(f"repeated transaction id {row['id']!r}")
        seen.add(row["id"])
        yield row["id"], row["amount"], row["day"], row["merchant"] if with_merchant else ""


def _read_merchants(merchants: Iterable[Merchant]) -> dict[str, tuple[int, int, int]]:
    """Return name -> (first_payout, payout_interval, hold_days) after checks."""
    clean: dict[str, tuple[int, int, int]] = {}
    for row in merchants:
        if not _REQUIRED_KEYS <= set(row) <= _ALLOWED_KEYS:
            raise ValueError(f"bad merchant fields: {list(row)}")
        _check_text("name", row["name"])
        hold_days = row.get("hold_days", 0)
        _check_int("first_payout", row["first_payout"], 0)
        _check_int("payout_interval", row["payout_interval"], 1)
        _check_int("hold_days", hold_days, 0)
        if row["name"] in clean:
            raise ValueError(f"repeated merchant {row['name']!r}")
        clean[row["name"]] = (row["first_payout"], row["payout_interval"], hold_days)
    return clean


def format_dollars(cents: int) -> str:
    """Return an amount in cents as dollars with two decimals, such as "12.05".

    Raise ValueError when cents is not an integer.
    """
    _check_int("cents", cents)
    sign = "-" if cents < 0 else ""
    dollars, rest = divmod(abs(cents), 100)
    return f"{sign}{dollars}.{rest:02d}"


def _first_after(day: int, first_payout: int, interval: int) -> int:
    """The first payout day that is strictly after day. Here day may be -1."""
    if day < first_payout:
        return first_payout
    return first_payout + ((day - first_payout) // interval + 1) * interval


def next_payout_day(day: int, first_payout: int, interval: int) -> int:
    """Return the first payout day that is strictly after day.

    Payout days are first_payout, first_payout + interval, and so on.
    Raise ValueError when day or first_payout is negative or interval is
    below 1.
    """
    _check_int("day", day, 0)
    _check_int("first_payout", first_payout, 0)
    _check_int("interval", interval, 1)
    return _first_after(day, first_payout, interval)


def batch_payouts(
    transactions: Iterable[Transaction], payout_interval: int
) -> list[DayPayout]:
    """Return (payout_day, dollars, transaction ids) tuples, sorted by day.

    Payouts happen on payout_interval, 2 * payout_interval, and so on. A
    transaction on a payout day joins the next one. Raise ValueError on bad
    input.
    """
    _check_int("payout_interval", payout_interval, 1)
    totals: defaultdict[int, int] = defaultdict(int)
    ids: defaultdict[int, list[str]] = defaultdict(list)
    for tid, amount, day, _ in _read_transactions(transactions, with_merchant=False):
        payout_day = _first_after(day, payout_interval, payout_interval)
        totals[payout_day] += amount
        ids[payout_day].append(tid)
    return [(day, format_dollars(totals[day]), ids[day]) for day in sorted(totals)]


def _last_blocked_day(day: int, hold_days: int, boundary: str) -> int:
    """The last day on which this transaction cannot be paid out."""
    if boundary == "after":
        return day + hold_days
    if boundary == "hold_end":
        return max(day, day + hold_days - 1)
    return day + hold_days - 1


def _group(
    transactions: Iterable[Transaction],
    merchants: Iterable[Merchant],
    boundary: str,
) -> list[tuple[int, str, int, list[str]]]:
    """Return (payout day, merchant, cents, ids), sorted by day and then by name."""
    if boundary not in BOUNDARIES:
        raise ValueError(f"boundary must be one of {BOUNDARIES}, got {boundary!r}")
    clean = _read_merchants(merchants)
    totals: defaultdict[tuple[int, str], int] = defaultdict(int)
    ids: defaultdict[tuple[int, str], list[str]] = defaultdict(list)
    for tid, amount, day, merchant in _read_transactions(transactions, with_merchant=True):
        if merchant not in clean:
            raise ValueError(f"no schedule for merchant {merchant!r}")
        first_payout, interval, hold_days = clean[merchant]
        blocked = _last_blocked_day(day, hold_days, boundary)
        key = (_first_after(blocked, first_payout, interval), merchant)
        totals[key] += amount
        ids[key].append(tid)
    return [(*key, totals[key], ids[key]) for key in sorted(totals)]


def merchant_payouts(
    transactions: Iterable[Transaction],
    merchants: Iterable[Merchant],
    boundary: str = "after",
) -> list[Payout]:
    """Return (payout_day, merchant, dollars, transaction ids) tuples, sorted by day.

    Two merchants on the same day are sorted by name. The boundary says which
    payout day is early enough for a transaction on day d with hold h:

    "after"     a payout day later than d + h
    "hold_end"  a payout day later than d and not before d + h
    "same_day"  a payout day not before d + h

    Raise ValueError on bad input or on a merchant that is not listed.
    """
    return [(day, name, format_dollars(cents), ids)
            for day, name, cents, ids in _group(transactions, merchants, boundary)]


def balances_as_of(
    transactions: Iterable[Transaction],
    merchants: Iterable[Merchant],
    day: int,
) -> dict[str, tuple[int, int, int]]:
    """Return merchant -> (paid, pending, held) in cents at the end of day.

    Every listed merchant is a key. Paid money has a payout day on or before
    day. Held money is less than hold_days days old. Pending money has passed
    its hold and waits for a payout. A transaction after day is not counted.
    Raise ValueError on bad input.
    """
    _check_int("day", day, 0)
    clean = _read_merchants(merchants)
    balances = {name: [0, 0, 0] for name in clean}
    for _, amount, start, merchant in _read_transactions(transactions, with_merchant=True):
        if merchant not in clean:
            raise ValueError(f"no schedule for merchant {merchant!r}")
        if start > day:
            continue
        first_payout, interval, hold_days = clean[merchant]
        if start + hold_days > day:
            slot = 2
        elif _first_after(start + hold_days, first_payout, interval) > day:
            slot = 1
        else:
            slot = 0
        balances[merchant][slot] += amount
    return {name: (paid, pending, held) for name, (paid, pending, held) in balances.items()}


def payouts_with_minimum(
    transactions: Iterable[Transaction],
    merchants: Iterable[Merchant],
    minimum: int,
) -> tuple[list[Payout], dict[str, int]]:
    """Return (payouts, leftover) when a payout needs at least minimum cents.

    A balance below minimum carries over to the merchant's next payout with
    its transaction ids. Payouts look as in merchant_payouts. Leftover maps a
    merchant to its final unpaid cents and leaves out zero balances. Raise
    ValueError on bad input or when minimum is below 1.
    """
    _check_int("minimum", minimum, 1)
    payouts: list[Payout] = []
    balance: defaultdict[str, int] = defaultdict(int)
    waiting: defaultdict[str, list[str]] = defaultdict(list)
    # A balance changes only on a day that some transaction joins. A balance
    # that was too small stays too small until then, so other days can be
    # skipped safely.
    for day, name, cents, ids in _group(transactions, merchants, "after"):
        balance[name] += cents
        waiting[name].extend(ids)
        if balance[name] >= minimum:
            payouts.append((day, name, format_dollars(balance[name]), waiting.pop(name)))
            balance[name] = 0
    return payouts, {name: left for name, left in balance.items() if left != 0}
