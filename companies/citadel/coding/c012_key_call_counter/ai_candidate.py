"""Per-key call counters: single-threaded, thread-safe, striped, multi-process and approximate.

Every exact counter offers count(key), which adds one call and returns the new total, and
peek(key), which returns the current total without changing it.
"""
from __future__ import annotations

import sqlite3
import threading
from collections import defaultdict
from collections.abc import Hashable, Iterator
from contextlib import contextmanager


def _require_int(name: str, value: int, minimum: int) -> int:
    """Return value if it is a real integer of at least minimum, else raise ValueError."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")
    return value


def _require_text(name: str, value: str) -> str:
    """Return value if it is a str, else raise TypeError."""
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a str, got {type(value).__name__}")
    return value


class KeyCallCounter:
    """Exact counter for a single thread."""

    def __init__(self) -> None:
        self._totals: dict[Hashable, int] = {}

    def count(self, key: Hashable) -> int:
        """Record one call of key and return its new total."""
        total = self._totals.get(key, 0) + 1
        self._totals[key] = total
        return total

    def peek(self, key: Hashable) -> int:
        """Return the total for key, or 0 if it was never counted."""
        return self._totals.get(key, 0)


class ThreadSafeKeyCallCounter:
    """Exact counter guarded by a single mutex."""

    def __init__(self) -> None:
        self._inner = KeyCallCounter()
        self._mutex = threading.Lock()

    def count(self, key: Hashable) -> int:
        """Record one call of key and return its new total."""
        with self._mutex:
            return self._inner.count(key)

    def peek(self, key: Hashable) -> int:
        """Return the total for key, or 0 if it was never counted."""
        with self._mutex:
            return self._inner.peek(key)


class _Stripe:
    """One independent part of the striped map, with its own lock."""

    __slots__ = ("lock", "totals")

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.totals: dict[Hashable, int] = {}


class ConcurrentKeyCallCounter:
    """Exact counter that spreads keys over independently locked stripes."""

    def __init__(self, concurrency_level: int = 16) -> None:
        _require_int("concurrency_level", concurrency_level, 1)
        self._stripes = [_Stripe() for _ in range(concurrency_level)]

    def _stripe_for(self, key: Hashable) -> _Stripe:
        # Rehash through a tuple so that evenly spaced integer keys spread out.
        return self._stripes[hash((hash(key),)) % len(self._stripes)]

    def count(self, key: Hashable) -> int:
        """Record one call of key and return its new total."""
        stripe = self._stripe_for(key)
        with stripe.lock:
            stripe.totals[key] = stripe.totals.get(key, 0) + 1
        return self.peek(key)

    def peek(self, key: Hashable) -> int:
        """Return the total for key, or 0 if it was never counted."""
        stripe = self._stripe_for(key)
        with stripe.lock:
            return stripe.totals.get(key, 0)


class SharedKeyCallCounter:
    """Exact, durable counter shared by several processes through one SQLite file."""

    _SCHEMA = (
        "CREATE TABLE IF NOT EXISTS totals (key TEXT PRIMARY KEY, n INTEGER NOT NULL)",
        "CREATE TABLE IF NOT EXISTS answered "
        "(request_id TEXT PRIMARY KEY, key TEXT NOT NULL, n INTEGER NOT NULL)",
    )

    def __init__(self, path: str, timeout_seconds: float = 30.0) -> None:
        self._path = path
        self._timeout_seconds = timeout_seconds
        self._mutex = threading.Lock()
        self._db = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        try:
            self._db.execute("PRAGMA synchronous = FULL")
            with self._write_transaction():
                for statement in self._SCHEMA:
                    self._db.execute(statement)
        except BaseException:
            self._db.close()
            raise

    @contextmanager
    def _write_transaction(self) -> Iterator[None]:
        """Hold the file's write lock for the block, then commit, or roll back on an error."""
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self._db.execute("COMMIT")
        except BaseException:
            if self._db.in_transaction:
                self._db.execute("ROLLBACK")
            raise

    def count(self, key: str, request_id: str | None = None) -> int:
        """Record one call of key and return its new total.

        A repeated request_id is not counted again and returns the original answer.
        """
        _require_text("key", key)
        if request_id is not None:
            _require_text("request_id", request_id)
        with self._mutex, self._write_transaction():
            if request_id:
                row = self._db.execute(
                    "SELECT key, n FROM answered WHERE request_id = ?", (request_id,)
                ).fetchone()
                if row is not None:
                    if row[0] != key:
                        raise ValueError("request_id was already used with a different key")
                    return row[1]
            self._db.execute(
                "INSERT INTO totals (key, n) VALUES (?, 1) "
                "ON CONFLICT (key) DO UPDATE SET n = n + 1",
                (key,),
            )
            total = self._total(key)
            if request_id:
                self._db.execute(
                    "INSERT INTO answered (request_id, key, n) VALUES (?, ?, ?)",
                    (request_id, key, total),
                )
            return total

    def peek(self, key: str) -> int:
        """Return the total for key, or 0 if it was never counted."""
        _require_text("key", key)
        with self._mutex:
            return self._total(key)

    def close(self) -> None:
        """Close the file. The totals stay in it."""
        with self._mutex:
            self._db.close()

    def _total(self, key: str) -> int:
        rows = self._db.execute("SELECT n FROM totals WHERE key = ?", (key,)).fetchall()
        return rows[0][0] if rows else 0


class _Buffer(threading.local):
    """Calls that the current thread has recorded but not yet published."""

    def __init__(self) -> None:
        self.pending: defaultdict[Hashable, int] = defaultdict(int)
        self.size = 0


class EstimatingKeyCallCounter:
    """Approximate counter that batches calls per thread to reduce locking."""

    def __init__(self, max_held: int = 100) -> None:
        self._max_held = _require_int("max_held", max_held, 0)
        self._totals: dict[Hashable, int] = {}
        self._mutex = threading.Lock()
        self._buffer = _Buffer()

    def record(self, key: Hashable) -> None:
        """Record one call of key, publishing the buffer once it exceeds max_held calls."""
        buffer = self._buffer
        buffer.pending[key] += 1
        buffer.size += 1
        if buffer.size > self._max_held:
            self.flush()

    def flush(self) -> None:
        """Publish everything that the calling thread still holds back."""
        buffer = self._buffer
        if not buffer.size:
            return
        with self._mutex:
            for key, extra in buffer.pending.items():
                self._totals[key] = self._totals.get(key, 0) + extra
        buffer.pending.clear()
        buffer.size = 0

    def estimate(self, key: Hashable) -> int:
        """Return the published total for key, which may lag behind but is never too high."""
        with self._mutex:
            return self._totals.get(key, 0)


if __name__ == "__main__":
    counter = ThreadSafeKeyCallCounter()
    print([counter.count(k) for k in ["AAPL", "MSFT", "AAPL", "AAPL", "MSFT"]])
