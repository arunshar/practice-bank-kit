"""Account balance manager: totals, overdraft checks and platform cover."""

from __future__ import annotations

from typing import Iterable, NamedTuple, TypedDict

TEXT_HEADER = "timestamp,account_id,amount"

_ASCII_DIGITS = frozenset("0123456789")


class Transaction(TypedDict):
    """One transaction. A negative amount is a withdrawal, in cents."""

    account_id: str
    amount: int


class TimedTransaction(Transaction):
    """One transaction together with the time at which it happened."""

    timestamp: int


class LimitedResult(NamedTuple):
    """Balances, rejected transactions, and the total paid for each helped account."""

    balances: dict[str, int]
    rejected: list[Transaction]
    covered: dict[str, int]


class RepaidResult(NamedTuple):
    """Balances, rejected transactions, and the unpaid debt of each account that owes."""

    balances: dict[str, int]
    rejected: list[Transaction]
    owed: dict[str, int]


def _check_id(account_id: object) -> str:
    if not isinstance(account_id, str) or not account_id.strip():
        raise ValueError(f"bad account id: {account_id!r}")
    return account_id


def _check_int(value: object, name: str) -> int:
    # bool is a subclass of int, so it needs its own test.
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer: {value!r}")
    return value


def _read(txn: Transaction) -> tuple[str, int]:
    """Return (account_id, amount) after checking both values."""
    if not isinstance(txn, dict) or "account_id" not in txn or "amount" not in txn:
        raise ValueError(f"expected account_id and amount: {txn!r}")
    return _check_id(txn["account_id"]), _check_int(txn["amount"], "amount")


# ----- Step 1 -----


def get_account_balances(transactions: Iterable[Transaction]) -> dict[str, int]:
    """Return the final balance of every account that ends above 0.

    Nothing is rejected, so a balance may be negative along the way.
    Raise ValueError for a bad transaction.
    """
    balances: dict[str, int] = {}
    for txn in transactions:
        account_id, amount = _read(txn)
        balances[account_id] = balances.get(account_id, 0) + amount
    return {account_id: total for account_id, total in balances.items() if total > 0}


# ----- Step 2 -----


def process_transactions(
    transactions: Iterable[Transaction],
) -> tuple[dict[str, int], list[Transaction]]:
    """Return the final balances and the rejected transactions in input order.

    A withdrawal that would take its account below 0 is rejected.
    An account appears in the balances once one of its transactions is accepted.
    Raise ValueError for a bad transaction.
    """
    balances: dict[str, int] = {}
    rejected: list[Transaction] = []
    for txn in transactions:
        account_id, amount = _read(txn)
        new_balance = balances.get(account_id, 0) + amount
        # A stored balance is never below 0, so a deposit always passes this test.
        if new_balance < 0:
            rejected.append(txn)
        else:
            balances[account_id] = new_balance
    return balances, rejected


# ----- Step 3 -----


def process_with_coverage(
    transactions: Iterable[Transaction], platform_account_id: str
) -> int:
    """Return the total amount that the platform account paid for other accounts.

    The platform is assumed to have enough money, so nothing is rejected.
    Raise ValueError for a bad transaction or platform account id.
    """
    _check_id(platform_account_id)
    balances: dict[str, int] = {}
    total_covered = 0
    for txn in transactions:
        account_id, amount = _read(txn)
        if account_id == platform_account_id:
            # The platform's own balance never changes the answer in this step.
            continue
        new_balance = balances.get(account_id, 0) + amount
        if new_balance < 0:
            total_covered -= new_balance
            new_balance = 0
        balances[account_id] = new_balance
    return total_covered


# ----- Variant 1 -----


def minimum_reserve(transactions: Iterable[Transaction], platform_account_id: str) -> int:
    """Return the smallest starting platform balance that keeps it at 0 or more.

    The rules are those of process_with_coverage.
    Raise ValueError for a bad transaction or platform account id.
    """
    _check_id(platform_account_id)
    balances: dict[str, int] = {}
    platform = 0  # Change in the platform balance since the start.
    lowest = 0
    for txn in transactions:
        account_id, amount = _read(txn)
        if account_id == platform_account_id:
            platform += amount
        else:
            after = balances.get(account_id, 0) + amount
            platform += min(after, 0)
            balances[account_id] = max(after, 0)
        lowest = min(lowest, platform)
    return -lowest


# ----- Variants 2 and 3 -----


def _run_with_limit(
    transactions: Iterable[Transaction], platform_id: str, repay: bool
) -> tuple[dict[str, int], list[Transaction], dict[str, int]]:
    """Run the rules in which the platform can run out of money.

    The last item is the total lent per account, less any repayments.
    """
    _check_id(platform_id)
    balances: dict[str, int] = {platform_id: 0}
    rejected: list[Transaction] = []
    lent: dict[str, int] = {}
    for txn in transactions:
        account_id, amount = _read(txn)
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
            rejected.append(txn)
    return balances, rejected, lent


def process_with_limited_platform(
    transactions: Iterable[Transaction], platform_account_id: str
) -> LimitedResult:
    """Return the balances, the rejected transactions and the amounts covered.

    The platform account pays the shortfall of a withdrawal when it can.
    Otherwise the withdrawal is rejected. Later deposits pay nothing back.
    Raise ValueError for a bad transaction or platform account id.
    """
    return LimitedResult(*_run_with_limit(transactions, platform_account_id, repay=False))


def process_with_repayment(
    transactions: Iterable[Transaction], platform_account_id: str
) -> RepaidResult:
    """Return the balances, the rejected transactions and the unpaid debts.

    The rules match process_with_limited_platform, but a deposit first pays what
    its account owes the platform. Accounts that owe nothing are not in owed.
    Raise ValueError for a bad transaction or platform account id.
    """
    return RepaidResult(*_run_with_limit(transactions, platform_account_id, repay=True))


# ----- Variant 4 -----


def order_by_time(rows: Iterable[TimedTransaction]) -> list[TimedTransaction]:
    """Return the same rows by increasing timestamp.

    Rows with equal timestamps keep their input order.
    Raise ValueError for a bad timestamp or a bad transaction.
    """
    checked: list[TimedTransaction] = []
    for row in rows:
        _read(row)
        if "timestamp" not in row:
            raise ValueError(f"expected timestamp: {row!r}")
        if _check_int(row["timestamp"], "timestamp") < 0:
            raise ValueError(f"timestamp must not be negative: {row!r}")
        checked.append(row)
    # Python's sort is stable, so the timestamp alone is a sufficient key.
    checked.sort(key=lambda row: row["timestamp"])
    return checked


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
        rows.append(
            {
                "timestamp": _parse_int(timestamp, allow_minus=False),
                "account_id": _check_id(account_id),
                "amount": _parse_int(amount, allow_minus=True),
            }
        )
    return rows
