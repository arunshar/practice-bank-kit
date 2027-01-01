"""h024: one bank account that answers questions about its past."""

from bisect import bisect_left, bisect_right
from typing import List, NamedTuple, Tuple


class Transaction(NamedTuple):
    """One accepted transaction. kind is "deposit" or "withdraw"."""

    timestamp: int
    kind: str
    amount: int


def _check_int(name: str, value: int) -> None:
    """Raise ValueError unless value is a real integer (bool is refused)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def _check_entry(timestamp: int, amount: int) -> None:
    """Raise ValueError unless this can be recorded as a transaction."""
    _check_int("timestamp", timestamp)
    _check_int("amount", amount)
    if timestamp < 0:
        raise ValueError("timestamp must be at least 0")
    if amount < 1:
        raise ValueError("amount must be at least 1")


class BankAccount:
    """One account whose transactions arrive in time order."""

    def __init__(self) -> None:
        """Start with a balance of 0 and no transactions."""
        # _times[i] is the timestamp of _records[i], and _times is sorted.
        self._times: List[int] = []
        self._records: List[Transaction] = []
        # Entry i covers the first i transactions, so entry 0 is always 0.
        self._balances: List[int] = [0]
        self._deposited: List[int] = [0]

    def deposit(self, timestamp: int, amount: int) -> None:
        """Add amount at timestamp.

        Raise ValueError for a bad argument or a timestamp before the last
        recorded one.
        """
        _check_entry(timestamp, amount)
        self._check_order(timestamp)
        self._append(Transaction(timestamp, "deposit", amount))

    def withdraw(self, timestamp: int, amount: int) -> bool:
        """Take out amount at timestamp and return True.

        Return False and change nothing when the balance is too small.
        Raise ValueError for a bad argument or a timestamp before the last
        recorded one.
        """
        _check_entry(timestamp, amount)
        self._check_order(timestamp)
        if amount > self._balances[-1]:
            return False
        self._append(Transaction(timestamp, "withdraw", amount))
        return True

    def transaction_history(self, start: int, end: int) -> List[Transaction]:
        """Return the transactions with start <= timestamp <= end.

        They are in time order, and equal timestamps keep their order of
        arrival. The result is empty when start > end.
        """
        low, high = self._range(start, end)
        return self._records[low:high]

    def balance(self, timestamp: int) -> int:
        """Return the balance after every transaction at or before timestamp."""
        _check_int("timestamp", timestamp)
        return self._balances[bisect_right(self._times, timestamp)]

    def totals(self, start: int, end: int) -> Tuple[int, int]:
        """Return (money deposited, money withdrawn) for start to end inclusive.

        The result is (0, 0) when start > end.
        """
        low, high = self._range(start, end)
        deposited = self._deposited[high] - self._deposited[low]
        net_change = self._balances[high] - self._balances[low]
        return deposited, deposited - net_change

    def _check_order(self, timestamp: int) -> None:
        if self._times and timestamp < self._times[-1]:
            raise ValueError("timestamp is before the last transaction")

    def _append(self, record: Transaction) -> None:
        is_deposit = record.kind == "deposit"
        change = record.amount if is_deposit else -record.amount
        self._times.append(record.timestamp)
        self._records.append(record)
        self._balances.append(self._balances[-1] + change)
        self._deposited.append(
            self._deposited[-1] + (record.amount if is_deposit else 0)
        )

    def _range(self, start: int, end: int) -> Tuple[int, int]:
        """Return (low, high) so that records[low:high] is the time range."""
        _check_int("start", start)
        _check_int("end", end)
        if start > end:
            return 0, 0
        return bisect_left(self._times, start), bisect_right(self._times, end)


class LateEntryBankAccount(BankAccount):
    """One account whose transactions may arrive with any timestamp."""

    def deposit(self, timestamp: int, amount: int) -> None:
        """Add amount at timestamp, which may be before earlier entries.

        Raise ValueError for a bad argument.
        """
        _check_entry(timestamp, amount)
        self._insert(Transaction(timestamp, "deposit", amount))

    def withdraw(self, timestamp: int, amount: int) -> bool:
        """Take out amount at timestamp and return True.

        Return False and change nothing when the balance would fall below 0
        right after this entry or right after any later one. Later entries that
        share a timestamp are checked one at a time. Raise ValueError for a bad
        argument.
        """
        _check_entry(timestamp, amount)
        position = bisect_right(self._times, timestamp)
        # Every balance from this position on drops by amount.
        lowest = min(self._balances[i] for i in range(position, len(self._balances)))
        if amount > lowest:
            return False
        self._insert(Transaction(timestamp, "withdraw", amount))
        return True

    def _insert(self, record: Transaction) -> None:
        # bisect_right puts the record after others with the same timestamp.
        position = bisect_right(self._times, record.timestamp)
        is_deposit = record.kind == "deposit"
        change = record.amount if is_deposit else -record.amount
        self._times.insert(position, record.timestamp)
        self._records.insert(position, record)
        # Copy the entry before the new record, then shift all later entries.
        self._balances.insert(position + 1, self._balances[position])
        self._deposited.insert(position + 1, self._deposited[position])
        for i in range(position + 1, len(self._balances)):
            self._balances[i] += change
            if is_deposit:
                self._deposited[i] += record.amount
