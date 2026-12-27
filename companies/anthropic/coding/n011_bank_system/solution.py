"""Two in-memory banks: one holds transfers until they are accepted, one pays cashback a day later."""
# Every public method of both classes follows the same three steps:
# 1. Validate the arguments, so a rejected call changes nothing.
# 2. Move the clock and carry out everything that is due by now.
# 3. Answer the call against a state that is now up to date.
from __future__ import annotations

import heapq
from bisect import bisect_right
from collections import deque
from dataclasses import dataclass, field

DAY_MS = 86_400_000
PENDING, ACCEPTED, EXPIRED = "PENDING", "ACCEPTED", "EXPIRED"
IN_PROGRESS, CASHBACK_RECEIVED = "IN_PROGRESS", "CASHBACK_RECEIVED"


def _check_int(name: str, value: int, minimum: int) -> None:
    """Reject bools, non-integers and values below the minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _check_id(name: str, value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")


def _current(account):
    """Follow merges to the account that is open today, and shorten the path on the way."""
    while account.merged_into is not None:
        if account.merged_into.merged_into is not None:
            account.merged_into = account.merged_into.merged_into
        account = account.merged_into
    return account


# ------------------------------------------------ rotation A: held transfers
@dataclass(eq=False)
class _Holder:
    available: int = 0
    held: int = 0  # sum of this account's outgoing transfers that are still pending
    outgoing: dict[int, _Transfer] = field(default_factory=dict)  # those transfers, by number
    ledger: list[tuple[int, int, str, int]] = field(default_factory=list)  # (sequence, time, kind, change)
    merged_into: _Holder | None = None


@dataclass(eq=False)
class _Transfer:
    number: int
    source: _Holder  # account objects, not ids, because an id can be opened again
    target: _Holder
    amount: int
    expires: int | None
    status: str = PENDING


class HeldTransferBank:
    """A bank in which a transfer only reserves money until somebody accepts it."""

    def __init__(self, hold_time: int | None = DAY_MS, deposit_reclaims: bool = False) -> None:
        """Open a bank. hold_time None means no expiry, and deposit_reclaims ends live transfers on deposit."""
        if hold_time is not None:
            _check_int("hold_time", hold_time, 1)
        self._hold_time = hold_time
        self._deposit_reclaims = deposit_reclaims
        self._now = -1
        self._sequence = 0
        self._accounts: dict[str, _Holder] = {}  # open accounts only
        self._transfers: dict[str, _Transfer] = {}  # every transfer ever made
        # Every transfer waits equally long, so expiry times are appended in order.
        self._expiring: deque[_Transfer] = deque()

    def _advance(self, timestamp: int) -> None:
        """Move the clock and release every hold with expiry time <= timestamp."""
        _check_int("timestamp", timestamp, self._now + 1)
        self._now = timestamp
        while self._expiring and self._expiring[0].expires <= timestamp:
            transfer = self._expiring.popleft()
            if transfer.status == PENDING:
                self._release(transfer, transfer.expires)

    def _write(self, account: _Holder, time: int, kind: str, change: int) -> None:
        """Change the available balance and log it, so the ledger always sums to the balance."""
        self._sequence += 1
        account.available += change
        account.ledger.append((self._sequence, time, kind, change))

    def _close(self, transfer: _Transfer, status: str) -> _Holder:
        """End a pending transfer and return the account that sent it."""
        source = _current(transfer.source)
        source.held -= transfer.amount
        del source.outgoing[transfer.number]
        transfer.status = status
        return source

    def _release(self, transfer: _Transfer, time: int) -> None:
        source = self._close(transfer, EXPIRED)
        self._write(source, time, "release", transfer.amount)

    def create_account(self, timestamp: int, account_id: str) -> bool:
        """Return True after opening an empty account, or False if the id is in use."""
        _check_id("account_id", account_id)
        self._advance(timestamp)
        if account_id in self._accounts:
            return False
        self._accounts[account_id] = _Holder()
        return True

    def deposit(self, timestamp: int, account_id: str, amount: int) -> int | None:
        """Return the available balance after adding amount, or None if the account is missing."""
        _check_id("account_id", account_id)
        _check_int("amount", amount, 1)
        self._advance(timestamp)
        account = self._accounts.get(account_id)
        if account is None:
            return None
        if self._deposit_reclaims:
            for number in sorted(account.outgoing):  # a sorted copy, because releasing edits the dict
                self._release(account.outgoing[number], timestamp)
        self._write(account, timestamp, "deposit", amount)
        return account.available

    def withdraw(self, timestamp: int, account_id: str, amount: int) -> int | None:
        """Return the available balance after taking amount out, or None if that is refused."""
        _check_id("account_id", account_id)
        _check_int("amount", amount, 1)
        self._advance(timestamp)
        account = self._accounts.get(account_id)
        if account is None or account.available < amount:
            return None
        self._write(account, timestamp, "withdraw", -amount)
        return account.available

    def _payable(self, timestamp: int, source_id: str, target_id: str,
                 amount: int) -> tuple[_Holder, _Holder] | None:
        """Validate, move the clock and return both accounts, or None if the source cannot send."""
        _check_id("source_id", source_id)
        _check_id("target_id", target_id)
        _check_int("amount", amount, 1)
        self._advance(timestamp)
        source, target = self._accounts.get(source_id), self._accounts.get(target_id)
        if source is None or target is None or source is target or source.available < amount:
            return None
        return source, target

    def transfer_now(self, timestamp: int, source_id: str, target_id: str, amount: int) -> int | None:
        """Return the source's available balance after moving amount at once, or None if refused."""
        pair = self._payable(timestamp, source_id, target_id, amount)
        if pair is None:
            return None
        source, target = pair
        self._write(source, timestamp, "send", -amount)
        self._write(target, timestamp, "receive", amount)
        return source.available

    def transfer(self, timestamp: int, source_id: str, target_id: str, amount: int) -> str | None:
        """Return the new transfer id after putting amount on hold, or None if refused."""
        pair = self._payable(timestamp, source_id, target_id, amount)
        if pair is None:
            return None
        source, target = pair
        expires = None if self._hold_time is None else timestamp + self._hold_time
        transfer = _Transfer(len(self._transfers) + 1, source, target, amount, expires)
        transfer_id = f"transfer{transfer.number}"  # refused transfers use no number
        self._transfers[transfer_id] = transfer
        if expires is not None:
            self._expiring.append(transfer)
        source.held += amount
        source.outgoing[transfer.number] = transfer
        self._write(source, timestamp, "hold", -amount)
        return transfer_id

    def transfer_accept(self, timestamp: int, transfer_id: str) -> bool:
        """Return True after paying a pending transfer to its receiver, or False if it is not pending."""
        _check_id("transfer_id", transfer_id)
        self._advance(timestamp)
        transfer = self._transfers.get(transfer_id)
        if transfer is None or transfer.status != PENDING:
            return False
        self._close(transfer, ACCEPTED)
        self._write(_current(transfer.target), timestamp, "receive", transfer.amount)
        return True

    def get_transfer_status(self, timestamp: int, transfer_id: str) -> str | None:
        """Return PENDING, ACCEPTED or EXPIRED, or None if there is no such transfer."""
        _check_id("transfer_id", transfer_id)
        self._advance(timestamp)
        transfer = self._transfers.get(transfer_id)
        return None if transfer is None else transfer.status

    def get_balances(self, timestamp: int, account_id: str) -> tuple[int, int] | None:
        """Return (available, on hold) for the account, or None if it is missing."""
        _check_id("account_id", account_id)
        self._advance(timestamp)
        account = self._accounts.get(account_id)
        return None if account is None else (account.available, account.held)

    def get_history(self, timestamp: int, account_id: str) -> list[tuple[int, str, int]] | None:
        """Return (time, kind, change of available balance) tuples, oldest first, or None if missing."""
        _check_id("account_id", account_id)
        self._advance(timestamp)
        account = self._accounts.get(account_id)
        if account is None:
            return None
        return [(time, kind, change) for _, time, kind, change in account.ledger]

    def merge_account(self, timestamp: int, from_id: str, into_id: str) -> bool:
        """Return True after moving all of from_id into into_id, or False if that is not allowed."""
        _check_id("from_id", from_id)
        _check_id("into_id", into_id)
        self._advance(timestamp)
        if from_id == into_id or from_id not in self._accounts or into_id not in self._accounts:
            return False
        removed, kept = self._accounts.pop(from_id), self._accounts[into_id]
        kept.available += removed.available
        kept.held += removed.held
        kept.outgoing.update(removed.outgoing)
        # Both ledgers are sorted by sequence number, which also sorts them by time.
        kept.ledger = list(heapq.merge(kept.ledger, removed.ledger))
        removed.ledger, removed.outgoing = [], {}
        removed.merged_into = kept  # transfers that point at the old account now lead to the kept one
        return True


# ------------------------------------------------ rotation B: cashback and top spenders
@dataclass(eq=False)
class _Account:
    times: list[int]  # moments at which the balance changed, strictly increasing
    balances: list[int]  # balances[i] holds from times[i] until the next change
    spent: int = 0
    merged_into: _Account | None = None

    def change(self, time: int, amount: int) -> int:
        """Add amount to the balance at this time and return the new balance."""
        balance = self.balances[-1] + amount
        if self.times[-1] == time:  # the last change at one moment is the one that counts
            self.balances[-1] = balance
        else:
            self.times.append(time)
            self.balances.append(balance)
        return balance


@dataclass(eq=False)
class _Payment:
    account: _Account  # the account that paid, which a later merge can redirect
    cashback: int
    due: int
    received: bool = False


def _add_histories(a: _Account, b: _Account) -> tuple[list[int], list[int]]:
    """Return the history of the sum of two balances. An unopened account counts as 0."""
    times: list[int] = []
    balances: list[int] = []
    i = j = 0
    while i < len(a.times) or j < len(b.times):
        if j == len(b.times) or (i < len(a.times) and a.times[i] <= b.times[j]):
            time = a.times[i]
        else:
            time = b.times[j]
        if i < len(a.times) and a.times[i] == time:
            i += 1
        if j < len(b.times) and b.times[j] == time:
            j += 1
        times.append(time)
        balances.append((a.balances[i - 1] if i else 0) + (b.balances[j - 1] if j else 0))
    return times, balances


class CashbackBank:
    """A bank with transfers, payments with delayed cashback, a spending rank, merges and past balances."""

    def __init__(self, cashback_percent: int = 2, cashback_delay: int = DAY_MS) -> None:
        """cashback_percent is the rate, and cashback_delay is the wait in the unit of the timestamps."""
        _check_int("cashback_percent", cashback_percent, 0)
        _check_int("cashback_delay", cashback_delay, 1)
        if cashback_percent > 100:
            raise ValueError("cashback_percent must be at most 100")
        self._percent = cashback_percent
        self._delay = cashback_delay
        self._now = -1
        self._accounts: dict[str, _Account] = {}  # open accounts only
        self._payments: dict[str, _Payment] = {}  # every payment ever made
        # The clock moves forward and the delay is fixed, so due times are appended in order.
        self._pending: deque[_Payment] = deque()

    def _advance(self, timestamp: int) -> None:
        """Move the clock and credit every cashback with due time <= timestamp."""
        _check_int("timestamp", timestamp, self._now + 1)
        self._now = timestamp
        while self._pending and self._pending[0].due <= timestamp:
            payment = self._pending.popleft()
            # Log the due time. The current call can be much later.
            _current(payment.account).change(payment.due, payment.cashback)
            payment.received = True

    def create_account(self, timestamp: int, account_id: str) -> bool:
        """Return True after opening an account with balance 0, or False if the id is in use."""
        _check_id("account_id", account_id)
        self._advance(timestamp)
        if account_id in self._accounts:
            return False
        self._accounts[account_id] = _Account([timestamp], [0])
        return True

    def deposit(self, timestamp: int, account_id: str, amount: int) -> int | None:
        """Return the balance after adding amount, or None if the account is missing."""
        _check_id("account_id", account_id)
        _check_int("amount", amount, 1)
        self._advance(timestamp)
        account = self._accounts.get(account_id)
        return None if account is None else account.change(timestamp, amount)

    def transfer(self, timestamp: int, source_id: str, target_id: str, amount: int) -> int | None:
        """Return the source balance after the transfer, or None if the transfer is refused."""
        _check_id("source_id", source_id)
        _check_id("target_id", target_id)
        _check_int("amount", amount, 1)
        self._advance(timestamp)
        source, target = self._accounts.get(source_id), self._accounts.get(target_id)
        if source is None or target is None or source is target or source.balances[-1] < amount:
            return None
        source.spent += amount
        target.change(timestamp, amount)
        return source.change(timestamp, -amount)

    def top_spenders(self, timestamp: int, n: int) -> list[str]:
        """Return up to n strings such as "ana(30)", largest outgoing total first and equal totals by id."""
        _check_int("n", n, 0)
        self._advance(timestamp)
        accounts = self._accounts
        best = heapq.nsmallest(n, accounts, key=lambda a: (-accounts[a].spent, a))
        return [f"{a}({accounts[a].spent})" for a in best]

    def pay(self, timestamp: int, account_id: str, amount: int) -> str | None:
        """Return the new payment id, or None if the account is missing or has too little money."""
        _check_id("account_id", account_id)
        _check_int("amount", amount, 1)
        self._advance(timestamp)
        account = self._accounts.get(account_id)
        if account is None or account.balances[-1] < amount:
            return None
        account.change(timestamp, -amount)
        account.spent += amount
        payment = _Payment(account, amount * self._percent // 100, timestamp + self._delay)
        payment_id = f"payment{len(self._payments) + 1}"  # refused payments use no number
        self._payments[payment_id] = payment
        self._pending.append(payment)
        return payment_id

    def get_payment_status(self, timestamp: int, account_id: str, payment: str) -> str | None:
        """Return IN_PROGRESS or CASHBACK_RECEIVED, or None if this account has no such payment."""
        _check_id("account_id", account_id)
        _check_id("payment", payment)
        self._advance(timestamp)
        account = self._accounts.get(account_id)
        record = self._payments.get(payment)
        # Compare account objects, not ids: a deleted id can be opened again.
        if account is None or record is None or _current(record.account) is not account:
            return None
        return CASHBACK_RECEIVED if record.received else IN_PROGRESS

    def merge_accounts(self, timestamp: int, account_id_1: str, account_id_2: str) -> bool:
        """Return True after moving all of account 2 into account 1, or False if that is not allowed."""
        _check_id("account_id_1", account_id_1)
        _check_id("account_id_2", account_id_2)
        self._advance(timestamp)
        if (account_id_1 == account_id_2 or account_id_1 not in self._accounts
                or account_id_2 not in self._accounts):
            return False
        kept, removed = self._accounts[account_id_1], self._accounts.pop(account_id_2)
        kept.times, kept.balances = _add_histories(kept, removed)
        kept.spent += removed.spent
        removed.times, removed.balances = [], []
        removed.merged_into = kept  # old payments and pending cashback now lead to account 1
        return True

    def get_balance(self, timestamp: int, account_id: str, time_at: int) -> int | None:
        """Return the balance the account had at time_at, or None if it did not exist then."""
        _check_id("account_id", account_id)
        _check_int("timestamp", timestamp, self._now + 1)
        _check_int("time_at", time_at, 0)
        if time_at > timestamp:
            raise ValueError("time_at must not be later than timestamp")
        self._advance(timestamp)
        account = self._accounts.get(account_id)
        if account is None:
            return None
        index = bisect_right(account.times, time_at)
        return account.balances[index - 1] if index else None  # index 0 means not opened yet
