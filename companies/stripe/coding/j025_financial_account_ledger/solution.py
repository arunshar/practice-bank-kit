"""Financial account ledger with settlement days, cutoffs and ACH limits."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Iterable

WIRE = "WIRE"
ACH = "ACH"
STABLECOIN = "STABLECOIN"
FAILURE = "FAILURE"

WIRE_CUTOFF_HOUR = 17
ACH_CUTOFF_HOUR = 20
ACH_DAILY_LIMIT = 5_000_000
ACH_WEEKLY_LIMIT = 10_000_000

_CUTOFF_HOUR = {WIRE: WIRE_CUTOFF_HOUR, ACH: ACH_CUTOFF_HOUR}
_METHODS = (WIRE, ACH, STABLECOIN)
_ASCII_DIGITS = frozenset("0123456789")
_ASCII_UPPER = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def effective_day(day: int, hour: int, method: str) -> int:
    """Return the day on which a request made at (day, hour) counts as submitted.

    Raise ValueError for a day below 1, an hour outside 0 to 23, or an
    unknown method.
    """
    _check_time(day, hour)
    if method not in _METHODS:
        raise ValueError(f"unknown method: {method!r}")
    if method == STABLECOIN:
        return day
    if _is_weekend(day) or hour >= _CUTOFF_HOUR[method]:
        return _next_business_day(day)
    return day


def settlement_day(day: int, hour: int, method: str) -> int:
    """Return the day on which money requested at (day, hour) settles.

    Raise ValueError for a day below 1, an hour outside 0 to 23, or an
    unknown method.
    """
    submitted = effective_day(day, hour, method)
    return _next_business_day(submitted) if method == ACH else submitted


def process_ledger(commands: Iterable[str], enforce_limits: bool = True) -> str:
    """Run the commands in order and return the BALANCE results, joined by commas.

    With enforce_limits=False the ACH limits of Part 4 do not apply, which
    gives the rules of Parts 1 to 3. Return "" when there is no BALANCE.
    Raise ValueError for a malformed command, for a timestamp earlier than the
    one before it, and for an INIT after a timestamped command.
    """
    accounts: dict[str, _Account] = {}
    results: list[str] = []
    last_time: tuple[int, int] | None = None

    for command in commands:
        parts = command.split()
        kind = parts[0] if parts else ""

        if kind == "INIT" and len(parts) in (3, 4):
            if last_time is not None:
                raise ValueError(f"INIT after a timestamped command: {command!r}")
            if len(parts) == 4:
                _check_currency(parts[2])
            balance = _parse_whole(parts[-1])
            # Only the first INIT of an account counts.
            accounts.setdefault(parts[1], _Account(balance))
            continue

        if not (kind == "FUND" and len(parts) == 5
                or kind == "BALANCE" and len(parts) == 3):
            raise ValueError(f"malformed command: {command!r}")

        now = _parse_time(parts[1])
        if last_time is not None and now < last_time:
            raise ValueError(f"timestamp goes backwards: {command!r}")
        last_time = now
        account = accounts.get(parts[2])

        if kind == "BALANCE":
            results.append(FAILURE if account is None
                           else str(account.balance_on(now[0])))
            continue

        method, amount = parts[3], _parse_whole(parts[4])
        if amount == 0:
            raise ValueError(f"amount must be positive: {command!r}")
        submitted = effective_day(*now, method)  # also checks the method
        if account is None:
            continue
        if method == ACH and enforce_limits and not account.take_quota(submitted, amount):
            continue
        account.pending[method].append((settlement_day(*now, method), amount))

    return ",".join(results)


@dataclass
class _Account:
    """Settled money, waiting money, and ACH use in the current day and week."""

    settled: int
    # One queue per method. Settlement days never decrease inside a queue,
    # because requests arrive in time order and share the same method.
    pending: dict[str, deque[tuple[int, int]]] = field(
        default_factory=lambda: {method: deque() for method in _METHODS})
    quota_day: int = 0
    quota_week: int = -1
    used_in_day: int = 0
    used_in_week: int = 0

    def balance_on(self, day: int) -> int:
        """Move everything due by this day into settled, then return settled."""
        for queue in self.pending.values():
            while queue and queue[0][0] <= day:
                self.settled += queue.popleft()[1]
        return self.settled

    def take_quota(self, day: int, amount: int) -> bool:
        """Use ACH quota on an effective day, or return False and use none.

        Effective ACH days never decrease, so only the latest day and the
        latest week are needed.
        """
        week = (day - 1) // 7
        in_day = self.used_in_day if day == self.quota_day else 0
        in_week = self.used_in_week if week == self.quota_week else 0
        # Check both limits before changing either counter.
        if in_day + amount > ACH_DAILY_LIMIT or in_week + amount > ACH_WEEKLY_LIMIT:
            return False
        self.quota_day, self.used_in_day = day, in_day + amount
        self.quota_week, self.used_in_week = week, in_week + amount
        return True


def _is_weekend(day: int) -> bool:
    return day % 7 in (6, 0)


def _next_business_day(day: int) -> int:
    """Return the first weekday strictly after this day."""
    day += 1
    while _is_weekend(day):
        day += 1
    return day


def _check_time(day: int, hour: int) -> None:
    if day < 1:
        raise ValueError(f"day must be at least 1: {day}")
    if not 0 <= hour <= 23:
        raise ValueError(f"hour must be 0 to 23: {hour}")


def _parse_whole(text: str) -> int:
    """Parse a non-negative whole number written in ASCII digits only."""
    if not text or not set(text) <= _ASCII_DIGITS:
        raise ValueError(f"not a whole number: {text!r}")
    return int(text)


def _parse_time(text: str) -> tuple[int, int]:
    """Parse "day" or "day,hour". A missing hour is 0."""
    day_text, comma, hour_text = text.partition(",")
    day = _parse_whole(day_text)
    hour = _parse_whole(hour_text) if comma else 0
    _check_time(day, hour)
    return day, hour


def _check_currency(text: str) -> None:
    if len(text) != 3 or not set(text) <= _ASCII_UPPER:
        raise ValueError(f"not a currency code: {text!r}")
