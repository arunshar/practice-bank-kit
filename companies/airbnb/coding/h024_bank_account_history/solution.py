"""h024: bank accounts that answer questions about their past."""

from __future__ import annotations

import random
from bisect import bisect_left, bisect_right
from typing import NamedTuple, Optional


class Transaction(NamedTuple):
    """One recorded entry. amount is positive for a deposit and negative for a withdrawal."""

    timestamp: int
    amount: int


class OverdraftError(Exception):
    """The account does not hold enough money for a withdrawal or a transfer."""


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

    def __init__(self, short_fill: bool = False) -> None:
        """Start with a balance of 0 and no transactions.

        With short_fill, a withdrawal that is too large pays out what is there.
        """
        self._short_fill = short_fill
        # _times[i] is the timestamp of _records[i], and _times is sorted.
        self._times: list[int] = []
        self._records: list[Transaction] = []
        # Entry i covers the first i transactions, so entry 0 is always 0.
        self._balances: list[int] = [0]
        self._deposited: list[int] = [0]

    def deposit(self, timestamp: int, amount: int) -> None:
        """Add amount at timestamp.

        Raise ValueError for a bad argument or a timestamp before the last
        recorded one.
        """
        _check_entry(timestamp, amount)
        self._check_order(timestamp)
        self._append(Transaction(timestamp, amount))

    def withdraw(self, timestamp: int, amount: int) -> int:
        """Return the amount paid out at timestamp.

        When the balance is too small, raise OverdraftError and change nothing,
        or pay out the whole balance if the account was made with short_fill.
        Raise ValueError for a bad argument or a timestamp before the last
        recorded one.
        """
        _check_entry(timestamp, amount)
        self._check_order(timestamp)
        paid = self._payable(amount, self._balances[-1])
        if paid:
            self._append(Transaction(timestamp, -paid))
        return paid

    def transaction_history(self, start: int, end: int) -> list[Transaction]:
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

    def totals(self, start: int, end: int) -> tuple[int, int]:
        """Return (money deposited, money withdrawn) for start to end inclusive.

        The result is (0, 0) when start > end.
        """
        low, high = self._range(start, end)
        deposited = self._deposited[high] - self._deposited[low]
        net_change = self._balances[high] - self._balances[low]
        return deposited, deposited - net_change

    def _payable(self, amount: int, available: int) -> int:
        """Apply the overdraft rule. available is never negative."""
        if amount <= available:
            return amount
        if self._short_fill:
            return available
        raise OverdraftError(f"{amount} requested, {available} available")

    def _check_order(self, timestamp: int) -> None:
        if self._times and timestamp < self._times[-1]:
            raise ValueError("timestamp is before the last transaction")

    def _append(self, record: Transaction) -> None:
        self._times.append(record.timestamp)
        self._records.append(record)
        self._balances.append(self._balances[-1] + record.amount)
        self._deposited.append(self._deposited[-1] + max(record.amount, 0))

    def _range(self, start: int, end: int) -> tuple[int, int]:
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
        self._insert(Transaction(timestamp, amount))

    def withdraw(self, timestamp: int, amount: int) -> int:
        """Return the amount paid out at timestamp.

        The money available is the smallest balance right after this position in
        the history or after any later entry. Entries that share a timestamp are
        looked at one at a time. When amount is larger, raise OverdraftError and
        change nothing, or pay out what is available with short_fill. Raise
        ValueError for a bad argument.
        """
        _check_entry(timestamp, amount)
        position = bisect_right(self._times, timestamp)
        # Every balance from this position on drops by the amount paid.
        lowest = min(self._balances[i] for i in range(position, len(self._balances)))
        paid = self._payable(amount, lowest)
        if paid:
            self._insert(Transaction(timestamp, -paid))
        return paid

    def _insert(self, record: Transaction) -> None:
        # bisect_right puts the record after others with the same timestamp.
        position = bisect_right(self._times, record.timestamp)
        self._times.insert(position, record.timestamp)
        self._records.insert(position, record)
        # Copy the entry before the new record, then shift all later entries.
        self._balances.insert(position + 1, self._balances[position])
        self._deposited.insert(position + 1, self._deposited[position])
        for i in range(position + 1, len(self._balances)):
            self._balances[i] += record.amount
            self._deposited[i] += max(record.amount, 0)


class _Node:
    """One transaction in a tree that is ordered by time, then by arrival."""

    __slots__ = ("record", "priority", "left", "right", "total", "deposited", "lowest")

    def __init__(self, record: Transaction) -> None:
        self.record = record
        self.priority = random.random()
        self.left: Optional[_Node] = None
        self.right: Optional[_Node] = None
        self.refresh()

    def refresh(self) -> None:
        """Recompute the three sums of this subtree from its children."""
        left, right, amount = self.left, self.right, self.record.amount
        here = amount if left is None else left.total + amount
        # lowest is the smallest running sum after any entry of the subtree.
        lowest = here if left is None else min(left.lowest, here)
        self.total = here
        self.deposited = max(amount, 0) + (0 if left is None else left.deposited)
        if right is not None:
            lowest = min(lowest, here + right.lowest)
            self.total += right.total
            self.deposited += right.deposited
        self.lowest = lowest


def _split(
    node: Optional[_Node], timestamp: int
) -> tuple[Optional[_Node], Optional[_Node]]:
    """Cut a tree into the entries at or before timestamp and the later ones."""
    if node is None:
        return None, None
    if node.record.timestamp <= timestamp:
        node.right, later = _split(node.right, timestamp)
        node.refresh()
        return node, later
    earlier, node.left = _split(node.left, timestamp)
    node.refresh()
    return earlier, node


def _join(first: Optional[_Node], second: Optional[_Node]) -> Optional[_Node]:
    """Join two trees when every entry of first comes before those of second."""
    if first is None:
        return second
    if second is None:
        return first
    if first.priority > second.priority:
        first.right = _join(first.right, second)
        first.refresh()
        return first
    second.left = _join(first, second.left)
    second.refresh()
    return second


class IndexedLateEntryBankAccount(BankAccount):
    """The same behavior as LateEntryBankAccount, with fast writes."""

    def __init__(self, short_fill: bool = False) -> None:
        """Start with a balance of 0 and no transactions."""
        # The tree replaces the sorted lists of the base class.
        self._short_fill = short_fill
        self._root: Optional[_Node] = None

    def deposit(self, timestamp: int, amount: int) -> None:
        """Add amount at timestamp. Raise ValueError for a bad argument."""
        _check_entry(timestamp, amount)
        earlier, later = _split(self._root, timestamp)
        entry = _Node(Transaction(timestamp, amount))
        self._root = _join(_join(earlier, entry), later)

    def withdraw(self, timestamp: int, amount: int) -> int:
        """Return the amount paid out at timestamp.

        The rules and the errors are those of LateEntryBankAccount.
        """
        _check_entry(timestamp, amount)
        earlier, later = _split(self._root, timestamp)
        try:
            lowest = 0 if earlier is None else earlier.total
            if later is not None:
                lowest = min(lowest, lowest + later.lowest)
            paid = self._payable(amount, lowest)
            if paid:
                earlier = _join(earlier, _Node(Transaction(timestamp, -paid)))
        finally:
            # The tree is put back together even when the withdrawal is refused.
            self._root = _join(earlier, later)
        return paid

    def transaction_history(self, start: int, end: int) -> list[Transaction]:
        """Return the transactions with start <= timestamp <= end, in time order."""
        _check_int("start", start)
        _check_int("end", end)
        found: list[Transaction] = []
        waiting: list[_Node] = []
        node = self._root
        while node is not None or waiting:
            if node is not None:
                if node.record.timestamp < start:
                    node = node.right
                else:
                    waiting.append(node)
                    node = node.left
            else:
                node = waiting.pop()
                if node.record.timestamp > end:
                    break
                found.append(node.record)
                node = node.right
        return found

    def balance(self, timestamp: int) -> int:
        """Return the balance after every transaction at or before timestamp."""
        _check_int("timestamp", timestamp)
        return self._sums(timestamp)[0]

    def totals(self, start: int, end: int) -> tuple[int, int]:
        """Return (money deposited, money withdrawn) for start to end inclusive."""
        _check_int("start", start)
        _check_int("end", end)
        if start > end:
            return 0, 0
        # Timestamps are integers, so "before start" means "at or before start - 1".
        balance_before, deposited_before = self._sums(start - 1)
        balance_after, deposited_after = self._sums(end)
        deposited = deposited_after - deposited_before
        return deposited, deposited - (balance_after - balance_before)

    def _sums(self, timestamp: int) -> tuple[int, int]:
        """Return (balance, money deposited) over the entries at or before timestamp."""
        balance = deposited = 0
        node = self._root
        while node is not None:
            if node.record.timestamp <= timestamp:
                if node.left is not None:
                    balance += node.left.total
                    deposited += node.left.deposited
                balance += node.record.amount
                deposited += max(node.record.amount, 0)
                node = node.right
            else:
                node = node.left
        return balance, deposited


class Bank:
    """Several accounts with transfers between them."""

    def __init__(self) -> None:
        """Start with no accounts."""
        self._accounts: dict[str, BankAccount] = {}

    def open_account(self, account_id: str) -> None:
        """Add an empty account. Raise ValueError for a bad or used id."""
        if not isinstance(account_id, str) or not account_id:
            raise ValueError("account_id must be a non-empty string")
        if account_id in self._accounts:
            raise ValueError(f"account {account_id!r} already exists")
        self._accounts[account_id] = BankAccount()

    def account(self, account_id: str) -> BankAccount:
        """Return the account with this id. Raise ValueError when there is none."""
        if not isinstance(account_id, str) or account_id not in self._accounts:
            raise ValueError(f"unknown account {account_id!r}")
        return self._accounts[account_id]

    def transfer(self, timestamp: int, source: str, target: str, amount: int) -> None:
        """Move amount from source to target at timestamp.

        Both entries are recorded, or neither is. Raise OverdraftError when
        source holds too little. Raise ValueError for a bad argument, an unknown
        account, equal accounts, or a timestamp before the last entry of either
        account.
        """
        payer, payee = self.account(source), self.account(target)
        if payer is payee:
            raise ValueError("source and target must differ")
        _check_entry(timestamp, amount)
        # Every check that the deposit could fail runs before the withdrawal.
        payee._check_order(timestamp)
        payer.withdraw(timestamp, amount)
        payee.deposit(timestamp, amount)
