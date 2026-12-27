"""Reference solution for a032: earliest user who visited exactly once."""

from __future__ import annotations

import heapq
from collections import OrderedDict
from itertools import islice
from typing import Optional


def _check_user(user: str) -> None:
    if not isinstance(user, str) or not user:
        raise ValueError("user must be a non-empty string")


def _check_int(value: int, name: str) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")


def _check_count(count: int) -> None:
    _check_int(count, "count")
    if count < 0:
        raise ValueError("count must not be negative")


class VisitLog:
    """Logins that arrive in time order."""

    def __init__(self) -> None:
        # Every user ever recorded.
        self._seen: set[str] = set()
        # Users with exactly one login, in login order. The values are unused.
        self._once: OrderedDict[str, None] = OrderedDict()

    def record_login(self, user: str) -> None:
        """Store one login by user.

        Raise ValueError if user is not a non-empty string.
        """
        _check_user(user)
        if user not in self._seen:
            self._seen.add(user)
            self._once[user] = None  # joins at the back
        else:
            # The second login removes the user. Later logins find nothing.
            self._once.pop(user, None)

    def earliest_single_visit_user(self) -> Optional[str]:
        """Return the earliest user with exactly one login, or None."""
        return next(iter(self._once), None)

    def earliest_single_visit_users(self, count: int) -> list[str]:
        """Return up to count users with exactly one login, earliest first.

        Raise ValueError if count is negative or not an integer.
        """
        _check_count(count)
        # min() also keeps a huge count inside the range islice accepts.
        return list(islice(self._once, min(count, len(self._once))))


class TimestampedVisitLog:
    """Logins that carry a timestamp and can arrive in any order."""

    def __init__(self) -> None:
        self._seen: set[str] = set()
        self._repeated: set[str] = set()
        # One (timestamp, arrival number, user) entry per user, made at the
        # first recorded login. Entries of repeated users are dropped lazily.
        self._heap: list[tuple[int, int, str]] = []

    def record_login(self, user: str, timestamp: int) -> None:
        """Store one login by user at timestamp.

        Raise ValueError if user is not a non-empty string or timestamp is
        not an integer.
        """
        _check_user(user)
        _check_int(timestamp, "timestamp")
        if user in self._seen:
            self._repeated.add(user)
            return
        # The number of users seen so far grows by one per entry, so it is a
        # unique arrival number that breaks timestamp ties.
        heapq.heappush(self._heap, (timestamp, len(self._seen), user))
        self._seen.add(user)

    def _drop_repeated_from_top(self) -> None:
        while self._heap and self._heap[0][2] in self._repeated:
            heapq.heappop(self._heap)

    def earliest_single_visit_user(self) -> Optional[str]:
        """Return the user with the smallest timestamp among the users with
        exactly one login, or None.

        The login that was recorded first wins a timestamp tie.
        """
        self._drop_repeated_from_top()
        return self._heap[0][2] if self._heap else None

    def earliest_single_visit_users(self, count: int) -> list[str]:
        """Return up to count users with exactly one login, ordered by
        timestamp and then by recording order.

        Raise ValueError if count is negative or not an integer.
        """
        _check_count(count)
        taken: list[tuple[int, int, str]] = []
        while len(taken) < count:
            self._drop_repeated_from_top()
            if not self._heap:
                break
            taken.append(heapq.heappop(self._heap))
        # A query must not change the log, so the entries go back.
        for entry in taken:
            heapq.heappush(self._heap, entry)
        return [user for _, _, user in taken]
