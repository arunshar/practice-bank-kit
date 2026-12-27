"""Account balance manager: totals, overdraft checks and platform cover."""

from __future__ import annotations

from typing import Iterable, NamedTuple

TEXT_HEADER = "timestamp,account_id,amount"

_ASCII_DIGITS = frozenset("0123456789")


class Transaction(NamedTuple):
    """One transaction. A negative amount is a withdrawal, in cents."""

    account_id: str
    amount: int


class TimedTransaction(NamedTuple):
    """One transaction together with the time at which it happened."""

    timestamp: int
    account_id: str
    amount: int


class CheckedResult(NamedTuple):
    """Final balances, and the 0-based positions of rejected transactions."""

    balances: dict[str, int]
    rejected: list[int]


class CoveredResult(NamedTuple):
    """Balances, rejected positions, and the total paid for each helped account."""

    balances: dict[str, int]
    rejected: list[int]
    covered: dict[str, int]


class RepaidResult(NamedTuple):
    """Balances, rejected positions, and the unpaid debt of each account that owes."""

    balances: dict[str, int]
    rejected: list[int]
    owed: dict[str, int]


def _check_id(account_id: object) -> None:
    if not isinstance(account_id, str) or not account_id.strip():
        raise ValueError(f"bad account id: {account_id!r}")


def _check_int(value: object, name: str) -> None:
    # bool is a subclass of int, so it needs its own test.
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer: {value!r}")


def _check_transaction(account_id: object, amount: object) -> None:
    _check_id(account_id)
    _check_int(amount, "amount")


# ----- Step 1 -----


def final_balances(transactions: Iterable[Transaction]) -> dict[str, int]:
    """Return the final balance of every account in the list.

    Nothing is rejected, so a balance may be negative.
    Raise ValueError for a bad account id or amount.
    """
    balances: dict[str, int] = {}
    for account_id, amount in transactions:
        _check_transaction(account_id, amount)
        balances[account_id] = balances.get(account_id, 0) + amount
    return balances


# ----- Step 2 -----


def balances_without_overdraft(transactions: Iterable[Transaction]) -> CheckedResult:
    """Return the balances and the rejected positions.

    A withdrawal that would take its account below 0 is rejected.
    Raise ValueError for a bad account id or amount.
    """
    balances: dict[str, int] = {}
    rejected: list[int] = []
    for position, (account_id, amount) in enumerate(transactions):
        _check_transaction(account_id, amount)
        balance = balances.setdefault(account_id, 0)
        if balance + amount < 0:
            rejected.append(position)
        else:
            balances[account_id] = balance + amount
    return CheckedResult(balances, rejected)


# ----- Step 3 and variant 1 -----


def _run_with_platform(
    transactions: Iterable[Transaction], platform_id: str, repay: bool
) -> tuple[dict[str, int], list[int], dict[str, int]]:
    """Run the platform rules.

    The last item is the total lent per account, less any repayments.
    """
    _check_id(platform_id)
    balances: dict[str, int] = {platform_id: 0}
    rejected: list[int] = []
    lent: dict[str, int] = {}
    for position, (account_id, amount) in enumerate(transactions):
        _check_transaction(account_id, amount)
        balance = balances.setdefault(account_id, 0)

        if repay and amount > 0 and account_id in lent:
            payment = min(amount, lent[account_id])
            balances[platform_id] += payment
            lent[account_id] -= payment
            if lent[account_id] == 0:
                del lent[account_id]
            amount -= payment

        shortfall = -(balance + amount)
        if shortfall <= 0:
            balances[account_id] = balance + amount
        elif account_id != platform_id and shortfall <= balances[platform_id]:
            balances[platform_id] -= shortfall
            balances[account_id] = 0
            lent[account_id] = lent.get(account_id, 0) + shortfall
        else:
            # Nothing has changed yet, so a rejection needs no undo.
            rejected.append(position)
    return balances, rejected, lent


def balances_with_platform(
    transactions: Iterable[Transaction], platform_id: str
) -> CoveredResult:
    """Return the balances, the rejected positions and the amounts covered.

    The platform account pays the shortfall of a withdrawal when it can.
    Otherwise the withdrawal is rejected. Later deposits pay nothing back.
    Raise ValueError for a bad account id, platform id or amount.
    """
    return CoveredResult(*_run_with_platform(transactions, platform_id, repay=False))


def balances_with_repayment(
    transactions: Iterable[Transaction], platform_id: str
) -> RepaidResult:
    """Return the balances, the rejected positions and the unpaid debts.

    The rules match balances_with_platform, but a deposit first pays what its
    account owes the platform. Accounts that owe nothing are not in owed.
    Raise ValueError for a bad account id, platform id or amount.
    """
    return RepaidResult(*_run_with_platform(transactions, platform_id, repay=True))


# ----- Variant 2 -----


def minimum_reserve(transactions: Iterable[Transaction], platform_id: str) -> int:
    """Return the smallest starting platform balance that avoids every rejection.

    The rules are those of balances_with_platform, without payback.
    Raise ValueError for a bad account id, platform id or amount.
    """
    _check_id(platform_id)
    balances: dict[str, int] = {}
    platform = 0  # Change in the platform balance if everything is accepted.
    lowest = 0
    for account_id, amount in transactions:
        _check_transaction(account_id, amount)
        if account_id == platform_id:
            platform += amount
        else:
            after = balances.get(account_id, 0) + amount
            platform += min(after, 0)
            balances[account_id] = max(after, 0)
        lowest = min(lowest, platform)
    return -lowest


# ----- Variant 3 -----


def order_by_time(rows: Iterable[TimedTransaction]) -> list[Transaction]:
    """Return the transactions by increasing timestamp.

    Rows with equal timestamps keep their input order.
    Raise ValueError for a bad timestamp, account id or amount.
    """
    checked: list[TimedTransaction] = []
    for timestamp, account_id, amount in rows:
        _check_int(timestamp, "timestamp")
        if timestamp < 0:
            raise ValueError(f"timestamp must not be negative: {timestamp}")
        _check_transaction(account_id, amount)
        checked.append(TimedTransaction(timestamp, account_id, amount))
    # The key is the timestamp alone. Python's sort is stable, so ties keep
    # their order. Sorting whole tuples would reorder ties by account id.
    checked.sort(key=lambda row: row.timestamp)
    return [Transaction(row.account_id, row.amount) for row in checked]


def _parse_int(cell: str, allow_minus: bool) -> int:
    digits = cell[1:] if allow_minus and cell.startswith("-") else cell
    if not digits or not set(digits) <= _ASCII_DIGITS:
        raise ValueError(f"bad number: {cell!r}")
    return int(cell)


def parse_timed_transactions(text: str) -> list[TimedTransaction]:
    """Return one row for each data line of the text, in text order.

    The first line that is not blank must be TEXT_HEADER.
    Raise ValueError for a missing header or a bad line.
    """
    lines = [line for line in text.split("\n") if line.strip()]
    if not lines or [c.strip() for c in lines[0].split(",")] != TEXT_HEADER.split(","):
        raise ValueError("missing or wrong header")
    rows: list[TimedTransaction] = []
    for line in lines[1:]:
        cells = [cell.strip() for cell in line.split(",")]
        if len(cells) != 3:
            raise ValueError(f"expected 3 cells: {line!r}")
        timestamp, account_id, amount = cells
        _check_id(account_id)
        rows.append(
            TimedTransaction(
                _parse_int(timestamp, allow_minus=False),
                account_id,
                _parse_int(amount, allow_minus=True),
            )
        )
    return rows
