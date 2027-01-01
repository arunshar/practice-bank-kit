"""Rewrite of the four reviewed pull requests.

The module covers the dashboard search, the host payout job, the hold service
and the date and money rules of the Java quote service. Money is always an
integer number of minor units, and the database owns all hold state.
"""
from __future__ import annotations

import asyncio
import re
import sqlite3
import time
from collections.abc import Awaitable, Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from typing import Any, Protocol

# ---------------------------------------------------------------------------
# Dashboard search
# ---------------------------------------------------------------------------


def search_listings(listings: Iterable[dict], city: str, page: int, page_size: int = 20) -> list[dict]:
    """Return one page of the active listings in a city. Pages start at 1."""
    if page < 1 or page_size < 1:
        raise ValueError("page and page_size must be at least 1")
    unique: dict[Any, dict] = {}
    for listing in listings:
        if listing["city"] == city and listing["status"] == "active":
            unique.setdefault(listing["id"], listing)
    offset = (page - 1) * page_size
    return list(unique.values())[offset:offset + page_size]


def page_count(total: int, page_size: int = 20) -> int:
    """Return the number of pages needed to show `total` listings."""
    if total < 0 or page_size < 1:
        raise ValueError("total must not be negative and page_size must be at least 1")
    full_pages, remainder = divmod(total, page_size)
    return full_pages + (1 if remainder else 0)


def average_rating(listing: dict) -> float | None:
    """Return the mean rating, or None when the listing has no ratings."""
    ratings = listing["ratings"]
    if not ratings:
        return None
    return sum(ratings) / len(ratings)


def dashboard_summary(listings: Iterable[dict]) -> dict[str, Any]:
    """Return the number of rated listings and the id of the best rated one."""
    rated = [(rating, listing["id"]) for listing in listings
             if (rating := average_rating(listing)) is not None]
    if not rated:
        return {"rated_count": 0, "top_listing_id": None}
    _, top_id = max(rated, key=lambda pair: pair[0])
    return {"rated_count": len(rated), "top_listing_id": top_id}


# ---------------------------------------------------------------------------
# Host payouts
# ---------------------------------------------------------------------------

PAYOUT_PATH = "/v1/payouts"
PAYOUT_DELAY = timedelta(hours=24)
BASIS_POINTS = 10_000


class PayoutRejected(Exception):
    """The provider refused an attempt. An earlier attempt with a lost reply may still have paid."""


class PayoutUncertain(Exception):
    """The outcome of the payout is unknown."""


def payout_cents(nightly_cents: int, nights: int, fee_basis_points: int) -> int:
    """Return the cents that the host receives. The fee rounds half up."""
    if nightly_cents < 0 or nights < 1 or not 0 <= fee_basis_points <= BASIS_POINTS:
        raise ValueError("invalid price, night count or fee")
    gross = nightly_cents * nights
    fee = (gross * fee_basis_points + BASIS_POINTS // 2) // BASIS_POINTS
    return gross - fee


def is_payout_due(check_in: datetime, now: datetime) -> bool:
    """Return True once 24 hours have passed since check-in."""
    if check_in.utcoffset() is None or now.utcoffset() is None:
        raise ValueError("both datetimes need a UTC offset")
    return now - check_in >= PAYOUT_DELAY


class PayoutClient:
    """Sends payouts to the provider with retries and a stable idempotency key."""

    _RETRYABLE_CLIENT_ERRORS = frozenset({408, 409, 425, 429})

    def __init__(self, http: Any, max_attempts: int = 3, timeout_seconds: float = 5.0,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        if max_attempts < 1 or timeout_seconds <= 0:
            raise ValueError("max_attempts must be at least 1 and the timeout must be positive")
        self.http = http
        self.max_attempts = max_attempts
        self.timeout_seconds = timeout_seconds
        self.sleep = sleep

    def send(self, payout: dict) -> str:
        """Send one payout and return the provider's id for it."""
        payout_id = payout["id"]
        body = {
            "host_id": payout["host_id"],
            "amount_cents": payout["amount_cents"],
            "currency": payout["currency"],
        }
        headers = {"Idempotency-Key": f"payout-{payout_id}"}
        delay = 0.5
        for attempt in range(1, self.max_attempts + 1):
            try:
                response = self.http.post(PAYOUT_PATH, json=body, headers=headers,
                                          timeout=self.timeout_seconds)
            except OSError:
                response = None
            if response is not None:
                status = response.status_code
                if 200 <= status < 300:
                    return self._transfer_id(payout_id, response)
                if 400 <= status < 500 and status not in self._RETRYABLE_CLIENT_ERRORS:
                    raise PayoutRejected(f"payout {payout_id}: status {status}")
            if attempt < self.max_attempts:
                self.sleep(delay)
                delay *= 2
        raise PayoutUncertain(f"payout {payout_id}: no answer after {self.max_attempts} attempts")

    @staticmethod
    def _transfer_id(payout_id: Any, response: Any) -> str:
        try:
            return response.json()["id"]
        except (ValueError, KeyError, TypeError) as error:
            raise PayoutUncertain(f"payout {payout_id}: unreadable reply") from error


def run_payouts(client: PayoutClient, payouts: Iterable[dict]) -> dict[str, list]:
    """Send every open payout, record its status, and return the ids by outcome."""
    result: dict[str, list] = {"paid": [], "rejected": [], "uncertain": []}
    for payout in payouts:
        if payout["status"] not in {"pending", "uncertain"}:
            continue
        try:
            client.send(payout)
        except PayoutRejected:
            outcome = "rejected"
        except PayoutUncertain:
            outcome = "uncertain"
        else:
            outcome = "paid"
        payout["status"] = outcome
        result[outcome].append(payout["id"])
    return result


# ---------------------------------------------------------------------------
# Holds
# ---------------------------------------------------------------------------


class HoldExpired(Exception):
    """The guest no longer holds every night of the stay."""


class HoldService:
    """Holds the nights of a listing while a guest pays.

    Each claimed night is one row in a shared SQLite file. The primary key
    allows one claim per listing and night across threads and web servers.
    A row with a NULL expiry is a confirmed booking.
    """

    _SCHEMA = """
        CREATE TABLE IF NOT EXISTS night_claims (
            listing_id INTEGER NOT NULL,
            night      TEXT    NOT NULL,
            guest_id   INTEGER NOT NULL,
            expires_at REAL,
            PRIMARY KEY (listing_id, night)
        )"""

    def __init__(self, database_path: str, ttl_seconds: float = 600,
                 clock: Callable[[], float] = time.time) -> None:
        if not database_path or database_path == ":memory:":
            raise ValueError("the database must be a file that every server can open")
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        self.database_path = database_path
        self.ttl_seconds = ttl_seconds
        self.clock = clock
        with self._transaction() as db:
            db.execute(self._SCHEMA)

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        """Open a connection and run the block in one write transaction."""
        db = sqlite3.connect(self.database_path, timeout=30, isolation_level=None)
        try:
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db
            except BaseException:
                db.execute("ROLLBACK")
                raise
            db.execute("COMMIT")
        finally:
            db.close()

    @staticmethod
    def _nights(check_in: date, check_out: date) -> list[str]:
        """Return the ISO dates of the stay, without the check-out day."""
        if isinstance(check_in, datetime) or isinstance(check_out, datetime):
            raise ValueError("check_in and check_out must be dates without a clock part")
        count = (check_out - check_in).days
        if count < 1:
            raise ValueError("check_out must be after check_in")
        return [(check_in + timedelta(days=offset)).isoformat() for offset in range(count)]

    def place_hold(self, listing_id: int, guest_id: int, check_in: date, check_out: date) -> bool:
        """Hold every night of the stay. Return False when a night is taken."""
        nights = self._nights(check_in, check_out)
        with self._transaction() as db:
            now = self.clock()
            db.execute(
                """DELETE FROM night_claims
                   WHERE listing_id = ? AND night BETWEEN ? AND ?
                     AND expires_at IS NOT NULL
                     AND (expires_at <= ? OR guest_id = ?)""",
                (listing_id, nights[0], nights[-1], now, guest_id))
            for night in nights:
                cursor = db.execute(
                    """INSERT INTO night_claims (listing_id, night, guest_id, expires_at)
                       VALUES (?, ?, ?, ?)
                       ON CONFLICT (listing_id, night) DO NOTHING""",
                    (listing_id, night, guest_id, now + self.ttl_seconds))
                if cursor.rowcount != 1:
                    return False
        return True

    def confirm(self, listing_id: int, guest_id: int, check_in: date, check_out: date) -> None:
        """Turn a live hold into a booking, or raise HoldExpired."""
        nights = self._nights(check_in, check_out)
        with self._transaction() as db:
            cursor = db.execute(
                """UPDATE night_claims SET expires_at = NULL
                   WHERE listing_id = ? AND guest_id = ? AND night BETWEEN ? AND ?
                     AND (expires_at IS NULL OR expires_at > ?)""",
                (listing_id, guest_id, nights[0], nights[-1], self.clock()))
            if cursor.rowcount != len(nights):
                raise HoldExpired(
                    f"listing {listing_id}: {cursor.rowcount} of {len(nights)} nights held")

    def sweep(self) -> int:
        """Delete expired holds and return how many nights were freed."""
        with self._transaction() as db:
            cursor = db.execute("DELETE FROM night_claims WHERE expires_at <= ?", (self.clock(),))
            return cursor.rowcount


class Mailer(Protocol):
    """Anything with an async send method."""

    def send(self, guest_id: int) -> Awaitable[Any]: ...


async def notify_guests(mailer: Mailer, guest_ids: Sequence[int], timeout_seconds: float = 5.0) -> list[int]:
    """Message every guest concurrently and return the ids whose message failed."""

    async def send_one(guest_id: int) -> None:
        await asyncio.wait_for(mailer.send(guest_id), timeout_seconds)

    outcomes = await asyncio.gather(*(send_one(guest_id) for guest_id in guest_ids),
                                    return_exceptions=True)
    return [guest_id for guest_id, outcome in zip(guest_ids, outcomes)
            if isinstance(outcome, BaseException)]


# ---------------------------------------------------------------------------
# Quotes
# ---------------------------------------------------------------------------

MAX_LONG = 2 ** 63 - 1
_DAY_PATTERN = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})")


def _parse_day(text: str) -> date:
    match = _DAY_PATTERN.fullmatch(text)
    if match is None:
        raise ValueError(f"not a YYYY-MM-DD day: {text!r}")
    year, month, day = map(int, match.groups())
    return date(year, month, day)


def count_nights(check_in: str, check_out: str) -> int:
    """Return the number of nights between two YYYY-MM-DD days."""
    nights = (_parse_day(check_out) - _parse_day(check_in)).days
    if nights < 1:
        raise ValueError("check_out must be after check_in")
    return nights


def quote_total(nightly_minor: int, nights: int, cleaning_minor: int) -> int:
    """Return the full price of a stay in minor currency units."""
    if nightly_minor < 0 or nights < 1 or cleaning_minor < 0:
        raise ValueError("amounts must not be negative and nights must be at least 1")
    subtotal = nightly_minor * nights
    if subtotal > MAX_LONG:
        raise OverflowError("the total does not fit in a signed 64-bit integer")
    return subtotal + cleaning_minor
