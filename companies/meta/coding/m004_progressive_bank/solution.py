"""Progressive bank: scheduled payments (base problem) and pending transfers (variant).

Every public method follows the same three steps:
1. Validate the arguments, so a rejected call changes nothing.
2. Move the clock and run every event that is due by now, in time order.
3. Answer the call against a state that is now up to date.
"""
from __future__ import annotations

import heapq
from bisect import bisect_right
from dataclasses import dataclass, field

DAY_SECONDS = 86_400


# ---------------------------------------------------------------- shared helpers
def _check_int(name: str, value: int, minimum: int) -> None:
    """Reject bools, non-integers and values below the minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _check_id(name: str, value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")


@dataclass
class _Account:
    balance: int = 0
    outgoing: int = 0
    events: set[str] = field(default_factory=set)  # ids of open payments or transfers


class _History:
    """An append-only log per account id. A None entry means the id was deleted."""

    def __init__(self) -> None:
        self._times: dict[str, list[int]] = {}
        self._balances: dict[str, list[int | None]] = {}

    def record(self, account_id: str, time: int, balance: int | None) -> None:
        # Calls and due events both arrive in time order, so each log stays sorted.
        self._times.setdefault(account_id, []).append(time)
        self._balances.setdefault(account_id, []).append(balance)

    def at(self, account_id: str, time: int) -> int | None:
        # bisect_right picks the last entry at this time, so later changes in the
        # same instant win over earlier ones.
        index = bisect_right(self._times.get(account_id, []), time)
        return self._balances[account_id][index - 1] if index else None


def _ranked(accounts: dict[str, _Account], n: int) -> list[str]:
    best = heapq.nsmallest(n, accounts, key=lambda a: (-accounts[a].outgoing, a))
    return [f"{a}({accounts[a].outgoing})" for a in best]


# ---------------------------------------------------------------- base problem
@dataclass
class _Payment:
    owner: str
    amount: int


class Bank:
    """A bank with transfers, a spending rank, scheduled payments, merges and past balances."""

    def __init__(self, payments_count_as_spending: bool = False) -> None:
        self._payments_count = payments_count_as_spending
        self._now = 0
        self._accounts: dict[str, _Account] = {}
        self._history = _History()
        self._payments: dict[str, _Payment] = {}  # open payments only
        self._due: list[tuple[int, int, str]] = []  # (due time, creation number, id)
        self._created = 0

    def _advance(self, timestamp: int) -> None:
        """Move the clock and run every open payment with due time <= timestamp."""
        _check_int("timestamp", timestamp, self._now)
        self._now = timestamp
        while self._due and self._due[0][0] <= timestamp:
            due, _, payment_id = heapq.heappop(self._due)
            payment = self._payments.pop(payment_id, None)
            if payment is None:  # it was cancelled earlier
                continue
            account = self._accounts[payment.owner]
            account.events.discard(payment_id)
            if account.balance < payment.amount:  # skipped for good, no retry
                continue
            account.balance -= payment.amount
            if self._payments_count:
                account.outgoing += payment.amount
            # Log the due time. The current call can be much later.
            self._history.record(payment.owner, due, account.balance)

    def create_account(self, timestamp: int, account_id: str) -> bool:
        """Return True after opening an account with balance 0, or False if the id is in use."""
        _check_id("account_id", account_id)
        self._advance(timestamp)
        if account_id in self._accounts:
            return False
        self._accounts[account_id] = _Account()
        self._history.record(account_id, timestamp, 0)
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
        self._history.record(account_id, timestamp, account.balance)
        return account.balance

    def transfer(self, timestamp: int, source: str, target: str, amount: int) -> int | None:
        """Return the source balance after the transfer, or None if the transfer is refused."""
        _check_id("source", source)
        _check_id("target", target)
        _check_int("amount", amount, 1)
        self._advance(timestamp)
        payer, payee = self._accounts.get(source), self._accounts.get(target)
        if payer is None or payee is None or source == target or payer.balance < amount:
            return None
        payer.balance -= amount
        payer.outgoing += amount
        payee.balance += amount
        self._history.record(source, timestamp, payer.balance)
        self._history.record(target, timestamp, payee.balance)
        return payer.balance

    def top_spenders(self, timestamp: int, n: int) -> list[str]:
        """Return up to n strings "account_id(total_outgoing)", largest total first, ties by id."""
        _check_int("n", n, 0)
        self._advance(timestamp)
        return _ranked(self._accounts, n)

    def schedule_payment(
        self, timestamp: int, account_id: str, amount: int, delay: int
    ) -> str | None:
        """Return the new payment id for a payment due at timestamp + delay, or None if the account is missing."""
        _check_id("account_id", account_id)
        _check_int("amount", amount, 1)
        _check_int("delay", delay, 0)
        self._advance(timestamp)
        account = self._accounts.get(account_id)
        if account is None:
            return None
        self._created += 1
        payment_id = f"payment{self._created}"
        self._payments[payment_id] = _Payment(account_id, amount)
        account.events.add(payment_id)
        heapq.heappush(self._due, (timestamp + delay, self._created, payment_id))
        return payment_id

    def cancel_payment(self, timestamp: int, account_id: str, payment_id: str) -> bool:
        """Return True after cancelling an open payment of this account, otherwise False."""
        _check_id("account_id", account_id)
        _check_id("payment_id", payment_id)
        self._advance(timestamp)
        payment = self._payments.get(payment_id)
        if payment is None or payment.owner != account_id:
            return False
        del self._payments[payment_id]  # its heap entry is ignored when it surfaces
        self._accounts[account_id].events.discard(payment_id)
        return True

    def merge_accounts(self, timestamp: int, id1: str, id2: str) -> bool:
        """Return True after moving everything from id2 into id1 and deleting id2, otherwise False."""
        _check_id("id1", id1)
        _check_id("id2", id2)
        self._advance(timestamp)
        if id1 == id2 or id1 not in self._accounts or id2 not in self._accounts:
            return False
        kept, gone = self._accounts[id1], self._accounts.pop(id2)
        kept.balance += gone.balance
        kept.outgoing += gone.outgoing
        for payment_id in gone.events:
            self._payments[payment_id].owner = id1
        kept.events |= gone.events
        self._history.record(id1, timestamp, kept.balance)
        self._history.record(id2, timestamp, None)
        return True

    def get_balance(self, timestamp: int, account_id: str, time_at: int) -> int | None:
        """Return the balance the id had at time_at, or None if it did not exist then."""
        _check_id("account_id", account_id)
        _check_int("timestamp", timestamp, self._now)
        _check_int("time_at", time_at, 0)
        if time_at > timestamp:
            raise ValueError("time_at must not be later than timestamp")
        self._advance(timestamp)
        return self._history.at(account_id, time_at)


# ---------------------------------------------------------------- variant
@dataclass
class _Transfer:
    source: str
    target: str
    amount: int


class PendingTransferBank:
    """A bank where the receiver must accept each transfer within a time window."""

    def __init__(self, window: int = DAY_SECONDS) -> None:
        _check_int("window", window, 1)
        self._window = window
        self._now = 0
        self._accounts: dict[str, _Account] = {}
        self._history = _History()
        self._transfers: dict[str, _Transfer] = {}  # open transfers, in creation order
        self._due: list[tuple[int, int, str]] = []
        self._created = 0

    def _advance(self, timestamp: int) -> None:
        """Move the clock and refund every open transfer whose window has ended."""
        _check_int("timestamp", timestamp, self._now)
        self._now = timestamp
        while self._due and self._due[0][0] <= timestamp:
            due, _, transfer_id = heapq.heappop(self._due)
            transfer = self._close(transfer_id)
            if transfer is None:  # it was accepted earlier
                continue
            payer = self._accounts[transfer.source]
            payer.balance += transfer.amount
            self._history.record(transfer.source, due, payer.balance)

    def _close(self, transfer_id: str) -> _Transfer | None:
        transfer = self._transfers.pop(transfer_id, None)
        if transfer is not None:
            self._accounts[transfer.source].events.discard(transfer_id)
            self._accounts[transfer.target].events.discard(transfer_id)
        return transfer

    def create_account(self, timestamp: int, account_id: str) -> bool:
        """Return True after opening an account with balance 0, or False if the id is in use."""
        _check_id("account_id", account_id)
        self._advance(timestamp)
        if account_id in self._accounts:
            return False
        self._accounts[account_id] = _Account()
        self._history.record(account_id, timestamp, 0)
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
        self._history.record(account_id, timestamp, account.balance)
        return account.balance

    def transfer(self, timestamp: int, source: str, target: str, amount: int) -> str | None:
        """Return the new transfer id after taking the money from source, or None if refused."""
        _check_id("source", source)
        _check_id("target", target)
        _check_int("amount", amount, 1)
        self._advance(timestamp)
        payer, payee = self._accounts.get(source), self._accounts.get(target)
        if payer is None or payee is None or source == target or payer.balance < amount:
            return None
        payer.balance -= amount
        self._history.record(source, timestamp, payer.balance)
        self._created += 1
        transfer_id = f"transfer{self._created}"
        self._transfers[transfer_id] = _Transfer(source, target, amount)
        payer.events.add(transfer_id)
        payee.events.add(transfer_id)
        heapq.heappush(self._due, (timestamp + self._window, self._created, transfer_id))
        return transfer_id

    def accept_transfer(self, timestamp: int, account_id: str, transfer_id: str) -> bool:
        """Return True after paying an open transfer to its receiver account_id, otherwise False."""
        _check_id("account_id", account_id)
        _check_id("transfer_id", transfer_id)
        self._advance(timestamp)
        transfer = self._transfers.get(transfer_id)
        if transfer is None or transfer.target != account_id:
            return False
        self._close(transfer_id)
        self._accounts[transfer.source].outgoing += transfer.amount
        payee = self._accounts[account_id]
        payee.balance += transfer.amount
        self._history.record(account_id, timestamp, payee.balance)
        return True

    def top_activity(self, timestamp: int, n: int) -> list[str]:
        """Return up to n strings "account_id(total_outgoing)", largest total first, ties by id."""
        _check_int("n", n, 0)
        self._advance(timestamp)
        return _ranked(self._accounts, n)

    def merge_accounts(self, timestamp: int, id1: str, id2: str) -> bool:
        """Return True after moving everything from id2 into id1 and deleting id2, otherwise False."""
        _check_id("id1", id1)
        _check_id("id2", id2)
        self._advance(timestamp)
        if id1 == id2 or id1 not in self._accounts or id2 not in self._accounts:
            return False
        kept, gone = self._accounts[id1], self._accounts.pop(id2)
        kept.balance += gone.balance
        kept.outgoing += gone.outgoing
        for transfer_id in gone.events:
            transfer = self._transfers[transfer_id]
            if transfer.source == id2:
                transfer.source = id1
            if transfer.target == id2:
                transfer.target = id1
        kept.events |= gone.events
        self._history.record(id1, timestamp, kept.balance)
        self._history.record(id2, timestamp, None)
        return True

    def get_balance(self, timestamp: int, account_id: str, time_at: int) -> int | None:
        """Return the balance the id had at time_at, or None if it did not exist then."""
        _check_id("account_id", account_id)
        _check_int("timestamp", timestamp, self._now)
        _check_int("time_at", time_at, 0)
        if time_at > timestamp:
            raise ValueError("time_at must not be later than timestamp")
        self._advance(timestamp)
        return self._history.at(account_id, time_at)
