"""Key-value store with nested transactions.

The module contains four stores:

* KeyValueStore keeps one overlay of changes per open transaction.
* DeepNestingKeyValueStore keeps one live view and an undo log per open transaction.
* ThreadSafeKeyValueStore gives every thread its own transactions over shared data.
* DiskKeyValueStore keeps large values in files and commits through a write-ahead log.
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

_DELETED = object()


class NoTransactionError(RuntimeError):
    """Raised by commit() or rollback() when no transaction is open."""


class ConflictError(RuntimeError):
    """Raised by commit() when another thread changed a key that this transaction read."""


def _require_str(key: str) -> None:
    if not isinstance(key, str):
        raise TypeError(f"key must be a str, got {type(key).__name__}")


def _merge(target: dict[str, Any], changes: Mapping[str, Any]) -> None:
    """Apply changes to a plain dict, removing the keys that are marked as deleted."""
    for key, value in changes.items():
        if value is _DELETED:
            target.pop(key, None)
        else:
            target[key] = value


class KeyValueStore:
    """In-memory store with nested transactions, built from a stack of overlays."""

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._overlays: list[dict[str, Any]] = []

    def get(self, key: str) -> Any:
        """Return the visible value of key, or None when it is missing or deleted."""
        _require_str(key)
        for overlay in reversed(self._overlays):
            if key in overlay:
                value = overlay[key]
                return None if value is _DELETED else value
        return self._data.get(key)

    def set(self, key: str, value: Any) -> None:
        """Store value under key in the innermost transaction, or permanently."""
        _require_str(key)
        if self._overlays:
            self._overlays[-1][key] = value
        else:
            self._data[key] = value

    def delete(self, key: str) -> None:
        """Remove key. Deleting a missing key has no effect."""
        _require_str(key)
        if self._overlays:
            self._overlays[-1][key] = _DELETED
        else:
            self._data.pop(key, None)

    def begin(self) -> None:
        """Open a transaction, nested in the current one if there is one."""
        self._overlays.append({})

    def commit(self) -> None:
        """Hand the innermost changes to the parent, or make them permanent."""
        if not self._overlays:
            raise NoTransactionError("no open transaction to commit")
        changes = self._overlays.pop()
        if self._overlays:
            self._overlays[-1].update(changes)
        else:
            _merge(self._data, changes)

    def rollback(self) -> None:
        """Drop the changes of the innermost transaction."""
        if not self._overlays:
            raise NoTransactionError("no open transaction to roll back")
        self._overlays.pop()


class DeepNestingKeyValueStore:
    """Same contract as KeyValueStore, with reads that cost O(1) at any nesting depth.

    A single dict holds the live view. Each open transaction has an undo log that rollback
    uses to restore that view.
    """

    def __init__(self) -> None:
        self._view: dict[str, Any] = {}
        self._undo_logs: list[dict[str, Any]] = []

    def _record(self, key: str) -> None:
        if self._undo_logs and key not in self._undo_logs[-1]:
            self._undo_logs[-1][key] = self._view.get(key, _DELETED)

    def get(self, key: str) -> Any:
        """Return the visible value of key, or None when it is missing or deleted."""
        _require_str(key)
        return self._view.get(key)

    def set(self, key: str, value: Any) -> None:
        """Store value under key in the innermost transaction, or permanently."""
        _require_str(key)
        self._record(key)
        self._view[key] = value

    def delete(self, key: str) -> None:
        """Remove key. Deleting a missing key has no effect."""
        _require_str(key)
        if key in self._view:
            self._record(key)
            del self._view[key]

    def begin(self) -> None:
        """Open a transaction, nested in the current one if there is one."""
        self._undo_logs.append({})

    def commit(self) -> None:
        """Hand the innermost changes to the parent, or make them permanent."""
        if not self._undo_logs:
            raise NoTransactionError("no open transaction to commit")
        log = self._undo_logs.pop()
        if self._undo_logs:
            self._undo_logs[-1].update(log)

    def rollback(self) -> None:
        """Drop the changes of the innermost transaction."""
        if not self._undo_logs:
            raise NoTransactionError("no open transaction to roll back")
        _merge(self._view, self._undo_logs.pop())


class ThreadSafeKeyValueStore:
    """Store shared by many threads, where each thread has its own nested transactions.

    Open changes live in thread-local overlays, so only access to the committed data needs the
    lock. The outermost commit publishes all of its changes in one step. By default the last
    commit of a key wins. With detect_conflicts=True, the outermost commit validates the versions
    of the keys that the transaction read and raises ConflictError when one of them has moved.
    """

    def __init__(self, *, detect_conflicts: bool = False) -> None:
        self._detect_conflicts = detect_conflicts
        self._data: dict[str, Any] = {}
        self._versions: dict[str, int] = {}
        self._next_version = 1
        self._lock = threading.Lock()
        self._local = threading.local()

    def _overlays(self) -> list[dict[str, Any]]:
        if not hasattr(self._local, "overlays"):
            self._local.overlays = []
            self._local.read_versions = {}
        return self._local.overlays

    def _publish(self, changes: Mapping[str, Any]) -> None:
        """Apply changes to the committed data. The caller holds the lock."""
        _merge(self._data, changes)
        if self._detect_conflicts:
            for key in changes:
                self._versions[key] = self._next_version
            self._next_version += 1

    def get(self, key: str) -> Any:
        """Return the value that the calling thread sees, or None when missing or deleted."""
        _require_str(key)
        overlays = self._overlays()
        for overlay in reversed(overlays):
            if key in overlay:
                value = overlay[key]
                return None if value is _DELETED else value
        with self._lock:
            if self._detect_conflicts and overlays:
                self._local.read_versions[key] = self._versions.get(key, 0)
            return self._data.get(key)

    def set(self, key: str, value: Any) -> None:
        """Store value in the calling thread's transaction, or for all threads."""
        _require_str(key)
        self._write(key, value)

    def delete(self, key: str) -> None:
        """Remove key in the calling thread's transaction, or for all threads."""
        _require_str(key)
        self._write(key, _DELETED)

    def _write(self, key: str, value: Any) -> None:
        overlays = self._overlays()
        if overlays:
            overlays[-1][key] = value
        else:
            with self._lock:
                self._publish({key: value})

    def begin(self) -> None:
        """Open a transaction for the calling thread."""
        self._overlays().append({})

    def commit(self) -> None:
        """Hand the changes to the thread's parent transaction, or publish them.

        A transaction that fails validation is closed and its changes are dropped.
        """
        overlays = self._overlays()
        if not overlays:
            raise NoTransactionError("no open transaction to commit")
        changes = overlays.pop()
        if overlays:
            overlays[-1].update(changes)
            return
        read_versions = self._local.read_versions
        self._local.read_versions = {}
        with self._lock:
            for key, version in read_versions.items():
                if self._versions.get(key, 0) != version:
                    raise ConflictError(f"key {key!r} was changed by another thread")
            self._publish(changes)

    def rollback(self) -> None:
        """Drop the changes of the calling thread's innermost transaction."""
        overlays = self._overlays()
        if not overlays:
            raise NoTransactionError("no open transaction to roll back")
        overlays.pop()
        if not overlays:
            self._local.read_versions = {}


class _RWState:
    """Bookkeeping for one key in _KeyLockTable."""

    def __init__(self) -> None:
        self.readers = 0
        self.writer_active = False
        self.writers_waiting = 0

    def idle(self) -> bool:
        return not (self.readers or self.writer_active or self.writers_waiting)


class _KeyLockTable:
    """Read-write locks per key. Entries exist only while a key is in use."""

    def __init__(self) -> None:
        self._condition = threading.Condition()
        self._states: dict[str, _RWState] = {}

    def _release(self, key: str, state: _RWState) -> None:
        if state.idle():
            del self._states[key]
        self._condition.notify_all()

    @contextmanager
    def shared(self, key: str) -> Iterator[None]:
        """Hold key for reading."""
        with self._condition:
            state = self._states.setdefault(key, _RWState())
            while state.writer_active or state.writers_waiting:
                self._condition.wait()
                state = self._states.setdefault(key, _RWState())
            state.readers += 1
        try:
            yield
        finally:
            with self._condition:
                state.readers -= 1
                self._release(key, state)

    @contextmanager
    def exclusive(self, keys: Iterable[str]) -> Iterator[None]:
        """Hold all keys for writing. Keys are locked in sorted order to prevent deadlock."""
        acquired: list[str] = []
        try:
            for key in sorted(set(keys)):
                self._lock_for_write(key)
                acquired.append(key)
            yield
        finally:
            with self._condition:
                for key in acquired:
                    state = self._states[key]
                    state.writer_active = False
                    self._release(key, state)

    def _lock_for_write(self, key: str) -> None:
        with self._condition:
            state = self._states.setdefault(key, _RWState())
            state.writers_waiting += 1
            try:
                while state.writer_active or state.readers:
                    self._condition.wait()
                state.writer_active = True
            finally:
                state.writers_waiting -= 1


def _write_file(path: Path, data: bytes) -> None:
    """Write data to path and force it to disk."""
    with open(path, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())


def _fsync_directory(path: Path) -> None:
    """Force renames and removals inside a directory to disk."""
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


class DiskKeyValueStore:
    """Store for large bytes values, with one file per key and atomic batch commits.

    A commit writes the new values to a staging folder and then renames a plan file into the log
    folder. That rename is the commit point. The values are moved into place afterwards, and
    opening the directory finishes any plan that is still in the log.
    """

    def __init__(self, directory: str | os.PathLike[str]) -> None:
        root = Path(directory)
        self._data = root / "data"
        self._staging = root / "staging"
        self._log = root / "log"
        for folder in (self._data, self._staging, self._log):
            folder.mkdir(parents=True, exist_ok=True)
        self._locks = _KeyLockTable()
        self._failed = False
        self._recover()

    def _recover(self) -> None:
        """Finish logged commits and remove staged files that no commit needs."""
        for plan_path in list(self._log.iterdir()):
            self._apply_plan(plan_path, json.loads(plan_path.read_bytes()))
        for orphan in list(self._staging.iterdir()):
            orphan.unlink()

    def _file_for(self, key: str) -> Path:
        digest = hashlib.sha256(key.encode("utf-8", "surrogatepass")).hexdigest()
        return self._data / digest

    def _ensure_usable(self) -> None:
        if self._failed:
            raise RuntimeError("a commit was interrupted; reopen the directory to recover")

    def _load(self, key: str) -> bytes | None:
        """Read the file of key. The caller holds the lock of key."""
        self._ensure_usable()
        try:
            return self._file_for(key).read_bytes()
        except FileNotFoundError:
            return None

    @staticmethod
    def _require_bytes(value: bytes | None) -> None:
        if value is not None and not isinstance(value, bytes):
            raise TypeError(f"value must be bytes, got {type(value).__name__}")

    def get(self, key: str) -> bytes | None:
        """Return the value of key, or None when it is missing."""
        _require_str(key)
        with self._locks.shared(key):
            return self._load(key)

    def set(self, key: str, value: bytes) -> None:
        """Store value under key."""
        if value is None:
            raise TypeError("value must be bytes, got NoneType")
        self.commit_batch({key: value})

    def delete(self, key: str) -> None:
        """Remove key. Deleting a missing key has no effect."""
        self.commit_batch({key: None})

    def update(self, key: str, change: Callable[[bytes | None], bytes | None]) -> None:
        """Replace the value of key by change(old value) as one atomic step.

        None stands for a missing key, both as the argument and as the result.
        """
        _require_str(key)
        with self._locks.exclusive([key]):
            new_value = change(self._load(key))
            self._require_bytes(new_value)
            self._commit({key: new_value})

    def commit_batch(self, changes: Mapping[str, bytes | None]) -> None:
        """Apply all changes as one atomic commit. A None value deletes its key."""
        batch = dict(changes)
        for key, value in batch.items():
            _require_str(key)
            self._require_bytes(value)
        if not batch:
            return
        with self._locks.exclusive(batch):
            self._commit(batch)

    def _commit(self, batch: Mapping[str, bytes | None]) -> None:
        """Log and apply batch. The caller holds the write lock of every key in it."""
        self._ensure_usable()
        commit_id = uuid.uuid4().hex
        draft = self._staging / f"{commit_id}.plan"
        logged = self._log / commit_id
        plan: list[tuple[str, str | None]] = []
        try:
            for index, (key, value) in enumerate(batch.items()):
                staged_name = f"{commit_id}.{index}" if value else None
                plan.append((self._file_for(key).name, staged_name))
                if staged_name is not None:
                    _write_file(self._staging / staged_name, value)
            _write_file(draft, json.dumps(plan).encode("ascii"))
            _fsync_directory(self._staging)
            os.replace(draft, logged)
        except BaseException:
            if logged.exists():
                self._failed = True
            else:
                self._discard(draft, plan)
            raise
        try:
            _fsync_directory(self._log)
            self._apply_plan(logged, plan)
        except BaseException:
            self._failed = True
            raise

    def _discard(self, draft: Path, plan: Iterable[tuple[str, str | None]]) -> None:
        """Remove the staged files of a commit that did not reach the log."""
        for _, staged_name in plan:
            if staged_name is not None:
                (self._staging / staged_name).unlink(missing_ok=True)
        draft.unlink(missing_ok=True)

    def _apply_plan(self, plan_path: Path, plan: Iterable[Iterable[str | None]]) -> None:
        """Move the values of a logged commit into place. Repeating this is harmless."""
        for data_name, staged_name in plan:
            if staged_name is None:
                (self._data / data_name).unlink(missing_ok=True)
            elif (self._staging / staged_name).exists():
                os.replace(self._staging / staged_name, self._data / data_name)
        _fsync_directory(self._data)
        plan_path.unlink()
        _fsync_directory(self._log)
