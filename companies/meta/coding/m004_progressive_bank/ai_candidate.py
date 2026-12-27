"""In-memory progressive bank.

`Bank` covers all four levels: accounts and transfers, a spending rank, scheduled
payments, and merges with past balances. `PendingTransferBank` is the variant in which
the receiver has to accept each transfer.

Nothing runs in the background. Each public call first settles every event that is due,
and then does its own work on an up-to-date state.
"""
from __future__ import annotations

import heapq
from bisect import bisect_right
from dataclasses import dataclass, field

DAY_SECONDS = 86_400


def _check_int(name: str, value: int, minimum: int) -> None:
    """Raise ValueError unless value is a real integer of at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _check_id(name: str, value: str) -> None:
    """Raise ValueError unless value is a non-empty string."""
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")


@dataclass
class _Account:
    balance: int = 0
    outgoing: int = 0
    open_ids: set[str] = field(default_factory=set)


@dataclass
class _Payment:
    owner: str
    amount: int


@dataclass
class _Transfer:
    source: str
    target: str
    amount: int


class _Ledger:
    """Accounts, balance history and the event queue shared by both banks."""

    def __init__(self) -> None:
        self._now = 0
        self._accounts: dict[str, _Account] = {}
        self._times: dict[str, list[int]] = {}
        self._balances: dict[str, list[int | None]] = {}
        self._queue: list[tuple[int, int, str]] = []  # (due time, creation number, event id)
        self._created = 0

    # ------------------------------------------------------------ hooks
    def _settle(self, event_id: str, due: int) -> None:
        """Run one due event. Events that were closed earlier are ignored."""
        raise NotImplementedError

    def _reassign(self, event_id: str, old: str, new: str) -> None:
        """Hand an open event over from account old to account new."""
        raise NotImplementedError

    # ------------------------------------------------------------ helpers
    def _advance(self, timestamp: int) -> None:
        """Move the clock to timestamp and settle everything due by then, in order."""
        _check_int("timestamp", timestamp, self._now)
        self._now = timestamp
        while self._queue and self._queue[0][0] <= timestamp:
            due, _, event_id = heapq.heappop(self._queue)
            self._settle(event_id, due)

    def _enqueue(self, prefix: str, due: int) -> str:
        """Create the next event id and put the event in the queue."""
        self._created += 1
        event_id = f"{prefix}{self._created}"
        heapq.heappush(self._queue, (due, self._created, event_id))
        return event_id

    def _record(self, account_id: str, time: int, balance: int | None) -> None:
        """Append to the balance log of an account. None marks a deleted account."""
        self._times.setdefault(account_id, []).append(time)
        self._balances.setdefault(account_id, []).append(balance)

    def _change(self, account_id: str, delta: int, time: int) -> int:
        """Apply delta to the balance, log the result and return the new balance."""
        account = self._accounts[account_id]
        account.balance += delta
        self._record(account_id, time, account.balance)
        return account.balance

    def _can_transfer(self, source: str, target: str, amount: int) -> bool:
        return (
            source != target
            and source in self._accounts
            and target in self._accounts
            and self._accounts[source].balance >= amount
        )

    def _rank(self, n: int) -> list[str]:
        """Return the n accounts with the largest outgoing total, ties by id."""
        ranked = sorted(self._accounts.items(), key=lambda item: (-item[1].outgoing, item[0]))
        return [f"{account_id}({account.outgoing})" for account_id, account in ranked[:n]]

    # ------------------------------------------------------------ public API
    def create_account(self, timestamp: int, account_id: str) -> bool:
        """Open an account with balance 0. Return False if the id is in use."""
        _check_id("account_id", account_id)
        self._advance(timestamp)
        if account_id in self._accounts:
            return False
        self._accounts[account_id] = _Account()
        self._record(account_id, timestamp, 0)
        return True

    def deposit(self, timestamp: int, account_id: str, amount: int) -> int | None:
        """Add amount and return the new balance, or None if the account is missing."""
        _check_id("account_id", account_id)
        _check_int("amount", amount, 1)
        self._advance(timestamp)
        if account_id not in self._accounts:
            return None
        return self._change(account_id, amount, timestamp)

    def merge_accounts(self, timestamp: int, id1: str, id2: str) -> bool:
        """Move everything from id2 into id1 and delete id2. Return False if refused."""
        _check_id("id1", id1)
        _check_id("id2", id2)
        self._advance(timestamp)
        if id1 == id2 or id1 not in self._accounts or id2 not in self._accounts:
            return False
        absorbed = self._accounts.pop(id2)
        survivor = self._accounts[id1]
        survivor.outgoing += absorbed.outgoing
        for event_id in absorbed.open_ids:
            self._reassign(event_id, id2, id1)
        survivor.open_ids |= absorbed.open_ids
        self._change(id1, absorbed.balance, timestamp)
        self._record(id2, timestamp, None)
        return True

    def get_balance(self, timestamp: int, account_id: str, time_at: int) -> int | None:
        """Return the balance at time_at, or None if the account did not exist then."""
        _check_id("account_id", account_id)
        _check_int("timestamp", timestamp, self._now)
        _check_int("time_at", time_at, 0)
        if time_at > timestamp:
            raise ValueError("time_at must not be later than timestamp")
        self._advance(timestamp)
        index = bisect_right(self._times.get(account_id, []), time_at)
        return self._balances[account_id][index - 1] if index else None


class Bank(_Ledger):
    """A bank with instant transfers, a spending rank and scheduled payments."""

    def __init__(self, payments_count_as_spending: bool = False) -> None:
        super().__init__()
        self._payments_count = payments_count_as_spending
        self._payments: dict[str, _Payment] = {}

    def _settle(self, event_id: str, due: int) -> None:
        payment = self._payments.pop(event_id, None)
        if payment is None:
            return
        account = self._accounts[payment.owner]
        account.open_ids.discard(event_id)
        if account.balance < payment.amount:
            return
        if self._payments_count:
            account.outgoing += payment.amount
        self._change(payment.owner, -payment.amount, self._now)

    def _reassign(self, event_id: str, old: str, new: str) -> None:
        self._payments[event_id].owner = new

    def transfer(self, timestamp: int, source: str, target: str, amount: int) -> int | None:
        """Move money at once and return the new source balance, or None if refused."""
        _check_id("source", source)
        _check_id("target", target)
        _check_int("amount", amount, 1)
        self._advance(timestamp)
        if not self._can_transfer(source, target, amount):
            return None
        self._accounts[source].outgoing += amount
        self._change(target, amount, timestamp)
        return self._change(source, -amount, timestamp)

    def top_spenders(self, timestamp: int, n: int) -> list[str]:
        """Return up to n strings "account_id(total_outgoing)", largest total first."""
        _check_int("n", n, 0)
        self._advance(timestamp)
        return self._rank(n)

    def schedule_payment(
        self, timestamp: int, account_id: str, amount: int, delay: int
    ) -> str | None:
        """Plan a withdrawal at timestamp + delay and return its id, or None if refused."""
        _check_id("account_id", account_id)
        _check_int("amount", amount, 1)
        _check_int("delay", delay, 0)
        self._advance(timestamp)
        if account_id not in self._accounts:
            return None
        payment_id = self._enqueue("payment", timestamp + delay)
        self._payments[payment_id] = _Payment(account_id, amount)
        self._accounts[account_id].open_ids.add(payment_id)
        return payment_id

    def cancel_payment(self, timestamp: int, account_id: str, payment_id: str) -> bool:
        """Cancel an open payment of this account. Return False if that is not possible."""
        _check_id("account_id", account_id)
        _check_id("payment_id", payment_id)
        self._advance(timestamp)
        payment = self._payments.get(payment_id)
        if payment is None or payment.owner != account_id:
            return False
        del self._payments[payment_id]
        self._accounts[account_id].open_ids.discard(payment_id)
        return True


class PendingTransferBank(_Ledger):
    """A bank where the receiver must accept each transfer within a time window."""

    def __init__(self, window: int = DAY_SECONDS) -> None:
        _check_int("window", window, 1)
        super().__init__()
        self._window = window
        self._transfers: dict[str, _Transfer] = {}

    def _close(self, transfer_id: str) -> _Transfer:
        """Remove an open transfer from the bank and from both of its accounts."""
        transfer = self._transfers.pop(transfer_id)
        for account_id in (transfer.source, transfer.target):
            self._accounts[account_id].open_ids.discard(transfer_id)
        return transfer

    def _settle(self, event_id: str, due: int) -> None:
        if event_id not in self._transfers:
            return
        transfer = self._close(event_id)
        self._change(transfer.source, transfer.amount, due)

    def _reassign(self, event_id: str, old: str, new: str) -> None:
        transfer = self._transfers[event_id]
        if transfer.source == old:
            transfer.source = new
        elif transfer.target == old:
            transfer.target = new

    def transfer(self, timestamp: int, source: str, target: str, amount: int) -> str | None:
        """Take the money from source and return the transfer id, or None if refused."""
        _check_id("source", source)
        _check_id("target", target)
        _check_int("amount", amount, 1)
        self._advance(timestamp)
        if not self._can_transfer(source, target, amount):
            return None
        self._change(source, -amount, timestamp)
        transfer_id = self._enqueue("transfer", timestamp + self._window)
        self._transfers[transfer_id] = _Transfer(source, target, amount)
        self._accounts[source].open_ids.add(transfer_id)
        self._accounts[target].open_ids.add(transfer_id)
        return transfer_id

    def accept_transfer(self, timestamp: int, account_id: str, transfer_id: str) -> bool:
        """Pay an open transfer to its receiver. Return False if that is not allowed."""
        _check_id("account_id", account_id)
        _check_id("transfer_id", transfer_id)
        self._advance(timestamp)
        transfer = self._transfers.get(transfer_id)
        if transfer is None or transfer.target != account_id:
            return False
        self._close(transfer_id)
        self._accounts[transfer.source].outgoing += transfer.amount
        self._change(account_id, transfer.amount, timestamp)
        return True

    def top_activity(self, timestamp: int, n: int) -> list[str]:
        """Return up to n strings "account_id(total_outgoing)", largest total first."""
        self._advance(timestamp)
        _check_int("n", n, 0)
        return self._rank(n)
