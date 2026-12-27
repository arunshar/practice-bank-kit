"""Four-level bank: the base problem and the three reported rotations of it."""
# Every public method follows the same three steps:
# 1. Validate the arguments, so a rejected call changes nothing.
# 2. Settle: move the clock and run every event that is due by now, in time order.
# 3. Answer the call against a state that is now up to date.
from __future__ import annotations

import heapq
from bisect import bisect_right
from collections import deque
from dataclasses import dataclass, field

DAY_SECONDS = 86_400

# Payment status in Bank
SCHEDULED = "SCHEDULED"
PROCESSED = "PROCESSED"
CANCELLED = "CANCELLED"
FAILED = "FAILED"

# Cashback status in CashbackWorkspaces
IN_PROGRESS = "IN_PROGRESS"
CASHBACK_RECEIVED = "CASHBACK_RECEIVED"


# ---------------------------------------------------------------- shared helpers
def _check_int(name: str, value: int, minimum: int) -> None:
    """Reject bools, non-integers and values below the minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _check_id(name: str, value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")


@dataclass(eq=False)
class _Account:
    name: str
    first_entry: int  # where this account starts in the log of its id
    balance: int = 0
    total: int = 0    # the number that the ranking uses
    merged_into: _Account | None = None  # set once, when a merge deletes this account


@dataclass(eq=False)
class _Log:
    """Balance changes of one id in time order. A None balance means that the id was deleted."""
    times: list[int] = field(default_factory=list)
    balances: list[int | None] = field(default_factory=list)

    def add(self, time: int, balance: int | None) -> None:
        self.times.append(time)
        self.balances.append(balance)


def _current(account: _Account) -> _Account:
    """Follow merges to the account that is open today, and shorten the path on the way."""
    while account.merged_into is not None:
        if account.merged_into.merged_into is not None:
            account.merged_into = account.merged_into.merged_into
        account = account.merged_into
    return account


class _Ledger:
    """Open accounts, the clock and the balance log. All four banks keep their state here."""

    def __init__(self) -> None:
        self.now = 0
        self.accounts: dict[str, _Account] = {}  # open accounts only
        self.logs: dict[str, _Log] = {}          # every id that was ever open

    def tick(self, timestamp: int) -> None:
        _check_int("timestamp", timestamp, self.now)
        self.now = timestamp

    def open(self, name: str) -> bool:
        if name in self.accounts:
            return False
        log = self.logs.setdefault(name, _Log())
        self.accounts[name] = _Account(name, first_entry=len(log.times))
        log.add(self.now, 0)
        return True

    def move(self, account: _Account, delta: int, time: int) -> None:
        """Change a balance. An event passes its due time, which can be earlier than now."""
        if delta:
            account.balance += delta
            self.logs[account.name].add(time, account.balance)

    def pair(self, source: str, target: str) -> tuple[_Account, _Account] | None:
        """Return both open accounts, or None if one is missing or both are the same."""
        if source == target or source not in self.accounts or target not in self.accounts:
            return None
        return self.accounts[source], self.accounts[target]

    def transfer_now(self, source: str, target: str, amount: int) -> int | None:
        accounts = self.pair(source, target)
        if accounts is None or accounts[0].balance < amount:
            return None
        payer, payee = accounts
        self.move(payer, -amount, self.now)
        self.move(payee, amount, self.now)
        payer.total += amount
        return payer.balance

    def merge(self, id1: str, id2: str) -> bool:
        accounts = self.pair(id1, id2)
        if accounts is None:
            return False
        kept, gone = accounts
        self.move(kept, gone.balance, self.now)
        kept.total += gone.total
        gone.merged_into = kept  # everything that points to gone now leads to kept
        del self.accounts[id2]
        self.logs[id2].add(self.now, None)
        return True

    def rank(self, n: int) -> list[str]:
        """The tie-break lives in this one key: larger total first, then smaller id."""
        accounts = self.accounts
        best = heapq.nsmallest(n, accounts, key=lambda a: (-accounts[a].total, a))
        return [f"{a}({accounts[a].total})" for a in best]

    def check_past(self, timestamp: int, time_at: int) -> None:
        _check_int("timestamp", timestamp, self.now)
        _check_int("time_at", time_at, 0)
        if time_at > timestamp:
            raise ValueError("time_at must not be later than timestamp")

    def balance_at(self, name: str, time_at: int) -> int | None:
        log = self.logs.get(name)
        if log is None:
            return None
        # bisect_right finds the last entry at time_at, so the latest change in an instant wins.
        index = bisect_right(log.times, time_at)
        return log.balances[index - 1] if index else None


# ---------------------------------------------------------------- base problem
@dataclass(eq=False)
class _Payment:
    account: _Account
    amount: int
    status: str = SCHEDULED


class Bank:
    """Base problem: transfers, a spending rank, scheduled payments, merges and past balances."""

    def __init__(self) -> None:
        self._ledger = _Ledger()
        self._payments: dict[str, _Payment] = {}     # every payment, for the status query
        self._due: list[tuple[int, int, str]] = []   # heap of (due time, number, payment id)

    def _settle(self, timestamp: int) -> None:
        self._ledger.tick(timestamp)
        while self._due and self._due[0][0] <= timestamp:
            due, _, payment_id = heapq.heappop(self._due)
            payment = self._payments[payment_id]
            if payment.status != SCHEDULED:  # it was cancelled earlier
                continue
            account = _current(payment.account)
            if account.balance < payment.amount:
                payment.status = FAILED  # no retry
                continue
            self._ledger.move(account, -payment.amount, due)
            account.total += payment.amount
            payment.status = PROCESSED

    def _find(self, account_id: str, payment_id: str) -> _Payment | None:
        account = self._ledger.accounts.get(account_id)
        payment = self._payments.get(payment_id)
        # Compare account objects, not ids: a deleted id can be opened again.
        if account is None or payment is None or _current(payment.account) is not account:
            return None
        return payment

    def create_account(self, timestamp: int, account_id: str) -> bool:
        """Return True after opening an account with balance 0, or False if the id is in use."""
        _check_id("account_id", account_id)
        self._settle(timestamp)
        return self._ledger.open(account_id)

    def deposit(self, timestamp: int, account_id: str, amount: int) -> int | None:
        """Return the balance after adding amount, or None if the account is missing."""
        _check_id("account_id", account_id)
        _check_int("amount", amount, 1)
        self._settle(timestamp)
        account = self._ledger.accounts.get(account_id)
        if account is None:
            return None
        self._ledger.move(account, amount, timestamp)
        return account.balance

    def transfer(self, timestamp: int, source_account_id: str, target_account_id: str,
                 amount: int) -> int | None:
        """Return the source balance after the transfer, or None if the transfer is refused."""
        _check_id("source_account_id", source_account_id)
        _check_id("target_account_id", target_account_id)
        _check_int("amount", amount, 1)
        self._settle(timestamp)
        return self._ledger.transfer_now(source_account_id, target_account_id, amount)

    def top_spenders(self, timestamp: int, n: int) -> list[str]:
        """Return up to n strings such as "ana(30)", largest outgoing total first, ties by id."""
        _check_int("n", n, 0)
        self._settle(timestamp)
        return self._ledger.rank(n)

    def schedule_payment(self, timestamp: int, account_id: str, amount: int,
                         delay: int) -> str | None:
        """Return the id of a new payment due at timestamp + delay, or None if the account is missing."""
        _check_id("account_id", account_id)
        _check_int("amount", amount, 1)
        _check_int("delay", delay, 0)
        self._settle(timestamp)
        account = self._ledger.accounts.get(account_id)
        if account is None:
            return None
        number = len(self._payments) + 1  # a refused call uses no number
        payment_id = f"payment{number}"
        self._payments[payment_id] = _Payment(account, amount)
        heapq.heappush(self._due, (timestamp + delay, number, payment_id))
        return payment_id

    def cancel_payment(self, timestamp: int, account_id: str, payment_id: str) -> bool:
        """Return True after cancelling a waiting payment of this account, otherwise False."""
        _check_id("account_id", account_id)
        _check_id("payment_id", payment_id)
        self._settle(timestamp)
        payment = self._find(account_id, payment_id)
        if payment is None or payment.status != SCHEDULED:
            return False
        payment.status = CANCELLED  # the heap entry is skipped when it comes up
        return True

    def get_payment_status(self, timestamp: int, account_id: str, payment_id: str) -> str | None:
        """Return the status of a payment of this account, or None if it has no such payment."""
        _check_id("account_id", account_id)
        _check_id("payment_id", payment_id)
        self._settle(timestamp)
        payment = self._find(account_id, payment_id)
        return None if payment is None else payment.status

    def merge_accounts(self, timestamp: int, id1: str, id2: str) -> bool:
        """Return True after moving everything from id2 into id1 and deleting id2, otherwise False."""
        _check_id("id1", id1)
        _check_id("id2", id2)
        self._settle(timestamp)
        return self._ledger.merge(id1, id2)

    def get_balance(self, timestamp: int, account_id: str, time_at: int) -> int | None:
        """Return the balance the id had at time_at, or None if it was not open then."""
        _check_id("account_id", account_id)
        self._ledger.check_past(timestamp, time_at)
        self._settle(timestamp)
        return self._ledger.balance_at(account_id, time_at)


# ---------------------------------------------------------------- variant 1
@dataclass(eq=False)
class _HeldTransfer:
    source: _Account
    target: _Account
    amount: int
    due: int
    waiting: bool = True


class ActivityBank:
    """Variant 1: payments with no receiver, an activity rank, and transfers that need acceptance."""

    def __init__(self, window: int = DAY_SECONDS) -> None:
        _check_int("window", window, 1)
        self._window = window
        self._ledger = _Ledger()
        self._transfers: dict[str, _HeldTransfer] = {}
        # The window is fixed and the clock never goes back, so due times arrive in order.
        self._queue: deque[_HeldTransfer] = deque()

    def _settle(self, timestamp: int) -> None:
        self._ledger.tick(timestamp)
        while self._queue and self._queue[0].due <= timestamp:
            held = self._queue.popleft()
            if held.waiting:  # expired: the money goes back and is not activity
                held.waiting = False
                self._ledger.move(_current(held.source), held.amount, held.due)

    def create_account(self, timestamp: int, account_id: str) -> bool:
        """Return True after opening an account with balance 0, or False if the id is in use."""
        _check_id("account_id", account_id)
        self._settle(timestamp)
        return self._ledger.open(account_id)

    def _change(self, timestamp: int, account_id: str, amount: int, sign: int) -> int | None:
        _check_id("account_id", account_id)
        _check_int("amount", amount, 1)
        self._settle(timestamp)
        account = self._ledger.accounts.get(account_id)
        if account is None or account.balance + sign * amount < 0:
            return None
        self._ledger.move(account, sign * amount, timestamp)
        account.total += amount  # money in and money out both count as activity
        return account.balance

    def deposit(self, timestamp: int, account_id: str, amount: int) -> int | None:
        """Return the balance after adding amount, or None if the account is missing."""
        return self._change(timestamp, account_id, amount, +1)

    def pay(self, timestamp: int, account_id: str, amount: int) -> int | None:
        """Return the balance after taking amount out, or None if the payment is refused."""
        return self._change(timestamp, account_id, amount, -1)

    def top_activity(self, timestamp: int, n: int) -> list[str]:
        """Return up to n strings such as "ana(30)", largest activity first, ties by id."""
        _check_int("n", n, 0)
        self._settle(timestamp)
        return self._ledger.rank(n)

    def transfer(self, timestamp: int, source_account_id: str, target_account_id: str,
                 amount: int) -> str | None:
        """Return the id of a new transfer after holding the amount, or None if it is refused."""
        _check_id("source_account_id", source_account_id)
        _check_id("target_account_id", target_account_id)
        _check_int("amount", amount, 1)
        self._settle(timestamp)
        accounts = self._ledger.pair(source_account_id, target_account_id)
        if accounts is None or accounts[0].balance < amount:
            return None
        self._ledger.move(accounts[0], -amount, timestamp)
        held = _HeldTransfer(*accounts, amount, timestamp + self._window)
        transfer_id = f"transfer{len(self._transfers) + 1}"
        self._transfers[transfer_id] = held
        self._queue.append(held)
        return transfer_id

    def accept_transfer(self, timestamp: int, account_id: str, transfer_id: str) -> bool:
        """Return True after paying a waiting transfer to its receiver account_id, otherwise False."""
        _check_id("account_id", account_id)
        _check_id("transfer_id", transfer_id)
        self._settle(timestamp)
        account = self._ledger.accounts.get(account_id)
        held = self._transfers.get(transfer_id)
        if (account is None or held is None or not held.waiting
                or _current(held.target) is not account):
            return False
        held.waiting = False
        self._ledger.move(account, held.amount, timestamp)
        account.total += held.amount
        _current(held.source).total += held.amount
        return True

    def merge_accounts(self, timestamp: int, id1: str, id2: str) -> bool:
        """Return True after moving everything from id2 into id1 and deleting id2, otherwise False."""
        _check_id("id1", id1)
        _check_id("id2", id2)
        self._settle(timestamp)
        return self._ledger.merge(id1, id2)

    def get_balance(self, timestamp: int, account_id: str, time_at: int) -> int | None:
        """Return the balance the id had at time_at, or None if it was not open then."""
        _check_id("account_id", account_id)
        self._ledger.check_past(timestamp, time_at)
        self._settle(timestamp)
        return self._ledger.balance_at(account_id, time_at)


# ---------------------------------------------------------------- variant 2
@dataclass(eq=False)
class _PlannedTransfer:
    source: _Account
    target: _Account
    amount: int


class ScheduledWorkspaces:
    """Variant 2: workspace credits, scheduled transfers, and a merge that cancels them."""

    def __init__(self) -> None:
        self._ledger = _Ledger()
        self._planned: dict[str, _PlannedTransfer] = {}  # waiting transfers
        self._due: list[tuple[int, int, str]] = []       # heap of (run time, number, id)
        self._created = 0

    @staticmethod
    def _alive(plan: _PlannedTransfer) -> bool:
        """A merge that retires either side has cancelled the transfer."""
        return plan.source.merged_into is None and plan.target.merged_into is None

    def _settle(self, timestamp: int) -> None:
        self._ledger.tick(timestamp)
        while self._due and self._due[0][0] <= timestamp:
            run_at, _, transfer_id = heapq.heappop(self._due)
            plan = self._planned.pop(transfer_id, None)
            if plan is None or not self._alive(plan) or plan.source.balance < plan.amount:
                continue
            self._ledger.move(plan.source, -plan.amount, run_at)
            self._ledger.move(plan.target, plan.amount, run_at)
            plan.source.total += plan.amount

    def create_workspace(self, timestamp: int, workspace_id: str) -> bool:
        """Return True after opening the id with 0 credits, or False if the id is in use."""
        _check_id("workspace_id", workspace_id)
        self._settle(timestamp)
        return self._ledger.open(workspace_id)

    def add_credits(self, timestamp: int, workspace_id: str, amount: int) -> int | None:
        """Return the balance after adding amount, or None if the id is missing."""
        _check_id("workspace_id", workspace_id)
        _check_int("amount", amount, 1)
        self._settle(timestamp)
        workspace = self._ledger.accounts.get(workspace_id)
        if workspace is None:
            return None
        self._ledger.move(workspace, amount, timestamp)
        return workspace.balance

    def transfer_credits(self, timestamp: int, source_id: str, target_id: str,
                         amount: int) -> int | None:
        """Return the source balance after the transfer, or None if the transfer is refused."""
        _check_id("source_id", source_id)
        _check_id("target_id", target_id)
        _check_int("amount", amount, 1)
        self._settle(timestamp)
        return self._ledger.transfer_now(source_id, target_id, amount)

    def top_workspaces(self, timestamp: int, k: int) -> list[str]:
        """Return up to k strings such as "ana(30)", largest outgoing total first, ties by id."""
        _check_int("k", k, 0)
        self._settle(timestamp)
        return self._ledger.rank(k)

    def schedule_transfer(self, timestamp: int, source_id: str, target_id: str, amount: int,
                          run_at: int) -> str | None:
        """Return the id of a new transfer that runs at run_at, or None if it is refused."""
        _check_id("source_id", source_id)
        _check_id("target_id", target_id)
        _check_int("amount", amount, 1)
        _check_int("timestamp", timestamp, self._ledger.now)
        _check_int("run_at", run_at, timestamp + 1)
        self._settle(timestamp)
        accounts = self._ledger.pair(source_id, target_id)
        if accounts is None:
            return None
        self._created += 1
        transfer_id = f"transfer{self._created}"
        self._planned[transfer_id] = _PlannedTransfer(*accounts, amount)
        heapq.heappush(self._due, (run_at, self._created, transfer_id))
        return transfer_id

    def cancel_transfer(self, timestamp: int, source_id: str, transfer_id: str) -> bool:
        """Return True after cancelling a waiting transfer out of source_id, otherwise False."""
        _check_id("source_id", source_id)
        _check_id("transfer_id", transfer_id)
        self._settle(timestamp)
        plan = self._planned.get(transfer_id)
        if (plan is None or not self._alive(plan)
                or self._ledger.accounts.get(source_id) is not plan.source):
            return False
        del self._planned[transfer_id]
        return True

    def merge_workspaces(self, timestamp: int, id1: str, id2: str) -> bool:
        """Return True after id1 takes the credits of id2 and id2 is retired, otherwise False."""
        _check_id("id1", id1)
        _check_id("id2", id2)
        self._settle(timestamp)  # due transfers run before the merge cancels the rest
        return self._ledger.merge(id1, id2)

    def balance_history(self, timestamp: int, workspace_id: str) -> list[tuple[int, int]] | None:
        """Return the list of (timestamp, balance) pairs of an open id, or None if it is not open."""
        _check_id("workspace_id", workspace_id)
        self._settle(timestamp)
        workspace = self._ledger.accounts.get(workspace_id)
        if workspace is None:
            return None
        log, start = self._ledger.logs[workspace_id], workspace.first_entry
        # A dict keeps the last balance of each instant and preserves the time order.
        return list(dict(zip(log.times[start:], log.balances[start:])).items())


# ---------------------------------------------------------------- variant 3
@dataclass(eq=False)
class _Spend:
    account: _Account
    cashback: int
    due: int
    received: bool = False


class CashbackWorkspaces:
    """Variant 3: workspace credits where each spend earns cashback one delay later."""

    def __init__(self, cashback_percent: int = 2, cashback_delay: int = DAY_SECONDS) -> None:
        _check_int("cashback_percent", cashback_percent, 0)
        _check_int("cashback_delay", cashback_delay, 1)
        if cashback_percent > 100:
            raise ValueError("cashback_percent must be at most 100")
        self._percent = cashback_percent
        self._delay = cashback_delay
        self._ledger = _Ledger()
        self._spends: dict[str, _Spend] = {}
        self._queue: deque[_Spend] = deque()  # due times arrive in order, as in variant 1

    def _settle(self, timestamp: int) -> None:
        self._ledger.tick(timestamp)
        while self._queue and self._queue[0].due <= timestamp:
            spend = self._queue.popleft()
            self._ledger.move(_current(spend.account), spend.cashback, spend.due)
            spend.received = True

    def create_workspace(self, timestamp: int, workspace_id: str) -> bool:
        """Return True after opening the id with 0 credits, or False if the id is in use."""
        _check_id("workspace_id", workspace_id)
        self._settle(timestamp)
        return self._ledger.open(workspace_id)

    def add_credits(self, timestamp: int, workspace_id: str, amount: int) -> int | None:
        """Return the balance after adding amount, or None if the id is missing."""
        _check_id("workspace_id", workspace_id)
        _check_int("amount", amount, 1)
        self._settle(timestamp)
        workspace = self._ledger.accounts.get(workspace_id)
        if workspace is None:
            return None
        self._ledger.move(workspace, amount, timestamp)
        return workspace.balance

    def transfer_credits(self, timestamp: int, source_id: str, target_id: str,
                         amount: int) -> int | None:
        """Return the source balance after the transfer, or None if the transfer is refused."""
        _check_id("source_id", source_id)
        _check_id("target_id", target_id)
        _check_int("amount", amount, 1)
        self._settle(timestamp)
        return self._ledger.transfer_now(source_id, target_id, amount)

    def top_workspaces(self, timestamp: int, k: int) -> list[str]:
        """Return up to k strings such as "ana(30)", largest outgoing total first, ties by id."""
        _check_int("k", k, 0)
        self._settle(timestamp)
        return self._ledger.rank(k)

    def spend(self, timestamp: int, workspace_id: str, amount: int) -> str | None:
        """Return the new transaction id, or None if the spend is refused."""
        _check_id("workspace_id", workspace_id)
        _check_int("amount", amount, 1)
        self._settle(timestamp)
        workspace = self._ledger.accounts.get(workspace_id)
        if workspace is None or workspace.balance < amount:
            return None
        self._ledger.move(workspace, -amount, timestamp)
        workspace.total += amount
        record = _Spend(workspace, amount * self._percent // 100, timestamp + self._delay)
        transaction_id = f"transaction{len(self._spends) + 1}"
        self._spends[transaction_id] = record
        self._queue.append(record)
        return transaction_id

    def get_cashback_status(self, timestamp: int, workspace_id: str,
                            transaction_id: str) -> str | None:
        """Return IN_PROGRESS or CASHBACK_RECEIVED, or None if the id has no such transaction."""
        _check_id("workspace_id", workspace_id)
        _check_id("transaction_id", transaction_id)
        self._settle(timestamp)
        workspace = self._ledger.accounts.get(workspace_id)
        record = self._spends.get(transaction_id)
        if workspace is None or record is None or _current(record.account) is not workspace:
            return None
        return CASHBACK_RECEIVED if record.received else IN_PROGRESS

    def merge_workspaces(self, timestamp: int, id1: str, id2: str) -> bool:
        """Return True after moving everything from id2 into id1 and deleting id2, otherwise False."""
        _check_id("id1", id1)
        _check_id("id2", id2)
        self._settle(timestamp)
        return self._ledger.merge(id1, id2)

    def get_balance(self, timestamp: int, workspace_id: str, time_at: int) -> int | None:
        """Return the balance the id had at time_at, or None if it was not open then."""
        _check_id("workspace_id", workspace_id)
        self._ledger.check_past(timestamp, time_at)
        self._settle(timestamp)
        return self._ledger.balance_at(workspace_id, time_at)
