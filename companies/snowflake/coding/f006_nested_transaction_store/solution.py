"""f006: key-value store with nested transactions.

KeyValueStore is the base answer. The other classes cover the follow-ups:
DeepNestingKeyValueStore, ThreadSafeKeyValueStore and DiskKeyValueStore.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import uuid
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

_MISSING = object()  # Private marker for "no such key". It is compared with `is` only.


class NoTransactionError(RuntimeError):
    """Raised by commit() or rollback() when no transaction is open."""


class ConflictError(RuntimeError):
    """Raised by commit() when another thread changed a key that this transaction read."""


def _check_key(key: str) -> None:
    if not isinstance(key, str):
        raise TypeError("key must be a str")


# --- Base problem -----------------------------------------------------------------------------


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


def _apply_to_base(base: dict[str, Any], changes: Mapping[str, Any]) -> None:
    """Write the changes into base. A tombstone removes the key, so base never stores one."""
    for key, value in changes.items():
        if value is _MISSING:
            base.pop(key, None)
        else:
            base[key] = value


# --- Follow-up: reads that do not slow down with depth ----------------------------------------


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


# --- Follow-up: concurrent callers ------------------------------------------------------------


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


# --- Senior variant: large values on disk -----------------------------------------------------


class _LockState:
    def __init__(self) -> None:
        self.readers = 0
        self.writing = False
        self.waiting_writers = 0


class _KeyLocks:
    """One read-write lock per key. A waiting writer goes before new readers."""

    def __init__(self) -> None:
        self._changed = threading.Condition()  # Held for bookkeeping only, never during disk work.
        self._states: dict[str, _LockState] = {}

    def _drop_if_idle(self, key: str, state: _LockState) -> None:
        if not (state.readers or state.writing or state.waiting_writers):
            del self._states[key]  # The table holds only keys in use.
        self._changed.notify_all()

    @contextmanager
    def read(self, key: str) -> Iterator[None]:
        with self._changed:
            # Look the state up again after each wait, because an idle state is dropped.
            while (state := self._states.setdefault(key, _LockState())).writing or (
                state.waiting_writers
            ):
                self._changed.wait()
            state.readers += 1
        try:
            yield
        finally:
            with self._changed:
                state.readers -= 1
                self._drop_if_idle(key, state)

    @contextmanager
    def write(self, keys: Iterable[str]) -> Iterator[None]:
        held: list[str] = []
        try:
            for key in sorted(set(keys)):  # One global order, so writers cannot wait in a circle.
                self._acquire_write(key)
                held.append(key)
            yield
        finally:
            with self._changed:
                for key in held:
                    state = self._states[key]
                    state.writing = False
                    self._drop_if_idle(key, state)

    def _acquire_write(self, key: str) -> None:
        with self._changed:
            state = self._states.setdefault(key, _LockState())
            state.waiting_writers += 1
            try:
                while state.writing or state.readers:
                    self._changed.wait()
                state.writing = True
            finally:
                state.waiting_writers -= 1


def _write_synced(path: Path, data: bytes) -> None:
    with open(path, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())


def _sync_directory(path: Path) -> None:
    """Make renames and removals inside the directory durable."""
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


class DiskKeyValueStore:
    """Store of bytes values kept under a directory. One process uses the directory at a time.

    Many threads may share one object, and work on different keys can overlap. After a crash or a
    failed write, a new object on the same directory shows each commit completely or not at all.
    """

    def __init__(self, directory: str | os.PathLike[str]) -> None:
        root = Path(directory)
        self._data = root / "data"  # One file per key, named by a hash of the key.
        self._staged = root / "staged"  # New values that are not yet in place.
        self._log = root / "log"  # One small plan per commit that passed its commit point.
        for folder in (self._data, self._staged, self._log):
            folder.mkdir(parents=True, exist_ok=True)
        self._locks = _KeyLocks()
        self._broken = False
        self._recover()

    def _recover(self) -> None:
        for plan_path in list(self._log.iterdir()):
            self._finish(plan_path, json.loads(plan_path.read_bytes()))
        for leftover in list(self._staged.iterdir()):  # These commits never reached the log.
            leftover.unlink()

    def _path(self, key: str) -> Path:
        return self._data / hashlib.sha256(key.encode("utf-8", "surrogatepass")).hexdigest()

    def _read(self, key: str) -> bytes | None:
        """Read one value. The caller holds the key's lock."""
        if self._broken:
            raise RuntimeError("a commit did not finish, so open the directory again")
        try:
            return self._path(key).read_bytes()
        except FileNotFoundError:
            return None

    def get(self, key: str) -> bytes | None:
        """Return the stored bytes, or None when the key is missing."""
        _check_key(key)
        with self._locks.read(key):
            return self._read(key)

    def set(self, key: str, value: bytes) -> None:
        """Store value under key."""
        if value is None:
            raise TypeError("value must be bytes")
        self.commit_batch({key: value})

    def delete(self, key: str) -> None:
        """Remove key. A missing key is left alone without an error."""
        self.commit_batch({key: None})

    def update(self, key: str, change: Callable[[bytes | None], bytes | None]) -> None:
        """Replace the value v of key by change(v), with no other write to key in between.

        change gets None for a missing key and returns None to delete the key. It must not call
        this store. When change raises, the value stays as it was.
        """
        _check_key(key)
        with self._locks.write([key]):  # The lock covers the read, the change and the write.
            new_value = change(self._read(key))
            self._check_value(new_value)
            self._commit({key: new_value})

    def commit_batch(self, changes: Mapping[str, bytes | None]) -> None:
        """Apply all changes as one atomic commit. A None value deletes the key."""
        changes = dict(changes)
        for key, value in changes.items():
            _check_key(key)
            self._check_value(value)
        if changes:
            with self._locks.write(changes):
                self._commit(changes)

    @staticmethod
    def _check_value(value: bytes | None) -> None:
        if value is not None and not isinstance(value, bytes):
            raise TypeError("value must be bytes")

    def _commit(self, changes: Mapping[str, bytes | None]) -> None:
        """Write-ahead commit. The caller holds the write lock of every key in changes."""
        if self._broken:
            raise RuntimeError("a commit did not finish, so open the directory again")
        commit_id = uuid.uuid4().hex
        plan: list[tuple[str, str | None]] = []  # (data file name, staged file name or None)
        draft, logged = self._staged / f"{commit_id}.plan", self._log / commit_id
        try:
            for number, (key, value) in enumerate(changes.items()):
                staged_name = None if value is None else f"{commit_id}.{number}"
                plan.append((self._path(key).name, staged_name))
                if value is not None:
                    _write_synced(self._staged / staged_name, value)
            _write_synced(draft, json.dumps(plan).encode("ascii"))
            _sync_directory(self._staged)
            os.replace(draft, logged)  # COMMIT POINT: recovery now finishes this commit.
        except BaseException:
            if logged.exists():  # The failure came just after the rename.
                self._broken = True  # Never reset it, because another thread may have set it.
                raise
            for _, staged_name in plan:  # Nothing is visible yet, so remove the pieces.
                if staged_name is not None:
                    (self._staged / staged_name).unlink(missing_ok=True)
            draft.unlink(missing_ok=True)
            raise
        try:
            _sync_directory(self._log)
            self._finish(logged, plan)
        except BaseException:
            self._broken = True  # Some keys may be new and some old, so stop serving.
            raise

    def _finish(self, plan_path: Path, plan: Iterable[Iterable[str | None]]) -> None:
        """Put a logged commit in place. Running it a second time gives the same result."""
        for data_name, staged_name in plan:
            if staged_name is None:
                (self._data / data_name).unlink(missing_ok=True)
            elif (self._staged / staged_name).exists():  # Absent means it was already moved.
                os.replace(self._staged / staged_name, self._data / data_name)
        _sync_directory(self._data)
        plan_path.unlink()
        # Make the removal durable before the locks are released. An old plan that came back
        # after a crash could delete a key that a later commit had set.
        _sync_directory(self._log)
