"""Reference solution for m062: values that only the current user has."""
from __future__ import annotations

import sys
from typing import Collection, Dict, List, Mapping, Set

_ASCII_DIGITS = frozenset("0123456789")


def values_only_user_has(
    current_user: str, user_values: Mapping[str, Collection[int]]
) -> List[int]:
    """Return the values that current_user owns and no other user owns.

    The result is in ascending order and has no repeats.
    user_values stays unchanged.
    Raise ValueError when current_user is not a key of user_values.
    """
    if current_user not in user_values:
        raise ValueError(f"unknown user: {current_user!r}")
    # Start from a copy of the current user's values and cross out whatever
    # another user also owns. Nothing about the other users is stored.
    remaining = set(user_values[current_user])
    for user, values in user_values.items():
        if not remaining:
            break
        if user != current_user:
            remaining.difference_update(values)
    return sorted(remaining)


def _parse_int(token: str) -> int:
    """Parse an optional minus sign followed by ASCII digits."""
    digits = token[1:] if token.startswith("-") else token
    if not digits or any(ch not in _ASCII_DIGITS for ch in digits):
        raise ValueError(f"not an integer: {token!r}")
    return int(token)


def solve_text(text: str) -> str:
    """Return the output line for input in the text format of the question.

    The values are separated by single spaces, with no final newline.
    Return an empty string when there is no such value.
    Raise ValueError when the text breaks the format or when the current
    user has no line.
    """
    rows = [line.split() for line in text.split("\n")]
    while rows and not rows[-1]:
        rows.pop()
    if len(rows) < 2 or len(rows[0]) != 1 or len(rows[1]) != 1:
        raise ValueError("expected a user name line and a count line")
    current_user = rows[0][0]
    if _parse_int(rows[1][0]) != len(rows) - 2:
        raise ValueError("the number of user lines does not match n")

    user_values: Dict[str, List[int]] = {}
    for row in rows[2:]:
        if len(row) < 2 or _parse_int(row[1]) != len(row) - 2:
            raise ValueError("a user line does not match its own count")
        # Two lines with the same name describe the same user.
        owned = user_values.setdefault(row[0], [])
        owned.extend(_parse_int(token) for token in row[2:])
    return " ".join(map(str, values_only_user_has(current_user, user_values)))


def all_exclusive_values(
    user_values: Mapping[str, Collection[int]]
) -> Dict[str, List[int]]:
    """Return, for every user, the values that only this user owns.

    Each list is in ascending order without repeats. A user with no such
    value gets an empty list. user_values stays unchanged.
    """
    sole_owner: Dict[int, str] = {}
    shared: Set[int] = set()
    for user, values in user_values.items():
        for value in values:
            # setdefault returns the first owner seen. A repeat inside one
            # user's collection returns that same user and changes nothing.
            if sole_owner.setdefault(value, user) != user:
                shared.add(value)

    result: Dict[str, List[int]] = {user: [] for user in user_values}
    for value, user in sole_owner.items():
        if value not in shared:
            result[user].append(value)
    for values in result.values():
        values.sort()
    return result


class ExclusiveValueTracker:
    """Track who owns which values while ownership changes."""

    def __init__(self) -> None:
        """Start with no users and no values."""
        self._owners: Dict[int, Set[str]] = {}
        # _exclusive[user] holds the values whose only owner is user.
        self._exclusive: Dict[str, Set[int]] = {}

    def add(self, user: str, value: int) -> None:
        """Record that user owns value. Adding it again changes nothing."""
        mine = self._exclusive.setdefault(user, set())
        owners = self._owners.setdefault(value, set())
        if user in owners:
            return
        if not owners:
            mine.add(value)
        elif len(owners) == 1:
            (previous,) = owners
            self._exclusive[previous].remove(value)
        owners.add(user)

    def remove(self, user: str, value: int) -> None:
        """Record that user no longer owns value.

        Raise ValueError when user does not own value.
        """
        owners = self._owners.get(value)
        if owners is None or user not in owners:
            raise ValueError(f"{user!r} does not own {value!r}")
        owners.remove(user)
        if not owners:
            self._exclusive[user].remove(value)
            del self._owners[value]
        elif len(owners) == 1:
            (last,) = owners
            self._exclusive[last].add(value)

    def exclusive_values(self, user: str) -> List[int]:
        """Return the values that only user owns now, in ascending order.

        Raise ValueError when user was never added.
        """
        if user not in self._exclusive:
            raise ValueError(f"unknown user: {user!r}")
        return sorted(self._exclusive[user])


def exclusive_values_query() -> str:
    """Return one SQL query that solves the base problem.

    It reads the table user_values(user_id, value) and takes the named
    parameter :current_user. It returns one column in ascending order without
    repeats. Rows with a NULL user or a NULL value are ignored.
    """
    return """
        SELECT DISTINCT mine.value
        FROM user_values AS mine
        WHERE mine.user_id = :current_user
          AND mine.value IS NOT NULL
          AND NOT EXISTS (
              SELECT 1
              FROM user_values AS other
              WHERE other.value = mine.value
                AND other.user_id <> :current_user
          )
        ORDER BY mine.value
    """


if __name__ == "__main__":
    print(solve_text(sys.stdin.read()))
