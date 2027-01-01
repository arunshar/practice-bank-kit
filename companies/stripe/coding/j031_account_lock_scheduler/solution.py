"""Account scheduler: timed locks, acquire, and an automatic pick."""

from __future__ import annotations

import heapq
import math
from collections import OrderedDict
from typing import Hashable, Iterable, Mapping, Union

AccountId = Union[int, str]


def _check_int(value: object, name: str, smallest: int = 0) -> None:
    # bool is a subclass of int, so compare the exact type.
    if type(value) is not int or value < smallest:
        raise ValueError(f"{name} must be an integer of {smallest} or more: {value!r}")


def _starting_locks(
    accounts: Iterable[AccountId], locked_until: Mapping[AccountId, int] | None
) -> OrderedDict[AccountId, int]:
    """Return the end of each account's lock, in the order of the account list."""
    given = {} if locked_until is None else dict(locked_until)
    result: OrderedDict[AccountId, int] = OrderedDict()
    for account_id in accounts:
        # The exact types keep out bool, and a float that is equal to an int.
        blank = type(account_id) is str and not account_id.strip()
        if type(account_id) not in (int, str) or blank:
            raise ValueError(f"bad account id: {account_id!r}")
        if account_id in result:
            raise ValueError(f"repeated account id: {account_id!r}")
        until = given.pop(account_id, 0)
        _check_int(until, "the end of a lock")
        result[account_id] = until
    if given:
        raise ValueError(f"locks for unknown accounts: {list(given)!r}")
    return result


class AccountScheduler:
    """Tracks which accounts are locked, until when, and which one to use next.

    An account is available at t when its lock ends at t or earlier.
    Bad input or an unknown account raises ValueError and changes nothing.
    """

    def __init__(
        self,
        accounts: Iterable[AccountId],
        locked_until: Mapping[AccountId, int] | None = None,
    ) -> None:
        """Start with the given accounts. One that is not in locked_until is unlocked."""
        # Invariant: the keys are in use order. Accounts that were never used come
        # first, in list order, and the most recently used account is the last key.
        self._until = _starting_locks(accounts, locked_until)
        self._time = 0  # the t of the latest query

    # Base problem.

    def is_available(self, account_id: AccountId, t: int) -> bool:
        """Return True when the account has no lock at t. This also sets the current time."""
        self._check_known(account_id)
        _check_int(t, "t")
        self._set_time(t)
        return self._until[account_id] <= t

    # Follow-ups 1 and 2.

    def acquire(
        self, account_id: AccountId | None = None, duration: int | None = None
    ) -> AccountId | None:
        """Lock an account from the current time for duration, and return its id.

        Without an account_id, take the available account with the oldest last use.
        Return None and change nothing when no suitable account is available.
        """
        _check_int(duration, "duration", smallest=1)
        if account_id is None:
            account_id = self._oldest_available()
            if account_id is None:
                return None
        else:
            self._check_known(account_id)
            if self._until[account_id] > self._time:
                return None
        self._record_use(account_id, self._time + duration)
        return account_id

    # Variant 3.

    def release(self, account_id: AccountId) -> bool:
        """End the account's lock at the current time. Return False if it is available."""
        self._check_known(account_id)
        if self._until[account_id] <= self._time:
            return False
        self._change_end(account_id, self._time)
        return True

    def locked_accounts(self) -> dict[AccountId, int]:
        """Return the end of the lock of every account that is locked at the current time."""
        return {a: until for a, until in self._until.items() if until > self._time}

    def next_free_time(self) -> int | None:
        """Return the earliest time, now or later, at which some account is available.

        Return None when there are no accounts.
        """
        if not self._until:
            return None
        return max(self._time, min(self._until.values()))

    # Helpers. The subclasses below replace some of them.

    def _check_known(self, account_id: object) -> None:
        # The type check comes first, because True == 1 and 1.0 == 1 in a dict.
        if type(account_id) not in (int, str) or account_id not in self._until:
            raise ValueError(f"unknown account: {account_id!r}")

    def _set_time(self, t: int) -> None:
        self._time = t

    def _oldest_available(self) -> AccountId | None:
        for account_id, until in self._until.items():
            if until <= self._time:
                return account_id
        return None

    def _record_use(self, account_id: AccountId, until: int) -> None:
        self._until[account_id] = until
        self._until.move_to_end(account_id)

    def _change_end(self, account_id: AccountId, until: int) -> None:
        self._until[account_id] = until


class LargePoolScheduler(AccountScheduler):
    """Variant 1: the same results as AccountScheduler, for a large pool."""

    def __init__(
        self,
        accounts: Iterable[AccountId],
        locked_until: Mapping[AccountId, int] | None = None,
    ) -> None:
        super().__init__(accounts, locked_until)
        self._rebuild()

    # Slots 0, 1, 2, ... follow the use order. An account owns one slot, and a use
    # moves it to the next empty slot. _low is a binary tree in an array. Its leaves
    # hold the end of the lock in each slot, and every parent holds the smaller child.

    def _rebuild(self) -> None:
        """Give the accounts the first slots, oldest use first."""
        self._size = 1
        while self._size < 2 * len(self._until) + 2:
            self._size *= 2
        self._slot: dict[AccountId, int] = {}
        self._owner: list[AccountId | None] = [None] * self._size
        self._low: list[float] = [math.inf] * (2 * self._size)
        for slot, (account_id, until) in enumerate(self._until.items()):
            self._slot[account_id] = slot
            self._owner[slot] = account_id
            self._low[self._size + slot] = until
        for node in range(self._size - 1, 0, -1):
            self._low[node] = min(self._low[2 * node], self._low[2 * node + 1])
        self._next_slot = len(self._until)

    def _write(self, slot: int, until: float) -> None:
        node = self._size + slot
        self._low[node] = until
        while node > 1:
            node //= 2
            self._low[node] = min(self._low[2 * node], self._low[2 * node + 1])

    def _oldest_available(self) -> AccountId | None:
        if self._low[1] > self._time:
            return None
        node = 1
        while node < self._size:
            node *= 2
            if self._low[node] > self._time:
                node += 1  # Nothing on the left is available, so the right side has one.
        return self._owner[node - self._size]

    def _record_use(self, account_id: AccountId, until: int) -> None:
        super()._record_use(account_id, until)
        if self._next_slot == self._size:
            self._rebuild()  # This already reads the new use order.
            return
        self._write(self._slot[account_id], math.inf)
        self._slot[account_id] = self._next_slot
        self._owner[self._next_slot] = account_id
        self._write(self._next_slot, until)
        self._next_slot += 1

    def _change_end(self, account_id: AccountId, until: int) -> None:
        super()._change_end(account_id, until)
        self._write(self._slot[account_id], until)

    def next_free_time(self) -> int | None:
        """Return the earliest time, now or later, at which some account is available.

        Return None when there are no accounts.
        """
        if not self._until:
            return None
        return max(self._time, int(self._low[1]))


class ForwardTimeScheduler:
    """Variant 2: the same results as AccountScheduler when t never goes back.

    Bad input, an unknown account or a t that goes back raises ValueError.
    """

    def __init__(
        self,
        accounts: Iterable[AccountId],
        locked_until: Mapping[AccountId, int] | None = None,
    ) -> None:
        """Start with the given accounts. One that is not in locked_until is unlocked."""
        self._until: dict[AccountId, int] = _starting_locks(accounts, locked_until)
        # A lower rank means an older use. Unused accounts are ranked by list order.
        self._rank = {account_id: i for i, account_id in enumerate(self._until)}
        self._next_rank = len(self._rank)
        self._time = 0
        # Every account has one entry (end, rank, id) in _locked or one current entry
        # (rank, id) in _free. _free may also hold entries with an outdated rank.
        self._locked = [(u, self._rank[a], a) for a, u in self._until.items()]
        heapq.heapify(self._locked)
        self._free: list[tuple[int, AccountId]] = []

    def is_available(self, account_id: AccountId, t: int) -> bool:
        """Return True when the account has no lock at t. This also sets the current time."""
        self._check_known(account_id)
        _check_int(t, "t", smallest=self._time)
        self._time = t
        return self._until[account_id] <= t

    def acquire(
        self, account_id: AccountId | None = None, duration: int | None = None
    ) -> AccountId | None:
        """Lock an account from the current time for duration, and return its id.

        Without an account_id, take the available account with the oldest last use.
        Return None and change nothing when no suitable account is available.
        """
        _check_int(duration, "duration", smallest=1)
        if account_id is not None:
            self._check_known(account_id)
            if self._until[account_id] > self._time:
                return None
        while self._locked and self._locked[0][0] <= self._time:
            _, rank, unlocked = heapq.heappop(self._locked)
            heapq.heappush(self._free, (rank, unlocked))
        if account_id is None:
            while self._free and account_id is None:
                rank, candidate = heapq.heappop(self._free)
                if rank == self._rank[candidate]:
                    account_id = candidate
            if account_id is None:
                return None
        self._rank[account_id] = self._next_rank
        self._next_rank += 1
        self._until[account_id] = self._time + duration
        heapq.heappush(
            self._locked, (self._until[account_id], self._rank[account_id], account_id)
        )
        if len(self._free) > 2 * len(self._until):
            self._free = [(r, a) for r, a in self._free if r == self._rank[a]]
            heapq.heapify(self._free)
        return account_id

    def _check_known(self, account_id: object) -> None:
        if type(account_id) not in (int, str) or account_id not in self._until:
            raise ValueError(f"unknown account: {account_id!r}")


class FixedLengthScheduler:
    """Variant 4: every lock lasts exactly `duration`, and t never goes back.

    All accounts start unlocked. Bad input, an unknown account or a t that goes
    back raises ValueError.
    """

    def __init__(self, accounts: Iterable[AccountId], duration: int) -> None:
        """Start with the given accounts, all unlocked and unused."""
        _check_int(duration, "duration", smallest=1)
        self._duration = duration
        self._time = 0
        self._until = _starting_locks(accounts, None)  # Oldest use first.

    def is_available(self, account_id: AccountId, t: int) -> bool:
        """Return True when the account has no lock at t. This also sets the current time."""
        self._check_known(account_id)
        _check_int(t, "t", smallest=self._time)
        self._time = t
        return self._until[account_id] <= t

    def acquire(self, account_id: AccountId | None = None) -> AccountId | None:
        """Lock an account from the current time, and return its id.

        Without an account_id, take the available account with the oldest last use.
        Return None and change nothing when no suitable account is available.
        """
        if account_id is not None:
            self._check_known(account_id)
        elif self._until:
            # The oldest use also has the earliest end, so one check is enough.
            account_id = next(iter(self._until))
        if account_id is None or self._until[account_id] > self._time:
            return None
        self._until[account_id] = self._time + self._duration
        self._until.move_to_end(account_id)
        return account_id

    def _check_known(self, account_id: object) -> None:
        if type(account_id) not in (int, str) or account_id not in self._until:
            raise ValueError(f"unknown account: {account_id!r}")


class _Node:
    __slots__ = ("key", "value", "left", "right")

    def __init__(self, key: Hashable = None, value: object = None) -> None:
        self.key = key
        self.value = value
        self.left = self
        self.right = self


class LRUCache:
    """Variant 5: a store of fixed size that drops the least recently used key."""

    def __init__(self, capacity: int) -> None:
        """Start empty. Raise ValueError for a capacity below 1."""
        _check_int(capacity, "capacity", smallest=1)
        self._capacity = capacity
        self._nodes: dict[Hashable, _Node] = {}
        # The nodes form a line from the oldest to the newest use between two
        # dummy nodes, so an insert or a removal never meets a missing neighbor.
        self._first = _Node()
        self._last = _Node()
        self._first.right = self._last
        self._last.left = self._first

    def get(self, key: Hashable) -> object:
        """Return the value of the key, or -1 when it is absent. A hit is a use."""
        node = self._nodes.get(key)
        if node is None:
            return -1
        self._unlink(node)
        self._append(node)
        return node.value

    def put(self, key: Hashable, value: object) -> None:
        """Store the value. This is a use, and a new key may push out the oldest one."""
        node = self._nodes.get(key)
        if node is None:
            if len(self._nodes) == self._capacity:
                oldest = self._first.right
                self._unlink(oldest)
                del self._nodes[oldest.key]  # This is why a node stores its key.
            node = self._nodes[key] = _Node(key, value)
        else:
            node.value = value
            self._unlink(node)
        self._append(node)

    def _unlink(self, node: _Node) -> None:
        node.left.right = node.right
        node.right.left = node.left

    def _append(self, node: _Node) -> None:
        before = self._last.left
        before.right = node
        node.left = before
        node.right = self._last
        self._last.left = node
