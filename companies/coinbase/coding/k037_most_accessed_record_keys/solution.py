"""In-memory database that reports its most used keys.

Class map:
- Database: the base problem.
- FrequentQueryDatabase: the same answers, for a workload that queries often.
- StoredKeyDatabase: only keys that hold a record are counted and ranked.
- run_commands: the base problem driven by a list of commands.
"""
from __future__ import annotations

import heapq
from bisect import bisect_left, insort

_ASCII_DIGITS = frozenset("0123456789")


def _check_name(label: str, value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a non-empty string, got {value!r}")


def _check_n(n: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        raise ValueError(f"n must be a positive integer, got {n!r}")


class Database:
    """A store of string values addressed by key and field, with a use count per key."""

    def __init__(self) -> None:
        self._records: dict[str, dict[str, str]] = {}
        # Counts live apart from records, so a count survives an emptied record.
        self._counts: dict[str, int] = {}

    def set(self, key: str, field: str, value: str) -> None:
        """Store the value in the field of the key, and count one operation."""
        _check_name("key", key)
        _check_name("field", field)
        if not isinstance(value, str):
            raise ValueError(f"value must be a string, got {value!r}")
        self._records.setdefault(key, {})[field] = value
        self._count(key)

    def get(self, key: str, field: str) -> str | None:
        """Return the value or None, and count one operation."""
        _check_name("key", key)
        _check_name("field", field)
        self._count(key)
        return self._records.get(key, {}).get(field)

    def delete(self, key: str, field: str) -> bool:
        """Return True if a field was removed, else False, and count one operation."""
        _check_name("key", key)
        _check_name("field", field)
        self._count(key)
        return self._remove(key, field)

    def operation_count(self, key: str) -> int:
        """Return the count of the key, or 0. This call is not counted."""
        _check_name("key", key)
        return self._counts.get(key, 0)

    def top_n(self, n: int) -> list[str]:
        """Return at most n keys, highest count first, equal counts by ascending key."""
        _check_n(n)
        # The negated count makes "smallest first" mean "highest count, then lowest key".
        best = heapq.nsmallest(n, self._counts.items(), key=lambda kv: (-kv[1], kv[0]))
        return [key for key, _ in best]

    def _count(self, key: str) -> None:
        self._counts[key] = self._counts.get(key, 0) + 1

    def _remove(self, key: str, field: str) -> bool:
        record = self._records.get(key)
        if record is None or field not in record:
            return False
        del record[field]
        if not record:
            del self._records[key]
        return True


class FrequentQueryDatabase(Database):
    """The same behavior as Database, for callers that ask for the ranking often."""

    def __init__(self) -> None:
        super().__init__()
        # Always sorted. Each counted key appears once, as (-count, key).
        self._order: list[tuple[int, str]] = []

    def _count(self, key: str) -> None:
        old = self._counts.get(key, 0)
        if old:
            del self._order[bisect_left(self._order, (-old, key))]
        super()._count(key)
        insort(self._order, (-(old + 1), key))

    def top_n(self, n: int) -> list[str]:
        """Return at most n keys, highest count first, equal counts by ascending key."""
        _check_n(n)
        return [key for _, key in self._order[:n]]


class StoredKeyDatabase(Database):
    """A database that counts and ranks only keys that currently hold a record."""

    def get(self, key: str, field: str) -> str | None:
        """Return the value or None. Count the call only when the value exists."""
        _check_name("key", key)
        _check_name("field", field)
        value = self._records.get(key, {}).get(field)
        if value is not None:  # an empty string is a stored value
            self._count(key)
        return value

    def delete(self, key: str, field: str) -> bool:
        """Return True if a field was removed. A key with no fields left loses its count."""
        _check_name("key", key)
        _check_name("field", field)
        if not self._remove(key, field):
            return False
        if key in self._records:
            self._count(key)
        else:
            del self._counts[key]
        return True


def run_commands(commands: list[list[str]]) -> list[object]:
    """Run SET, GET, DELETE and TOP commands on a new Database.

    Return one result per command, with None for SET. Raise ValueError for an
    unknown command, a wrong number of arguments or a bad argument.
    """
    database = Database()
    actions = {
        "SET": (3, database.set),
        "GET": (2, database.get),
        "DELETE": (2, database.delete),
        "TOP": (1, lambda text: database.top_n(_parse_n(text))),
    }
    results: list[object] = []
    for command in commands:
        if not command or command[0] not in actions:
            raise ValueError(f"unknown command: {command!r}")
        arity, action = actions[command[0]]
        if len(command) != arity + 1:
            raise ValueError(f"wrong number of arguments: {command!r}")
        results.append(action(*command[1:]))
    return results


def _parse_n(text: str) -> int:
    # str.isdigit and int() both accept non-ASCII digits, so compare each character.
    if not isinstance(text, str) or not text or not set(text) <= _ASCII_DIGITS:
        raise ValueError(f"n must be written with the digits 0 to 9, got {text!r}")
    return int(text)
