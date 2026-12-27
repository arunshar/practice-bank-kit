"""In-memory bank with transfers, a spending ranking, scheduled payments and user merges.

Accounts are objects, so a waiting payment keeps pointing at the right account after a merge.
The ranking is kept sorted at all times, and waiting payments sit in a min-heap.
"""
from __future__ import annotations

import heapq
from bisect import bisect_left, insort
from dataclasses import dataclass, field
from typing import Any, Iterable, NamedTuple

SUCCESS = "SUCCESS"
FAIL = "FAIL"
SCHEDULED = "SCHEDULED"
EXECUTED = "EXECUTED"
FAILED = "FAILED"
CANCELED = "CANCELED"


class PaymentRecord(NamedTuple):
    """One completed movement of money between two users.

    kind is "TRANSFER" or "PAYMENT". The user ids are the ones in use when the money moved.
    time is the clock at that moment. For a waiting payment it is the planned time, even when
    a later tick runs it.
    """

    time: int
    kind: str
    from_user: str
    to_user: str
    amount: int


def _require_int(name: str, value: int, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


def _require_id(name: str, value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string, got {value!r}")


@dataclass(eq=False)
class _Account:
    """State of one user. merged_into links a replaced account to its successor."""

    name: str
    balance: int = 0
    spent: int = 0
    entries: list[int] = field(default_factory=list)  # increasing positions in the bank log
    merged_into: "_Account | None" = None


@dataclass
class _Payment:
    payer: _Account
    payee: _Account
    amount: int
    status: str = SCHEDULED


def _resolve(account: _Account) -> _Account:
    """Return the live account behind a possibly merged one, compressing the path."""
    root = account
    while root.merged_into is not None:
        root = root.merged_into
    while account.merged_into is not None:
        account.merged_into, account = root, account.merged_into
    return root


# --- the four levels
class BankingSystem:
    """An in-memory bank with transfers, a spending rank, scheduled payments and merges.

    old_ids says what happens to an id that a merge replaces:
    - "delete": the id is unknown afterwards, and add_user can open it again.
    - "freeze": the id stays reserved, and only its history up to the merge can be read.
    - "redirect": the id keeps working and stands for the merged user.
    """

    def __init__(self, old_ids: str = "delete") -> None:
        if old_ids not in ("delete", "freeze", "redirect"):
            raise ValueError(f"old_ids must be 'delete', 'freeze' or 'redirect', got {old_ids!r}")
        self._policy = old_ids
        self._now = 0
        self._live: dict[str, _Account] = {}
        self._retired: dict[str, _Account] = {}  # stays empty under "delete"
        self._rank: list[tuple[int, str]] = []  # sorted (-spent, name), live users only
        self._log: list[PaymentRecord] = []
        self._payments: dict[str, _Payment] = {}
        self._due: list[tuple[int, str]] = []  # heap of (due time, payment id)

    # --- internals
    def _find(self, user_id: str) -> _Account | None:
        user = self._live.get(user_id)
        if user is None and self._policy == "redirect" and user_id in self._retired:
            user = _resolve(self._retired[user_id])
        return user

    def _unrank(self, user: _Account) -> None:
        del self._rank[bisect_left(self._rank, (-user.spent, user.name))]

    def _move(self, kind: str, payer: _Account, payee: _Account, amount: int) -> bool:
        """Move money between two live accounts and log it, or change nothing."""
        if payer.balance < amount:
            return False
        self._unrank(payer)
        payer.balance -= amount
        payer.spent += amount
        payee.balance += amount
        insort(self._rank, (-payer.spent, payer.name))
        position = len(self._log)
        self._log.append(PaymentRecord(self._now, kind, payer.name, payee.name, amount))
        payer.entries.append(position)
        payee.entries.append(position)
        return True

    def _run_due(self, time: int) -> list[tuple[str, str]]:
        """Run every waiting payment with due time <= time, then set the clock to time."""
        done = []
        while self._due and self._due[0][0] <= time:
            due, payment_id = heapq.heappop(self._due)
            payment = self._payments[payment_id]
            if payment.status != SCHEDULED:  # canceled earlier
                continue
            self._now = max(self._now, due)  # log the due time, even when the tick is late
            payer, payee = _resolve(payment.payer), _resolve(payment.payee)
            moved = payer is not payee and self._move("PAYMENT", payer, payee, payment.amount)
            payment.status = EXECUTED if moved else FAILED
            done.append((payment_id, payment.status))
        self._now = time
        return done

    # --- level 1
    def add_user(self, user_id: str) -> str:
        """Open an account with balance 0. Return "SUCCESS", or "FAIL" if the id is taken."""
        _require_id("user_id", user_id)
        if user_id in self._live or user_id in self._retired:
            return FAIL
        self._live[user_id] = _Account(user_id)
        insort(self._rank, (0, user_id))
        return SUCCESS

    def deposit(self, user_id: str, amount: int) -> str:
        """Add amount to the balance. Return "SUCCESS", or "FAIL" if the user is unknown."""
        _require_id("user_id", user_id)
        _require_int("amount", amount, 1)
        user = self._find(user_id)
        if user is None:
            return FAIL
        user.balance += amount
        return SUCCESS

    def transfer(self, from_user: str, to_user: str, amount: int) -> str:
        """Move amount between two different users. Return "SUCCESS", or "FAIL" with no change."""
        _require_id("from_user", from_user)
        _require_id("to_user", to_user)
        _require_int("amount", amount, 1)
        if from_user == to_user:
            return FAIL
        payer, payee = self._find(from_user), self._find(to_user)
        if payer is None or payee is None:
            return FAIL
        return SUCCESS if self._move("TRANSFER", payer, payee, amount) else FAIL

    def get_balance(self, user_id: str) -> int | None:
        """Return the current balance, or None if the user is unknown or frozen."""
        _require_id("user_id", user_id)
        user = self._find(user_id)
        return None if user is None else user.balance

    # --- level 2
    def get_ranking(self, k: int | None = None) -> list[tuple[str, int]]:
        """Return up to k pairs (user id, total spending), largest first, ties by id ascending.

        Return every user when k is None or larger than the number of users.
        """
        if k is not None:
            _require_int("k", k, 0)
        return [(name, -negative) for negative, name in self._rank[:k]]

    # --- level 3
    def schedule_payment(
        self, from_user: str, to_user: str, amount: int, execute_at: int
    ) -> str | None:
        """Plan a payment and return its id: "payment1", "payment2" and so on.

        Return None if a user is unknown or both ids name the same user. A payment whose
        time has already come runs before this method returns.
        """
        _require_id("from_user", from_user)
        _require_id("to_user", to_user)
        _require_int("amount", amount, 1)
        _require_int("execute_at", execute_at, 0)
        payer, payee = self._find(from_user), self._find(to_user)
        if payer is None or payee is None or payer is payee:
            return None
        payment_id = f"payment{len(self._payments) + 1}"
        self._payments[payment_id] = _Payment(payer, payee, amount)
        heapq.heappush(self._due, (execute_at, payment_id))
        self._run_due(self._now)
        return payment_id

    def cancel_payment(self, payment_id: str) -> str:
        """Cancel a waiting payment. Return "SUCCESS", or "FAIL" if it is not waiting."""
        _require_id("payment_id", payment_id)
        payment = self._payments.get(payment_id)
        if payment is None or payment.status != SCHEDULED:
            return FAIL
        payment.status = CANCELED
        return SUCCESS

    def get_payment_status(self, payment_id: str) -> str | None:
        """Return "SCHEDULED", "EXECUTED", "FAILED" or "CANCELED", or None for an unknown id."""
        _require_id("payment_id", payment_id)
        payment = self._payments.get(payment_id)
        return None if payment is None else payment.status

    def tick(self, time: int) -> list[tuple[str, str]]:
        """Move the clock to time and run every payment due by then.

        Return the pairs (payment id, "EXECUTED" or "FAILED") in the order of running.
        """
        _require_int("time", time, self._now)
        return self._run_due(time)

    # --- level 4
    def merge_users(self, user_id1: str, user_id2: str, new_user_id: str) -> str:
        """Join two different users into new_user_id. Return "SUCCESS", or "FAIL" with no change.

        new_user_id must be a free id or one of the two given ids.
        """
        _require_id("user_id1", user_id1)
        _require_id("user_id2", user_id2)
        _require_id("new_user_id", new_user_id)
        first, second = self._find(user_id1), self._find(user_id2)
        if first is None or second is None or first is second:
            return FAIL
        taken = new_user_id in self._live or new_user_id in self._retired
        if taken and new_user_id not in (user_id1, user_id2):
            return FAIL
        merged = _Account(
            new_user_id,
            balance=first.balance + second.balance,
            spent=first.spent + second.spent,
            entries=sorted(set(first.entries) | set(second.entries)),
        )
        for old in (first, second):
            self._unrank(old)
            del self._live[old.name]
            old.merged_into = merged
            if self._policy != "delete":
                self._retired[old.name] = old
        self._live[new_user_id] = merged  # a kept id is found here first
        insort(self._rank, (-merged.spent, new_user_id))
        return SUCCESS

    def get_payment_history(self, user_id: str) -> list[PaymentRecord] | None:
        """Return the completed transfers and payments of a user, oldest first.

        A merged user has the records of both old users, and each record appears once.
        Return None if the user is unknown.
        """
        _require_id("user_id", user_id)
        user = self._find(user_id)
        if user is None:
            user = self._retired.get(user_id)  # only a frozen id gets here
        if user is None:
            return None
        return [self._log[position] for position in user.entries]


# --- streams of operations
_METHODS = {
    "AddUser": "add_user",
    "Deposit": "deposit",
    "Transfer": "transfer",
    "GetBalance": "get_balance",
    "GetRanking": "get_ranking",
    "SchedulePayment": "schedule_payment",
    "CancelPayment": "cancel_payment",
    "GetPaymentStatus": "get_payment_status",
    "Tick": "tick",
    "MergeUsers": "merge_users",
    "GetPaymentHistory": "get_payment_history",
}


def _apply(bank: BankingSystem, name: str, arguments: Iterable[Any]) -> Any:
    if name not in _METHODS:
        raise ValueError(f"unknown operation {name!r}")
    return getattr(bank, _METHODS[name])(*arguments)


def run_operations(operations: Iterable[tuple], old_ids: str = "delete") -> list[Any]:
    """Run operations such as ("Deposit", "A", 100) on a new bank and return all results."""
    bank = BankingSystem(old_ids)
    return [_apply(bank, name, arguments) for name, *arguments in operations]


def run_timed_operations(operations: Iterable[tuple], old_ids: str = "delete") -> list[Any]:
    """Run operations such as (5, "Deposit", "A", 100), where the first item is the time.

    Payments that are due at that time run before the operation. Return all results.
    """
    bank = BankingSystem(old_ids)
    results = []
    for time, name, *arguments in operations:
        bank.tick(time)
        results.append(_apply(bank, name, arguments))
    return results
