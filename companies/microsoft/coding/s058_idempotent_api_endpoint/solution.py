"""s058: an API endpoint that runs a retried request once per Idempotency-Key."""

from __future__ import annotations

import hashlib
import math
import sqlite3
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Mapping

KEY_HEADER = "Idempotency-Key"
REPLAY_HEADER = "Idempotency-Replayed"
MAX_KEY_LENGTH = 255

# Tables for the variant that shares one database between servers.
PAYMENT_SCHEMA = """
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id TEXT NOT NULL,
    amount_cents INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS idempotency (
    client_id TEXT NOT NULL,
    idem_key TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    payment_id INTEGER NOT NULL,
    expires_at REAL NOT NULL,
    PRIMARY KEY (client_id, idem_key)
);
"""


@dataclass(frozen=True)
class Request:
    """One HTTP request. client_id is the caller that authentication identified."""

    client_id: str
    method: str
    path: str
    body: bytes = b""
    headers: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Response:
    """One HTTP response."""

    status: int
    body: bytes = b""
    headers: Mapping[str, str] = field(default_factory=dict)


class _Record:
    """The state of one key. response is None while the first call still runs."""

    __slots__ = ("fingerprint", "done", "response")

    def __init__(self, fingerprint: bytes) -> None:
        self.fingerprint = fingerprint
        self.done = threading.Event()
        self.response: Response | None = None


def _fingerprint(request: Request) -> bytes:
    """Hash method, path and body. Length prefixes keep the fields apart."""
    digest = hashlib.sha256()
    for part in (request.method.encode(), request.path.encode(), request.body):
        digest.update(len(part).to_bytes(8, "big"))
        digest.update(part)
    return digest.digest()


def _read_key(headers: Mapping[str, str]) -> str | None:
    """Return the trimmed key, or None when it is missing, repeated or malformed."""
    values = [v for name, v in headers.items() if name.lower() == KEY_HEADER.lower()]
    if len(values) != 1:
        return None
    key = values[0].strip(" \t")
    if not 1 <= len(key) <= MAX_KEY_LENGTH:
        return None
    if any(not "!" <= ch <= "~" for ch in key):  # visible ASCII only
        return None
    return key


def _is_valid(response: object) -> bool:
    """Check the parts that the endpoint compares, stores and sends."""
    return (
        isinstance(response, Response)
        and isinstance(response.status, int)
        and isinstance(response.body, bytes)
    )


def _copy(response: Response, replayed: bool = False) -> Response:
    """Copy a response, so no caller can change the stored headers."""
    headers = dict(response.headers)
    if replayed:
        headers[REPLAY_HEADER] = "true"
    return Response(response.status, response.body, headers)


class IdempotentEndpoint:
    """Wrap a handler so that retries with the same key get the first outcome.

    handler maps a Request to a Response. ttl_seconds is how long a finished
    outcome can be replayed. wait_timeout is how many real seconds a retry may
    wait for a first call that is still running, and 0 means do not wait.
    clock returns the current time in seconds and must never go backward.
    Raise ValueError for a ttl_seconds that is not positive and finite, or for
    a wait_timeout that is negative, not finite or above threading.TIMEOUT_MAX.
    """

    def __init__(
        self,
        handler: Callable[[Request], Response],
        ttl_seconds: float,
        wait_timeout: float = 10.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if not (math.isfinite(ttl_seconds) and ttl_seconds > 0):
            raise ValueError("ttl_seconds must be positive and finite")
        if not 0 <= wait_timeout <= threading.TIMEOUT_MAX:  # also rejects NaN
            raise ValueError("wait_timeout is out of range")
        self._handler = handler
        self._ttl = ttl_seconds
        self._wait_timeout = wait_timeout
        self._clock = clock
        self._lock = threading.Lock()  # guards the two containers below
        self._records: dict[tuple[str, str], _Record] = {}
        # (expiry time, identity) in completion order. The TTL is constant and
        # the clock never goes backward, so this queue is sorted by expiry.
        self._expiries: deque[tuple[float, tuple[str, str]]] = deque()

    def handle(self, request: Request) -> Response:
        """Return the response for one request. Safe to call from many threads.

        400: the key is missing, repeated or malformed.
        422: the key is already held by a different method, path or body.
        409: the first call is still running after wait_timeout.
        500: the handler raised an Exception or returned no valid Response.
        Otherwise return the handler's own response. A replay also carries the
        REPLAY_HEADER header with the value "true".
        Raise ValueError when client_id is empty.
        """
        if not request.client_id:
            raise ValueError("client_id must not be empty")
        key = _read_key(request.headers)
        if key is None:
            return Response(400, b"a valid Idempotency-Key header is required")
        identity = (request.client_id, key)
        fingerprint = _fingerprint(request)

        # Look up and claim in one critical section. A gap between the two
        # steps would let two threads both believe they came first.
        with self._lock:
            self._drop_expired()
            record = self._records.get(identity)
            is_first = record is None
            if record is None:
                record = _Record(fingerprint)
                self._records[identity] = record

        if is_first:
            return self._run(request, identity, record)
        if record.fingerprint != fingerprint:
            return Response(422, b"this key was used with a different request")
        if not record.done.wait(self._wait_timeout):
            return Response(409, b"the first call is still running", {"Retry-After": "1"})
        assert record.response is not None  # set before done
        return _copy(record.response, replayed=True)

    def evict_expired(self) -> int:
        """Remove every expired outcome now and return how many were removed."""
        with self._lock:
            return self._drop_expired()

    def __len__(self) -> int:
        """Return how many keys are held, counting calls that still run."""
        with self._lock:
            return len(self._records)

    def _run(self, request: Request, identity: tuple[str, str], record: _Record) -> Response:
        """Run the handler outside the lock, then publish its outcome."""
        outcome = Response(500, b"internal error")
        try:
            response = self._handler(request)
            if not _is_valid(response):
                raise TypeError("the handler must return a valid Response")
            outcome = _copy(response)
        except Exception:
            pass  # a real service logs this. The caller gets the 500 above.
        finally:
            # This also runs for KeyboardInterrupt, so waiters never hang.
            self._finish(identity, record, outcome)
        return _copy(outcome)

    def _finish(self, identity: tuple[str, str], record: _Record, outcome: Response) -> None:
        with self._lock:
            record.response = outcome
            if outcome.status < 500:
                self._expiries.append((self._clock() + self._ttl, identity))
            else:
                del self._records[identity]  # a later retry may run again
            # Inside the lock, so nobody sees a finished key that looks busy.
            record.done.set()

    def _drop_expired(self) -> int:
        """Pop expired outcomes. The caller holds the lock."""
        now = self._clock()
        removed = 0
        while self._expiries and self._expiries[0][0] <= now:
            _, identity = self._expiries.popleft()
            del self._records[identity]
            removed += 1
        return removed


def create_payment_once(
    conn: sqlite3.Connection,
    client_id: str,
    key: str,
    amount_cents: int,
    now: float,
    ttl_seconds: float,
) -> tuple[int, int | None, bool]:
    """Create one payment per (client_id, key) in a database with PAYMENT_SCHEMA.

    Return (status, payment id, replayed): (201, id, False) for a new payment,
    (201, id, True) for a retry, and (422, None, False) when the live key
    belongs to another amount. A key is live while now < creation time + ttl_seconds.
    Any error leaves both tables unchanged. Raise ValueError for an empty
    client_id or key, an amount or TTL that is not positive, or a connection
    that is already inside a transaction.
    """
    if not client_id or not key or amount_cents <= 0 or not ttl_seconds > 0:
        raise ValueError("client_id, key, amount_cents and ttl_seconds must be valid")
    if conn.in_transaction:
        raise ValueError("the connection already has an open transaction")
    conn.execute("BEGIN IMMEDIATE")  # one writer at a time, across processes
    try:
        conn.execute(
            "DELETE FROM idempotency WHERE client_id = ? AND idem_key = ? AND expires_at <= ?",
            (client_id, key, now),
        )
        row = conn.execute(
            "SELECT amount_cents, payment_id FROM idempotency WHERE client_id = ? AND idem_key = ?",
            (client_id, key),
        ).fetchone()
        if row is None:
            payment_id = conn.execute(
                "INSERT INTO payments (client_id, amount_cents) VALUES (?, ?)",
                (client_id, amount_cents),
            ).lastrowid
            conn.execute(
                "INSERT INTO idempotency VALUES (?, ?, ?, ?, ?)",
                (client_id, key, amount_cents, payment_id, now + ttl_seconds),
            )
            result = (201, payment_id, False)
        elif row[0] != amount_cents:
            result = (422, None, False)
        else:
            result = (201, row[1], True)
        # Plain SQL, because conn.commit() does nothing when autocommit=True.
        conn.execute("COMMIT")  # the payment and its key become visible together
        return result
    except BaseException:
        if conn.in_transaction:  # some errors make SQLite roll back by itself
            conn.execute("ROLLBACK")
        raise
