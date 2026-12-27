"""Cashback bank: payments that earn money back one day later, a spending rank and merges."""
# Every public method follows the same three steps:
# 1. Validate the arguments, so a rejected call changes nothing.
# 2. Move the clock and credit every cashback that is due by now.
# 3. Answer the call against a state that is now up to date.
from __future__ import annotations

import heapq
from collections import deque
from dataclasses import dataclass

DAY_SECONDS = 86_400
IN_PROGRESS = "IN_PROGRESS"
CASHBACK_RECEIVED = "CASHBACK_RECEIVED"


def _check_int(name: str, value: int, minimum: int) -> None:
    """Reject bools, non-integers and values below the minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _check_id(name: str, value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")


@dataclass(eq=False)
class _Account:
    balance: int = 0
    spent: int = 0
    merged_into: _Account | None = None  # set once, when a merge deletes this account


@dataclass(eq=False)
class _Payment:
    account: _Account  # the account that paid, which a later merge can redirect
    cashback: int
    due: int
    received: bool = False


def _current(account: _Account) -> _Account:
    """Follow merges to the account that is open today, and shorten the path on the way."""
    while account.merged_into is not None:
        if account.merged_into.merged_into is not None:
            account.merged_into = account.merged_into.merged_into
        account = account.merged_into
    return account


class CashbackBank:
    """A bank with deposits, payments with delayed cashback, a spending rank and merges."""

    def __init__(self, cashback_percent: int = 2, cashback_delay: int = DAY_SECONDS,
                 cashback_reduces_spending: bool = False) -> None:
        _check_int("cashback_percent", cashback_percent, 0)
        _check_int("cashback_delay", cashback_delay, 1)
        if cashback_percent > 100:
            raise ValueError("cashback_percent must be at most 100")
        self._percent = cashback_percent
        self._delay = cashback_delay
        self._net_ranking = cashback_reduces_spending
        self._now = 0
        self._accounts: dict[str, _Account] = {}   # open accounts only
        self._payments: dict[str, _Payment] = {}   # every payment ever made
        # The clock never goes back and the delay is fixed, so due times are appended in order.
        self._pending: deque[_Payment] = deque()

    def _advance(self, timestamp: int) -> None:
        """Move the clock and credit every cashback with due time <= timestamp."""
        _check_int("timestamp", timestamp, self._now)
        self._now = timestamp
        while self._pending and self._pending[0].due <= timestamp:
            payment = self._pending.popleft()
            account = _current(payment.account)
            account.balance += payment.cashback
            if self._net_ranking:
                account.spent -= payment.cashback
            payment.received = True

    def create_account(self, timestamp: int, account_id: str) -> bool:
        """Return True after opening an account with balance 0, or False if the id is in use."""
        _check_id("account_id", account_id)
        self._advance(timestamp)
        if account_id in self._accounts:
            return False
        self._accounts[account_id] = _Account()
        return True

    def deposit(self, timestamp: int, account_id: str, amount: int) -> int | None:
        """Return the balance after adding amount, or None if the account is missing."""
        _check_id("account_id", account_id)
        _check_int("amount", amount, 1)
        self._advance(timestamp)
        account = self._accounts.get(account_id)
        if account is None:
            return None
        account.balance += amount
        return account.balance

    def pay(self, timestamp: int, account_id: str, amount: int) -> str | None:
        """Return the new payment id, or None if the account is missing or has too little money."""
        _check_id("account_id", account_id)
        _check_int("amount", amount, 1)
        self._advance(timestamp)
        account = self._accounts.get(account_id)
        if account is None or account.balance < amount:
            return None
        account.balance -= amount
        account.spent += amount
        payment = _Payment(account, amount * self._percent // 100, timestamp + self._delay)
        payment_id = f"payment{len(self._payments) + 1}"  # refused payments use no number
        self._payments[payment_id] = payment
        self._pending.append(payment)
        return payment_id

    def top_spenders(self, timestamp: int, n: int) -> list[str]:
        """Return up to n strings such as "ana(30)", largest total first and equal totals by id."""
        _check_int("n", n, 0)
        self._advance(timestamp)
        accounts = self._accounts
        best = heapq.nsmallest(n, accounts, key=lambda a: (-accounts[a].spent, a))
        return [f"{a}({accounts[a].spent})" for a in best]

    def get_payment_status(self, timestamp: int, account_id: str, payment_id: str) -> str | None:
        """Return IN_PROGRESS or CASHBACK_RECEIVED, or None if this account has no such payment."""
        _check_id("account_id", account_id)
        _check_id("payment_id", payment_id)
        self._advance(timestamp)
        account = self._accounts.get(account_id)
        payment = self._payments.get(payment_id)
        # Compare account objects, not ids: a deleted id can be opened again by someone else.
        if account is None or payment is None or _current(payment.account) is not account:
            return None
        return CASHBACK_RECEIVED if payment.received else IN_PROGRESS

    def merge_accounts(self, timestamp: int, account1: str, account2: str) -> bool:
        """Return True after moving all of account2 into account1, or False if that is not allowed."""
        _check_id("account1", account1)
        _check_id("account2", account2)
        self._advance(timestamp)
        if account1 == account2 or account1 not in self._accounts or account2 not in self._accounts:
            return False
        kept = self._accounts[account1]
        removed = self._accounts.pop(account2)
        kept.balance += removed.balance
        kept.spent += removed.spent
        removed.merged_into = kept  # old payments and pending cashback now lead to account1
        return True
