"""Account scheduler: timed locks, acquire, and an automatic pick."""

from __future__ import annotations

import heapq
from collections import OrderedDict
from typing import Iterable


def _check_time(value: int, name: str, smallest: int = 0) -> None:
    # bool is a subclass of int, so compare the exact type.
    if type(value) is not int or value < smallest:
        raise ValueError(f"{name} must be an integer of {smallest} or more")


def _check_new_id(account_id: str, known: Iterable[str]) -> None:
    if not isinstance(account_id, str) or not account_id.strip():
        raise ValueError("an account id must be a string with a visible character")
    if account_id in known:
        raise ValueError(f"account {account_id!r} was already added")


class AccountScheduler:
    """Tracks which accounts are locked, until when, and which to use next.

    A lock ends at its end time, so the account is free at that time.
    Bad input, an unknown account, or a `now` that goes back raises ValueError.
    """

    def __init__(self, accounts: Iterable[str] = ()) -> None:
        """Start with the given accounts, all unlocked and unused."""
        self._until: dict[str, int] = {}  # end of the latest lock, 0 if none
        # Sort key for the pick: (0, n) for unused and (1, n) for used accounts.
        self._rank: dict[str, tuple[int, int]] = {}
        self._counter = 0
        self._clock = 0  # largest `now` seen so far

        # Both heaps may hold outdated entries. The two dictionaries above are
        # the truth, and an entry is checked against them when it reaches the top.
        self._ready: list[tuple[tuple[int, int], str]] = []
        self._waiting: list[tuple[int, str]] = []
        for account_id in accounts:
            self.add_account(account_id)

    def add_account(self, account_id: str) -> None:
        """Add one unlocked, unused account."""
        _check_new_id(account_id, self._until)
        self._until[account_id] = 0
        self._rank[account_id] = (0, self._next_number())
        heapq.heappush(self._ready, (self._rank[account_id], account_id))

    # Step 1: track the locks.

    def lock(self, account_id: str, until: int) -> None:
        """Set the end of the account's lock to `until`, replacing any earlier end."""
        self._check_known(account_id)
        _check_time(until, "until")
        self._set_until(account_id, until)

    def is_locked(self, account_id: str, now: int) -> bool:
        """Return True when the account is locked at `now`."""
        self._check_known(account_id)
        self._advance(now)
        return now < self._until[account_id]

    def locked_accounts(self, now: int) -> dict[str, int]:
        """Return the end time of every account that is locked at `now`."""
        self._advance(now)
        return {a: until for a, until in self._until.items() if now < until}

    # Step 2: acquire a named account.

    def acquire(self, account_id: str, now: int, duration: int) -> bool:
        """Lock a free account until `now + duration` and return True.

        Return False and change no lock when the account is locked at `now`.
        """
        self._check_known(account_id)
        _check_time(duration, "duration", smallest=1)
        self._advance(now)
        if now < self._until[account_id]:
            return False
        self._use(account_id, now + duration)
        return True

    # Step 3: pick the account automatically.

    def acquire_any(self, now: int, duration: int) -> str | None:
        """Lock the free account with the oldest last use and return its id.

        Unused accounts come first, in the order they were added.
        Return None when no account is free at `now`.
        """
        _check_time(duration, "duration", smallest=1)
        self._advance(now)
        account_id = self._oldest_free()
        if account_id is not None:
            self._use(account_id, now + duration)
        return account_id

    # Variants 1 and 2.

    def release(self, account_id: str, now: int) -> bool:
        """Free a locked account at `now`. Return False when it is already free."""
        if not self.is_locked(account_id, now):
            return False
        self._set_until(account_id, now)
        return True

    def next_free_time(self, now: int) -> int | None:
        """Return the earliest time from `now` on at which some account is free.

        Return None when there are no accounts.
        """
        self._advance(now)
        if not self._until:
            return None
        if self._oldest_free() is not None:
            return now
        # Every account is locked, so each one has a current entry in _waiting.
        while self._waiting[0][0] != self._until[self._waiting[0][1]]:
            heapq.heappop(self._waiting)
        return self._waiting[0][0]

    # Helpers.

    def _next_number(self) -> int:
        self._counter += 1
        return self._counter

    def _check_known(self, account_id: str) -> None:
        if not isinstance(account_id, str) or account_id not in self._until:
            raise ValueError(f"unknown account {account_id!r}")

    def _advance(self, now: int) -> None:
        _check_time(now, "now")
        if now < self._clock:
            raise ValueError("now must not go back")
        self._clock = now

    def _use(self, account_id: str, until: int) -> None:
        self._rank[account_id] = (1, self._next_number())
        self._set_until(account_id, until)

    def _set_until(self, account_id: str, until: int) -> None:
        self._until[account_id] = until
        heapq.heappush(self._waiting, (until, account_id))
        if len(self._ready) + len(self._waiting) > 4 * len(self._until) + 16:
            self._rebuild()

    def _oldest_free(self) -> str | None:
        """Return the free account with the smallest rank, without using it."""
        # Move every lock that has ended. An entry with another end is outdated.
        while self._waiting and self._waiting[0][0] <= self._clock:
            until, account_id = heapq.heappop(self._waiting)
            if until == self._until[account_id]:
                heapq.heappush(self._ready, (self._rank[account_id], account_id))
        # Drop entries that are outdated or locked. A locked account comes back
        # through _waiting when its lock ends.
        while self._ready:
            rank, account_id = self._ready[0]
            if rank == self._rank[account_id] and self._until[account_id] <= self._clock:
                return account_id
            heapq.heappop(self._ready)
        return None

    def _rebuild(self) -> None:
        """Drop all outdated entries, so the heaps stay in proportion to the pool."""
        self._ready = []
        self._waiting = []
        for account_id, until in self._until.items():
            if until <= self._clock:
                self._ready.append((self._rank[account_id], account_id))
            else:
                self._waiting.append((until, account_id))
        heapq.heapify(self._ready)
        heapq.heapify(self._waiting)


class FixedLengthScheduler:
    """Variant 3: a scheduler in which every lock lasts exactly `duration`.

    The results match AccountScheduler. Bad input, an unknown account, or a
    `now` that goes back raises ValueError.
    """

    def __init__(self, accounts: Iterable[str], duration: int) -> None:
        """Start with the given accounts, all unlocked and unused."""
        _check_time(duration, "duration", smallest=1)
        self._duration = duration
        self._clock = 0
        # Oldest use first. The value is the end of the account's lock.
        self._until: OrderedDict[str, int] = OrderedDict()
        for account_id in accounts:
            _check_new_id(account_id, self._until)
            self._until[account_id] = 0

    def acquire(self, account_id: str, now: int) -> bool:
        """Lock a free account and return True, or return False if it is locked."""
        if not isinstance(account_id, str) or account_id not in self._until:
            raise ValueError(f"unknown account {account_id!r}")
        self._advance(now)
        if now < self._until[account_id]:
            return False
        self._use(account_id, now)
        return True

    def acquire_any(self, now: int) -> str | None:
        """Lock the free account with the oldest last use and return its id.

        Return None when no account is free at `now`.
        """
        self._advance(now)
        if not self._until:
            return None
        account_id = next(iter(self._until))
        # The oldest use also has the earliest end, so one check is enough.
        if now < self._until[account_id]:
            return None
        self._use(account_id, now)
        return account_id

    def _advance(self, now: int) -> None:
        _check_time(now, "now")
        if now < self._clock:
            raise ValueError("now must not go back")
        self._clock = now

    def _use(self, account_id: str, now: int) -> None:
        self._until[account_id] = now + self._duration
        self._until.move_to_end(account_id)
