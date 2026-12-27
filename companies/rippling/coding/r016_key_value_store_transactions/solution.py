"""r016: in-memory key-value store with transactions, built in steps.

PlainStore is part 1, SingleTransactionStore is part 2 and KeyValueStore is part 3.
DeepNestingKeyValueStore and ThreadSafeKeyValueStore cover the variants.
"""

from __future__ import annotations

import threading
from collections.abc import Mapping
from typing import Any

_MISSING = object()  # Private marker for "no such key". It is compared with `is` only.


class NoTransactionError(RuntimeError):
    """Raised by commit() or rollback() when no transaction is open."""


class TransactionOpenError(RuntimeError):
    """Raised by begin() when a store that allows one transaction already has one open."""


class ConflictError(RuntimeError):
    """Raised by commit() when another thread changed a key that this transaction read."""


def _check_key(key: str) -> None:
    if not isinstance(key, str):
        raise TypeError("key must be a str")


def _apply_to_base(base: dict[str, Any], changes: Mapping[str, Any]) -> None:
    """Write the changes into base. A tombstone removes the key, so base never stores one."""
    for key, value in changes.items():
        if value is _MISSING:
            base.pop(key, None)
        else:
            base[key] = value


# --- Part 1: a plain store --------------------------------------------------------------------


class PlainStore:
    """In-memory store with set, get and delete, and no transactions."""

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    def get(self, key: str) -> Any:
        """Return the stored value, or None when the key is missing."""
        _check_key(key)
        return self._data.get(key)

    def set(self, key: str, value: Any) -> None:
        """Store value under key and replace any earlier value."""
        _check_key(key)
        self._data[key] = value

    def delete(self, key: str) -> None:
        """Remove key. A missing key is left alone without an error."""
        _check_key(key)
        self._data.pop(key, None)


# --- Part 2: one isolated transaction ---------------------------------------------------------


class SingleTransactionStore:
    """In-memory store that allows one open transaction at a time."""

    def __init__(self) -> None:
        self._base: dict[str, Any] = {}
        # The open transaction's changes, or None when nothing is open. An empty dict means that
        # a transaction is open and has changed nothing, so test with `is None`.
        self._changes: dict[str, Any] | None = None

    def get(self, key: str) -> Any:
        """Return the value that the open transaction sees, or None when missing or deleted.

        When no transaction is open, return the committed value.
        """
        _check_key(key)
        if self._changes is not None and key in self._changes:
            value = self._changes[key]
            return None if value is _MISSING else value
        return self._base.get(key)

    def get_committed(self, key: str) -> Any:
        """Return the committed value, or None when missing. Ignore the open transaction."""
        _check_key(key)
        return self._base.get(key)

    def set(self, key: str, value: Any) -> None:
        """Store value under key in the open transaction, or permanently when none is open."""
        _check_key(key)
        target = self._base if self._changes is None else self._changes
        target[key] = value

    def delete(self, key: str) -> None:
        """Remove key from the current view. A missing key is left alone without an error."""
        _check_key(key)
        if self._changes is None:
            self._base.pop(key, None)
        else:
            self._changes[key] = _MISSING  # The tombstone hides the committed value.

    def begin(self) -> None:
        """Open a transaction. Raise TransactionOpenError when one is already open."""
        if self._changes is not None:
            raise TransactionOpenError("a transaction is already open")
        self._changes = {}

    def commit(self) -> None:
        """Make the transaction's changes permanent and close it.

        Raise NoTransactionError when no transaction is open.
        """
        if self._changes is None:
            raise NoTransactionError("commit without an open transaction")
        _apply_to_base(self._base, self._changes)
        self._changes = None

    def rollback(self) -> None:
        """Discard the transaction's changes and close it.

        Raise NoTransactionError when no transaction is open.
        """
        if self._changes is None:
            raise NoTransactionError("rollback without an open transaction")
        self._changes = None


# --- Part 3: nested transactions --------------------------------------------------------------


class KeyValueStore:
    """In-memory store whose changes can be grouped into nested transactions."""

    def __init__(self) -> None:
        self._base: dict[str, Any] = {}
        # One dict of changes per open transaction, outermost first. A deleted key maps to _MISSING.
        self._layers: list[dict[str, Any]] = []

    def get(self, key: str) -> Any:
        """Return the value visible now, or None when the key is missing or deleted."""
        _check_key(key)
        for layer in reversed(self._layers):
            if key in layer:
                value = layer[key]
                return None if value is _MISSING else value
        return self._base.get(key)

    def set(self, key: str, value: Any) -> None:
        """Store value under key in the current transaction, or permanently when none is open."""
        _check_key(key)
        target = self._layers[-1] if self._layers else self._base
        target[key] = value

    def delete(self, key: str) -> None:
        """Remove key from the current view. A missing key is left alone without an error."""
        _check_key(key)
        if self._layers:
            self._layers[-1][key] = _MISSING  # The tombstone hides every older value.
        else:
            self._base.pop(key, None)

    def begin(self) -> None:
        """Open a transaction inside the current one, if there is one."""
        self._layers.append({})

    def commit(self) -> None:
        """Move the current transaction's changes into its parent, or make them permanent.

        Raise NoTransactionError when no transaction is open.
        """
        if not self._layers:
            raise NoTransactionError("commit without an open transaction")
        changes = self._layers.pop()
        if self._layers:
            self._layers[-1].update(changes)  # Tombstones move up too.
        else:
            _apply_to_base(self._base, changes)

    def rollback(self) -> None:
        """Discard the current transaction's changes.

        Raise NoTransactionError when no transaction is open.
        """
        if not self._layers:
            raise NoTransactionError("rollback without an open transaction")
        self._layers.pop()

    def commit_all(self) -> None:
        """Make the changes of every open transaction permanent and close all of them.

        Raise NoTransactionError when no transaction is open.
        """
        if not self._layers:
            raise NoTransactionError("commit_all without an open transaction")
        for changes in self._layers:  # Oldest first, so the newest change of a key wins.
            _apply_to_base(self._base, changes)
        self._layers = []


# --- Variant 2: reads that do not slow down with depth -----------------------------------------


class DeepNestingKeyValueStore:
    """Same contract as KeyValueStore. get must not do more work when more transactions are open."""

    def __init__(self) -> None:
        self._current: dict[str, Any] = {}  # The view that get returns right now.
        # One undo log per open transaction: key -> the value it had when the transaction began.
        self._undo: list[dict[str, Any]] = []

    def _remember(self, key: str) -> None:
        # Only the first change of a key in a transaction matters, so setdefault is enough.
        if self._undo:
            self._undo[-1].setdefault(key, self._current.get(key, _MISSING))

    def get(self, key: str) -> Any:
        """Return the value visible now, or None when the key is missing or deleted."""
        _check_key(key)
        return self._current.get(key)

    def set(self, key: str, value: Any) -> None:
        """Store value under key in the current transaction, or permanently when none is open."""
        _check_key(key)
        self._remember(key)
        self._current[key] = value

    def delete(self, key: str) -> None:
        """Remove key from the current view. A missing key is left alone without an error."""
        _check_key(key)
        if key in self._current:
            self._remember(key)
            del self._current[key]

    def begin(self) -> None:
        """Open a transaction inside the current one, if there is one."""
        self._undo.append({})

    def commit(self) -> None:
        """Move the current transaction's changes into its parent, or make them permanent.

        Raise NoTransactionError when no transaction is open.
        """
        if not self._undo:
            raise NoTransactionError("commit without an open transaction")
        child = self._undo.pop()
        if not self._undo:
            return  # The outermost commit is final, so the old values are not needed.
        parent = self._undo[-1]
        # The parent's record is older, so it wins for a key in both logs. Copy the smaller log.
        if len(child) <= len(parent):
            for key, old in child.items():
                parent.setdefault(key, old)
        else:
            child.update(parent)
            self._undo[-1] = child

    def rollback(self) -> None:
        """Discard the current transaction's changes.

        Raise NoTransactionError when no transaction is open.
        """
        if not self._undo:
            raise NoTransactionError("rollback without an open transaction")
        _apply_to_base(self._current, self._undo.pop())


# --- Variant 3: concurrent callers -------------------------------------------------------------


class ThreadSafeKeyValueStore:
    """Store shared by many threads. Every thread has its own nested transactions.

    A thread never sees another thread's uncommitted changes. The outermost commit becomes
    visible to other threads all at once. With detect_conflicts=False the last commit of a key
    wins. With detect_conflicts=True an outermost commit raises ConflictError, and discards the
    transaction, when a shared value that it read has been written by another thread since.
    """

    def __init__(self, *, detect_conflicts: bool = False) -> None:
        self._detect = detect_conflicts
        self._base: dict[str, Any] = {}
        self._versions: dict[str, int] = {}  # key -> number of the last write that touched it
        self._clock = 0
        self._lock = threading.Lock()  # It guards _base, _versions and _clock.
        self._local = threading.local()  # It holds the calling thread's layers and reads.

    def _layers(self) -> list[dict[str, Any]]:
        if not hasattr(self._local, "layers"):
            self._local.layers = []
            self._local.reads = {}  # key -> version at the first shared read in this transaction
        return self._local.layers

    def _write_base(self, changes: Mapping[str, Any]) -> None:
        """Publish the changes. The caller holds the lock."""
        _apply_to_base(self._base, changes)
        if self._detect:
            self._clock += 1
            self._versions.update(dict.fromkeys(changes, self._clock))

    def get(self, key: str) -> Any:
        """Return the value that the calling thread sees, or None when missing or deleted."""
        _check_key(key)
        layers = self._layers()
        for layer in reversed(layers):  # These dicts belong to this thread, so no lock is needed.
            if key in layer:
                value = layer[key]
                return None if value is _MISSING else value
        with self._lock:
            if self._detect and layers:
                self._local.reads.setdefault(key, self._versions.get(key, 0))
            return self._base.get(key)

    def set(self, key: str, value: Any) -> None:
        """Store value in the calling thread's transaction, or for everyone when none is open."""
        _check_key(key)
        self._write(key, value)

    def delete(self, key: str) -> None:
        """Remove key in the calling thread's transaction, or for everyone when none is open."""
        _check_key(key)
        self._write(key, _MISSING)

    def _write(self, key: str, value: Any) -> None:
        layers = self._layers()
        if layers:
            layers[-1][key] = value
        else:
            with self._lock:
                self._write_base({key: value})

    def begin(self) -> None:
        """Open a transaction for the calling thread, inside its current one if there is one."""
        self._layers().append({})

    def commit(self) -> None:
        """Move the changes into the thread's parent transaction, or publish them to all threads.

        Raise NoTransactionError when the calling thread has no open transaction. Raise
        ConflictError as the class description says.
        """
        layers = self._layers()
        if not layers:
            raise NoTransactionError("commit without an open transaction")
        changes = layers.pop()
        if layers:
            layers[-1].update(changes)
            return
        reads, self._local.reads = self._local.reads, {}
        with self._lock:  # Check and publish under one lock hold, so nothing slips in between.
            for key, version in reads.items():
                if self._versions.get(key, 0) != version:
                    raise ConflictError(f"key {key!r} changed since this transaction read it")
            self._write_base(changes)

    def rollback(self) -> None:
        """Discard the calling thread's current transaction.

        Raise NoTransactionError when the calling thread has no open transaction.
        """
        layers = self._layers()
        if not layers:
            raise NoTransactionError("rollback without an open transaction")
        layers.pop()
        if not layers:
            self._local.reads = {}
        # After an inner rollback the reads stay, because the outer code may have used them.
