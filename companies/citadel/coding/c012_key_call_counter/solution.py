"""c012: Count how often each key has been called.

Four exact counters and one approximate counter:
  KeyCallCounter            base problem, one thread
  ThreadSafeKeyCallCounter  variant 1, one lock for the whole map
  ConcurrentKeyCallCounter  variant 2, the map is split and each part has its own lock
  SharedKeyCallCounter      variant 3, several processes on one host share a SQLite file
  EstimatingKeyCallCounter  variant 4, per-thread buffers that are merged from time to time
"""
from __future__ import annotations

import sqlite3
import threading
from collections.abc import Hashable


def _check_int(name: str, value: int, smallest: int) -> None:
    """Reject bools, non-integers and values below `smallest`."""
    if isinstance(value, bool) or not isinstance(value, int) or value < smallest:
        raise ValueError(f"{name} must be an integer of at least {smallest}, not {value!r}")


class KeyCallCounter:
    """Base problem."""

    def __init__(self) -> None:
        self._counts: dict[Hashable, int] = {}

    def count(self, key: Hashable) -> int:
        """Return how many times count(key) has been called, including this call."""
        new_count = self._counts.get(key, 0) + 1
        self._counts[key] = new_count
        return new_count

    def peek(self, key: Hashable) -> int:
        """Return the current count of the key without raising it, or 0 for a new key."""
        return self._counts.get(key, 0)


class ThreadSafeKeyCallCounter:
    """Variant 1."""

    def __init__(self) -> None:
        self._counts: dict[Hashable, int] = {}
        self._lock = threading.Lock()

    def count(self, key: Hashable) -> int:
        """Return the new count of the key, correct when many threads call at once."""
        # The read, the add and the write form one critical section. The value that
        # we return must also come from inside it, not from a second read later.
        with self._lock:
            new_count = self._counts.get(key, 0) + 1
            self._counts[key] = new_count
            return new_count

    def peek(self, key: Hashable) -> int:
        """Return the current count of the key without raising it, or 0 for a new key."""
        with self._lock:
            return self._counts.get(key, 0)


class ConcurrentKeyCallCounter:
    """Variant 2."""

    def __init__(self, concurrency_level: int = 16) -> None:
        _check_int("concurrency_level", concurrency_level, 1)
        # Each stripe owns a separate dict. Sharing one dict under several locks
        # would leave inserts and resizes of that dict unprotected.
        self._stripes: list[tuple[threading.Lock, dict[Hashable, int]]] = [
            (threading.Lock(), {}) for _ in range(concurrency_level)
        ]

    def _stripe(self, key: Hashable) -> tuple[threading.Lock, dict[Hashable, int]]:
        # hash(5) is 5, so ids that are all multiples of 16 would share one stripe.
        # Hashing a one-element tuple mixes the bits before the modulo.
        # Python's % gives a result in range even when the hash is negative.
        return self._stripes[hash((hash(key),)) % len(self._stripes)]

    def count(self, key: Hashable) -> int:
        """Return the new count of the key, correct when many threads call at once."""
        lock, counts = self._stripe(key)
        with lock:
            new_count = counts.get(key, 0) + 1
            counts[key] = new_count
            return new_count

    def peek(self, key: Hashable) -> int:
        """Return the current count of the key without raising it, or 0 for a new key."""
        lock, counts = self._stripe(key)
        with lock:
            return counts.get(key, 0)


class SharedKeyCallCounter:
    """Variant 3."""

    def __init__(self, path: str, timeout_seconds: float = 30.0) -> None:
        # isolation_level=None turns off implicit transactions, so every BEGIN and
        # COMMIT below is visible. The connection is shared by this process's
        # threads, so a local lock keeps their transactions apart.
        self._lock = threading.Lock()
        self._db = sqlite3.connect(
            path, timeout=timeout_seconds, isolation_level=None, check_same_thread=False
        )
        try:
            self._db.execute("PRAGMA synchronous = FULL")
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute(
                "CREATE TABLE IF NOT EXISTS counts (key TEXT PRIMARY KEY, n INTEGER NOT NULL)"
            )
            self._db.execute(
                "CREATE TABLE IF NOT EXISTS requests "
                "(request_id TEXT PRIMARY KEY, key TEXT NOT NULL, result INTEGER NOT NULL)"
            )
            self._db.execute("COMMIT")
        except BaseException:
            self._db.close()
            raise

    def count(self, key: str, request_id: str | None = None) -> int:
        """Return the new count of the key, or the first answer again for a repeated request_id."""
        self._check_text("key", key)
        if request_id is not None:
            self._check_text("request_id", request_id)
        with self._lock:
            # IMMEDIATE takes the write lock before the first read. A plain BEGIN
            # would let two processes read first and then fight over the upgrade.
            self._db.execute("BEGIN IMMEDIATE")
            try:
                result = self._count_in_transaction(key, request_id)
                self._db.execute("COMMIT")
                return result
            except BaseException:
                if self._db.in_transaction:
                    self._db.execute("ROLLBACK")
                raise

    def _count_in_transaction(self, key: str, request_id: str | None) -> int:
        if request_id is not None:
            seen = self._db.execute(
                "SELECT key, result FROM requests WHERE request_id = ?", (request_id,)
            ).fetchall()
            if seen:
                first_key, first_result = seen[0]
                if first_key != key:
                    raise ValueError("request_id was already used with a different key")
                return first_result
        self._db.execute(
            "INSERT INTO counts (key, n) VALUES (?, 1) "
            "ON CONFLICT (key) DO UPDATE SET n = n + 1",
            (key,),
        )
        result = self._read(key)
        if request_id is not None:
            # The count and the request record commit together or not at all.
            self._db.execute("INSERT INTO requests VALUES (?, ?, ?)", (request_id, key, result))
        return result

    def peek(self, key: str) -> int:
        """Return the current count of the key without raising it, or 0 for a new key."""
        self._check_text("key", key)
        with self._lock:
            return self._read(key)

    def close(self) -> None:
        """Release the file. The counts stay in it for the next application."""
        with self._lock:
            self._db.close()

    def _read(self, key: str) -> int:
        rows = self._db.execute("SELECT n FROM counts WHERE key = ?", (key,)).fetchall()
        return rows[0][0] if rows else 0

    @staticmethod
    def _check_text(name: str, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError(f"{name} must be a str, not {type(value).__name__}")


class EstimatingKeyCallCounter:
    """Variant 4."""

    def __init__(self, max_held: int = 100) -> None:
        _check_int("max_held", max_held, 0)
        self._max_held = max_held
        self._published: dict[Hashable, int] = {}
        self._lock = threading.Lock()
        self._local = threading.local()  # each thread sees its own attributes

    def record(self, key: Hashable) -> None:
        """Note one call of the key. It returns nothing, because no exact count is known here."""
        held = getattr(self._local, "held", None)
        if held is None:
            held = self._local.held = {}
            self._local.size = 0
        held[key] = held.get(key, 0) + 1
        self._local.size += 1
        if self._local.size > self._max_held:
            self.flush()

    def flush(self) -> None:
        """Publish every call that the calling thread still holds back."""
        held = getattr(self._local, "held", None)
        if not held:
            return
        with self._lock:
            for key, extra in held.items():
                self._published[key] = self._published.get(key, 0) + extra
        self._local.held = {}
        self._local.size = 0

    def estimate(self, key: Hashable) -> int:
        """Return a count that is never too high and is low by at most max_held per recording thread."""
        with self._lock:
            return self._published.get(key, 0)


if __name__ == "__main__":
    demo = ThreadSafeKeyCallCounter()
    print([demo.count(k) for k in ["AAPL", "MSFT", "AAPL", "AAPL", "MSFT"]])  # [1, 1, 2, 3, 2]
