"""n024: a key-value store with nested transactions and value counts."""

from __future__ import annotations

from collections.abc import Hashable, Iterable
from typing import Any

NO_VALUE_TEXT = "NULL"  # Printed by run_commands for a missing key.
NO_TRANSACTION_TEXT = "NO TRANSACTION"  # Printed when nothing is open to close.

# This private marker means "the key was absent". It is compared with `is`.
_ABSENT: Any = object()


class NoTransactionError(RuntimeError):
    """Raised when a commit or a rollback finds no open transaction."""


class TransactionStore:
    """An in-memory store of key and value pairs with nested transactions.

    Keys and values must be hashable, and None is not a legal value.
    """

    def __init__(self) -> None:
        """Create an empty store with no open transaction."""
        self._data: dict[Hashable, Any] = {}  # The state that callers see now.
        self._counts: dict[Any, int] = {}  # value -> number of keys holding it
        # One undo log per open transaction, outermost first. A log maps a key
        # to the value it had just before that transaction first changed it.
        self._logs: list[dict[Hashable, Any]] = []

    # ----- private helpers -----
    def _remember(self, key: Hashable) -> None:
        """Log the old value of key, but only on the first touch."""
        if self._logs:
            self._logs[-1].setdefault(key, self._data.get(key, _ABSENT))

    def _replace(self, key: Hashable, new: Any) -> None:
        """Move key to `new` (or remove it) and keep the counts in step."""
        old = self._data.pop(key, _ABSENT)
        if old is not _ABSENT:
            left = self._counts[old] - 1
            if left:
                self._counts[old] = left
            else:
                del self._counts[old]  # Dead values must not pile up.
        if new is not _ABSENT:
            self._data[key] = new
            self._counts[new] = self._counts.get(new, 0) + 1

    # ----- data operations -----
    def set(self, key: Hashable, value: Hashable) -> None:
        """Make key hold value, and replace any earlier value.

        Raise ValueError when value is None, and TypeError when key or value is
        not hashable. The store does not change when an error is raised.
        """
        if value is None:
            raise ValueError("None is not a legal value")
        # Check both hashes first, so a bad argument cannot leave a half-done write.
        hash(key)
        hash(value)
        self._remember(key)
        self._replace(key, value)

    def get(self, key: Hashable) -> Any:
        """Return the current value of key, or None when key is missing."""
        return self._data.get(key)

    def delete(self, key: Hashable) -> bool:
        """Remove key. Return True if it was present and False otherwise."""
        if key not in self._data:
            return False
        self._remember(key)
        self._replace(key, _ABSENT)
        return True

    def count(self, value: Hashable) -> int:
        """Return how many keys hold value now."""
        return self._counts.get(value, 0)

    # ----- transactions -----
    def begin(self) -> None:
        """Open a transaction inside the innermost open one, if there is one."""
        self._logs.append({})

    def rollback(self) -> None:
        """Undo every change made since the innermost open begin, and close it.

        Raise NoTransactionError when no transaction is open.
        """
        if not self._logs:
            raise NoTransactionError("no open transaction")
        # The keys in one log are distinct, so the order does not matter.
        for key, old in self._logs.pop().items():
            self._replace(key, old)

    def commit(self) -> None:
        """Close the innermost transaction and hand its changes to its parent.

        A later rollback of the parent still undoes them. With no parent, the
        changes become permanent. Raise NoTransactionError when none is open.
        """
        if not self._logs:
            raise NoTransactionError("no open transaction")
        child = self._logs.pop()
        if not self._logs:
            return
        parent = self._logs[-1]
        # When both logs hold a key, the parent's record is older and must win.
        # Either branch gives the same log. The test picks the cheaper one.
        if len(child) <= len(parent):
            for key, old in child.items():
                parent.setdefault(key, old)
        else:
            child.update(parent)
            self._logs[-1] = child

    def commit_all(self) -> None:
        """Make the changes of every open transaction permanent and close all.

        Raise NoTransactionError when no transaction is open.
        """
        if not self._logs:
            raise NoTransactionError("no open transaction")
        self._logs.clear()


# Command name -> number of arguments.
_ARITY = {
    "SET": 2, "GET": 1, "DELETE": 1, "COUNT": 1,
    "BEGIN": 0, "ROLLBACK": 0, "COMMIT": 0, "END": 0,
}


def run_commands(lines: Iterable[str], commit_closes_all: bool = False) -> list[str]:
    """Run text commands on a new store and return the printed lines.

    The commands are SET key value, GET key, DELETE key, COUNT value, BEGIN,
    ROLLBACK, COMMIT and END. GET prints the value or NO_VALUE_TEXT. COUNT
    prints a number. ROLLBACK and COMMIT print NO_TRANSACTION_TEXT when nothing
    is open. Everything else prints nothing. END stops the run, and blank lines
    are skipped. COMMIT closes one transaction, or all of them when
    commit_closes_all is true. Raise ValueError for an unknown command or a
    wrong number of arguments.
    """
    store = TransactionStore()
    output: list[str] = []
    for line in lines:
        parts = line.split()
        if not parts:
            continue
        name, args = parts[0], parts[1:]
        if name not in _ARITY or len(args) != _ARITY[name]:
            raise ValueError(f"bad command: {line!r}")
        if name == "END":
            break
        if name == "SET":
            store.set(args[0], args[1])
        elif name == "GET":
            value = store.get(args[0])
            output.append(NO_VALUE_TEXT if value is None else value)
        elif name == "DELETE":
            store.delete(args[0])
        elif name == "COUNT":
            output.append(str(store.count(args[0])))
        elif name == "BEGIN":
            store.begin()
        else:
            try:
                if name == "ROLLBACK":
                    store.rollback()
                elif commit_closes_all:
                    store.commit_all()
                else:
                    store.commit()
            except NoTransactionError:
                output.append(NO_TRANSACTION_TEXT)
    return output
