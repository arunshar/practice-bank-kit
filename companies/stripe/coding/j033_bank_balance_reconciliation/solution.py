"""Bank balance lookup and monthly reconciliation from CSV data."""

import csv
import io
import re
import sys
from datetime import date
from decimal import Decimal, localcontext
from typing import Callable, Iterable, Mapping, NamedTuple, Optional, Sequence

STANDARD_COLUMNS = ("Bank Name", "Account Name", "Start Date", "End Date", "Balance")
OUTPUT_COLUMNS = ("Bank Name", "Account Name", "End Date", "Balance", "Match")

MATCH = "Match"
NOT_MATCH = "Not Match"

DIFFERENT_BALANCE = "Different Balance"
MISSING_IN_FIRST = "Missing In First"
MISSING_IN_SECOND = "Missing In Second"


class BalanceRecord(NamedTuple):
    """One statement row. Bank and account stay text, so leading zeros survive."""

    bank: str
    account: str
    start_date: date
    end_date: date
    balance: Decimal


class ReconciliationRow(NamedTuple):
    """One output row. The label is MATCH or NOT_MATCH."""

    bank: str
    account: str
    end_date: date
    balance: Decimal
    label: str


class Mismatch(NamedTuple):
    """One account that did not match, with the reason.

    A balance is None when that table has no row for the month. The difference
    is first minus second, and it is None unless both balances exist.
    """

    bank: str
    account: str
    reason: str
    first_balance: Optional[Decimal]
    second_balance: Optional[Decimal]
    difference: Optional[Decimal]


# ---------------------------------------------------------------- parsing

# [0-9] is deliberate: \d also accepts digits from other scripts.
_DATE = re.compile(r"([0-9]{4})-([0-9]{1,2})-([0-9]{1,2})")
_MONTH = re.compile(r"([0-9]{4})-([0-9]{2})")
_AMOUNT = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")


def _parse_date(text: str) -> date:
    found = _DATE.fullmatch(text)
    if not found:
        raise ValueError(f"bad date {text!r}")
    year, month, day = map(int, found.groups())
    return date(year, month, day)  # raises ValueError for 2021-02-30


def _parse_amount(text: str) -> Decimal:
    if not _AMOUNT.fullmatch(text):
        raise ValueError(f"bad balance {text!r}")
    amount = Decimal(text)
    return amount.copy_abs() if amount == 0 else amount  # "-0" becomes "0"


def _parse_month(text: str) -> tuple[int, int]:
    found = _MONTH.fullmatch(text)
    if not found:
        raise ValueError(f"month must look like 2021-12, got {text!r}")
    first_day = date(int(found[1]), int(found[2]), 1)  # range check
    return first_day.year, first_day.month


def _column_positions(header: list[str], names: Sequence[str]) -> list[int]:
    positions = []
    for name in names:
        if header.count(name) != 1:
            raise ValueError(f"header needs column {name!r} exactly once")
        positions.append(header.index(name))
    return positions


def parse_balance_csv(
    text: str, column_names: Optional[Mapping[str, str]] = None
) -> list[BalanceRecord]:
    """Return the records of a balance CSV, in file order.

    column_names maps a name in STANDARD_COLUMNS to the name this file uses.
    A standard name that is not in the mapping keeps its own name. Columns may
    come in any order, and other columns are ignored.
    Raise ValueError for a bad header, row, date or balance, and for a mapping
    key that is not a standard column.
    """
    renames = dict(column_names or {})
    unknown = set(renames) - set(STANDARD_COLUMNS)
    if unknown:
        raise ValueError(f"unknown standard columns: {sorted(unknown)}")
    wanted = [renames.get(name, name) for name in STANDARD_COLUMNS]
    if len(set(wanted)) != len(wanted):
        raise ValueError("two standard columns map to the same file column")

    # strict=True rejects malformed quoting that csv would otherwise accept.
    reader = csv.reader(io.StringIO(text.removeprefix("\ufeff"), newline=""), strict=True)
    records: list[BalanceRecord] = []
    positions: Optional[list[int]] = None
    width = 0
    try:
        for raw in reader:
            cells = [cell.strip() for cell in raw]
            if cells in ([], [""]):
                continue  # blank line
            if positions is None:
                positions = _column_positions(cells, wanted)
                width = len(cells)
                continue
            if len(cells) != width:
                raise ValueError(f"expected {width} fields, got {len(cells)}")
            bank, account, start, end, balance = (cells[i] for i in positions)
            if not bank or not account:
                raise ValueError("bank and account must not be empty")
            record = BalanceRecord(
                bank, account, _parse_date(start), _parse_date(end), _parse_amount(balance)
            )
            if record.start_date > record.end_date:
                raise ValueError("start date is after end date")
            records.append(record)
    except (csv.Error, ValueError) as error:
        raise ValueError(f"line {reader.line_num}: {error}") from error
    if positions is None:
        raise ValueError("the CSV has no header")
    return records


def load_balance_csv(
    path: str, column_names: Optional[Mapping[str, str]] = None
) -> list[BalanceRecord]:
    """Return the records of the UTF-8 balance CSV stored at path."""
    with open(path, encoding="utf-8", newline="") as handle:
        return parse_balance_csv(handle.read(), column_names)


# ------------------------------------------------------------ latest balance

_Key = tuple[str, str]


def _date_getter(date_field: str) -> Callable[[BalanceRecord], date]:
    if date_field == "end_date":
        return lambda record: record.end_date
    if date_field == "start_date":
        return lambda record: record.start_date
    raise ValueError("date_field must be 'end_date' or 'start_date'")


def _latest_by_key(
    records: Iterable[BalanceRecord], date_of: Callable[[BalanceRecord], date]
) -> dict[_Key, BalanceRecord]:
    """Keep the greatest-dated record per account, in first-seen key order."""
    best: dict[_Key, BalanceRecord] = {}
    conflicted: set[_Key] = set()
    for record in records:
        key = (record.bank, record.account)
        current = best.get(key)
        if current is None or date_of(record) > date_of(current):
            best[key] = record
            conflicted.discard(key)  # a newer date settles an older conflict
        elif date_of(record) == date_of(current) and record.balance != current.balance:
            conflicted.add(key)
    if conflicted:
        raise ValueError(f"different balances on the latest date for {sorted(conflicted)}")
    return best


def format_balance(balance: Decimal) -> str:
    """Return the balance as plain digits, with the decimals it was given."""
    return format(balance, "f")


def latest_balance(
    records: Iterable[BalanceRecord],
    bank: str,
    account: str,
    date_field: str = "end_date",
) -> str:
    """Return the formatted balance of the account's latest record.

    date_field is "end_date" or "start_date" and decides what latest means.
    Raise LookupError when the account has no record. Raise ValueError for
    another date_field, or when the account's latest date has two different
    balances.
    """
    date_of = _date_getter(date_field)
    own = (r for r in records if r.bank == bank and r.account == account)
    best = _latest_by_key(own, date_of)
    if not best:
        raise LookupError(f"no balance for bank {bank!r}, account {account!r}")
    return format_balance(best[(bank, account)].balance)


def latest_balances(
    records: Iterable[BalanceRecord], date_field: str = "end_date"
) -> dict[tuple[str, str], str]:
    """Return {(bank, account): formatted latest balance} for every account.

    Raise ValueError under the same rules as latest_balance, for any account.
    """
    best = _latest_by_key(records, _date_getter(date_field))
    return {key: format_balance(record.balance) for key, record in best.items()}


# ------------------------------------------------------------ reconciliation


def _closing_records(
    records: Iterable[BalanceRecord], month: tuple[int, int]
) -> dict[_Key, BalanceRecord]:
    in_month = (r for r in records if (r.end_date.year, r.end_date.month) == month)
    return _latest_by_key(in_month, lambda record: record.end_date)


def _paired(
    first: Iterable[BalanceRecord], second: Iterable[BalanceRecord], month: str
) -> list[tuple[Optional[BalanceRecord], Optional[BalanceRecord]]]:
    """Full outer join of the two closing tables. At most one side is None."""
    wanted = _parse_month(month)
    left = _closing_records(first, wanted)
    right = _closing_records(second, wanted)
    keys = list(left) + [key for key in right if key not in left]
    return [(left.get(key), right.get(key)) for key in keys]


def reconcile_month(
    first: Iterable[BalanceRecord], second: Iterable[BalanceRecord], month: str
) -> list[ReconciliationRow]:
    """Return one row per account that has a record in the month ("YYYY-MM").

    The label is MATCH when both tables hold an equal balance for the account
    in that month, and NOT_MATCH otherwise. The end date and balance come from
    the first table, or from the second when only it has the account. Accounts
    of the first table come first, each table in first-appearance order.
    Raise ValueError for a bad month, or when one table has two different
    balances on an account's last end date in the month.
    """
    rows = []
    for left, right in _paired(first, second, month):
        shown = left if left is not None else right
        assert shown is not None
        same = left is not None and right is not None and left.balance == right.balance
        rows.append(
            ReconciliationRow(
                shown.bank,
                shown.account,
                shown.end_date,
                shown.balance,
                MATCH if same else NOT_MATCH,
            )
        )
    return rows


def format_reconciliation(rows: Iterable[ReconciliationRow]) -> str:
    """Return the rows as CSV text, after a header line.

    Dates are zero-padded YYYY-MM-DD. Lines are joined by a newline, and the
    text has no trailing newline.
    """
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(OUTPUT_COLUMNS)
    for row in rows:
        writer.writerow(
            (row.bank, row.account, row.end_date.isoformat(), format_balance(row.balance), row.label)
        )
    return out.getvalue().removesuffix("\n")


def _exact_difference(a: Decimal, b: Decimal) -> Decimal:
    # Decimal subtraction rounds to the context precision (28 digits by default).
    with localcontext() as context:
        context.prec = len(format_balance(a)) + len(format_balance(b)) + 1
        return a - b


def explain_mismatches(
    first: Iterable[BalanceRecord], second: Iterable[BalanceRecord], month: str
) -> list[Mismatch]:
    """Return a Mismatch for each NOT_MATCH row of reconcile_month, in its order.

    The reason is DIFFERENT_BALANCE, MISSING_IN_FIRST or MISSING_IN_SECOND.
    Raise ValueError under the same rules as reconcile_month.
    """
    found = []
    for left, right in _paired(first, second, month):
        if left is None:
            assert right is not None
            found.append(
                Mismatch(right.bank, right.account, MISSING_IN_FIRST, None, right.balance, None)
            )
        elif right is None:
            found.append(
                Mismatch(left.bank, left.account, MISSING_IN_SECOND, left.balance, None, None)
            )
        elif left.balance != right.balance:
            found.append(
                Mismatch(
                    left.bank,
                    left.account,
                    DIFFERENT_BALANCE,
                    left.balance,
                    right.balance,
                    _exact_difference(left.balance, right.balance),
                )
            )
    return found


def main(arguments: Sequence[str]) -> str:
    """Return the text to print for one command.

    ["latest", path, bank, account] gives the formatted latest balance.
    ["reconcile", first_path, second_path, month] gives the CSV report.
    Raise ValueError for any other argument list.
    """
    if len(arguments) == 4 and arguments[0] == "latest":
        _, path, bank, account = arguments
        return latest_balance(load_balance_csv(path), bank, account)
    if len(arguments) == 4 and arguments[0] == "reconcile":
        _, first_path, second_path, month = arguments
        return format_reconciliation(
            reconcile_month(load_balance_csv(first_path), load_balance_csv(second_path), month)
        )
    raise ValueError("use: latest PATH BANK ACCOUNT, or reconcile PATH PATH YYYY-MM")


if __name__ == "__main__":
    print(main(sys.argv[1:]))
