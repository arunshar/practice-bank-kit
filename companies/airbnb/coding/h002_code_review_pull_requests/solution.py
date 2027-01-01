"""Corrected versions of the four practice pull requests in this folder.

PR 1 is the dashboard listing page, PR 2 is the payout job and PR 3 is the hold
service. PR 4 is Java, so this file holds a small Python model of its money and
date rules. The review comments that lead to these changes are in solution.md.
"""
from __future__ import annotations

import asyncio
import re
import sqlite3
import time
from collections.abc import Awaitable, Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from typing import Any, Protocol

# ---------------------------------------------------------------- PR 1


def search_listings(listings: Iterable[dict], city: str, page: int, page_size: int = 20) -> list[dict]:
    """Return one page of the active listings in a city, with each id at most once."""
    if page < 1 or page_size < 1:
        raise ValueError("page and page_size must be at least 1")
    seen_ids = set()  # local, so one request cannot affect the next one
    matches = []
    for listing in listings:
        if listing["city"] != city or listing["status"] != "active" or listing["id"] in seen_ids:
            continue
        seen_ids.add(listing["id"])
        matches.append(listing)
    start = (page - 1) * page_size
    return matches[start:start + page_size]  # the end of a slice is exclusive


def page_count(total: int, page_size: int = 20) -> int:
    """Return the number of pages needed to show every listing."""
    if total < 0 or page_size < 1:
        raise ValueError("total must not be negative and page_size must be at least 1")
    return (total + page_size - 1) // page_size


def average_rating(listing: dict) -> float | None:
    """Return the mean rating, or None when the listing has no ratings yet."""
    ratings = listing["ratings"]  # a missing key is a data bug, so let it raise
    return sum(ratings) / len(ratings) if ratings else None


def dashboard_summary(listings: Iterable[dict]) -> dict[str, Any]:
    """Return the count of rated listings and the id of the best one."""
    rated_count = 0
    top_id = None
    top_rating = None
    for listing in listings:
        rating = average_rating(listing)
        if rating is None:
            continue
        rated_count += 1
        if top_rating is None or rating > top_rating:  # strict, so the first listing wins a tie
            top_rating, top_id = rating, listing["id"]
    return {"rated_count": rated_count, "top_listing_id": top_id}


# ---------------------------------------------------------------- PR 2

PAYOUT_PATH = "/v1/payouts"


class PayoutRejected(Exception):
    """The provider refused an attempt. An earlier attempt with a lost reply may still have paid."""


class PayoutUncertain(Exception):
    """Nobody knows whether the payout went through."""


def payout_cents(nightly_cents: int, nights: int, fee_basis_points: int) -> int:
    """Return what the host receives in cents after the fee is taken."""
    if nightly_cents < 0 or nights < 1 or not 0 <= fee_basis_points <= 10_000:
        raise ValueError("invalid price, night count or fee")
    gross = nightly_cents * nights
    fee = (gross * fee_basis_points + 5_000) // 10_000  # half a cent rounds up
    return gross - fee


def is_payout_due(check_in: datetime, now: datetime) -> bool:
    """Return True when at least 24 hours have passed since check-in."""
    if check_in.utcoffset() is None or now.utcoffset() is None:
        raise ValueError("both datetimes need a UTC offset")
    # Subtraction of two datetimes that share a tzinfo ignores its clock changes,
    # so convert both to UTC first. The difference is then the real elapsed time.
    return now.astimezone(timezone.utc) - check_in.astimezone(timezone.utc) >= timedelta(hours=24)


class PayoutClient:
    """Sends payouts to the payment provider."""

    # These codes do not prove that the payout failed, so the client asks again.
    _RETRYABLE_4XX = {408, 409, 425, 429}

    def __init__(self, http: Any, max_attempts: int = 3, timeout_seconds: float = 5.0,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        if max_attempts < 1 or timeout_seconds <= 0:
            raise ValueError("max_attempts must be at least 1 and the timeout must be positive")
        self.http = http
        self.max_attempts = max_attempts
        self.timeout_seconds = timeout_seconds
        self.sleep = sleep

    def send(self, payout: dict) -> str:
        """Return the provider's id for the payout."""
        body = {name: payout[name] for name in ("host_id", "amount_cents", "currency")}
        # Every attempt, and every later rerun, must carry the same key.
        headers = {"Idempotency-Key": f"payout-{payout['id']}"}
        for attempt in range(self.max_attempts):
            if attempt > 0:
                self.sleep(0.5 * 2 ** (attempt - 1))
            try:
                response = self.http.post(PAYOUT_PATH, json=body, headers=headers,
                                          timeout=self.timeout_seconds)
            except OSError:  # covers TimeoutError, ConnectionError and requests' own errors
                continue
            status = response.status_code
            if 200 <= status < 300:
                try:
                    return response.json()["id"]
                except (ValueError, KeyError, TypeError) as error:
                    raise PayoutUncertain(f"payout {payout['id']}: unreadable reply") from error
            if 400 <= status < 500 and status not in self._RETRYABLE_4XX:
                raise PayoutRejected(f"payout {payout['id']}: status {status}")
        raise PayoutUncertain(f"payout {payout['id']}: no answer after {self.max_attempts} attempts")


def run_payouts(client: PayoutClient, payouts: Iterable[dict]) -> dict[str, list]:
    """Return the payout ids grouped under "paid", "rejected" and "uncertain"."""
    result: dict[str, list] = {"paid": [], "rejected": [], "uncertain": []}
    for payout in payouts:
        if payout["status"] not in ("pending", "uncertain"):
            continue  # a rerun of the job leaves finished payouts alone
        try:
            client.send(payout)
            outcome = "paid"
        except PayoutRejected:
            outcome = "rejected"
        except PayoutUncertain:
            outcome = "uncertain"
        payout["status"] = outcome
        result[outcome].append(payout["id"])
    return result


# ---------------------------------------------------------------- PR 3


class HoldExpired(Exception):
    """The guest no longer holds every night of the stay."""


class _NightTaken(Exception):
    """Internal signal that rolls back a hold when one of its nights is taken."""


class HoldService:
    """Holds the nights of a listing while a guest pays.

    The database owns the state. Its primary key allows one claim per listing
    and night, so the rule holds across threads, processes and web servers.
    """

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
            db.execute(
                """CREATE TABLE IF NOT EXISTS night_claims (
                       listing_id INTEGER NOT NULL,
                       night      TEXT    NOT NULL,
                       guest_id   INTEGER NOT NULL,
                       expires_at REAL,              -- NULL means booked
                       PRIMARY KEY (listing_id, night))""")

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        """Open a connection, take the write lock, then commit or roll back."""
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
            db.close()  # sqlite3's own `with db:` would leave the connection open

    @staticmethod
    def _nights(check_in: date, check_out: date) -> list[str]:
        if isinstance(check_in, datetime) or isinstance(check_out, datetime):
            raise ValueError("check_in and check_out must be dates without a clock part")
        if check_out <= check_in:
            raise ValueError("check_out must be after check_in")
        # The guest leaves on check_out, so that night is not part of the stay.
        return [(check_in + timedelta(days=k)).isoformat() for k in range((check_out - check_in).days)]

    def place_hold(self, listing_id: int, guest_id: int, check_in: date, check_out: date) -> bool:
        """Return True when the guest now holds every night of the stay, else False."""
        nights = self._nights(check_in, check_out)
        try:
            with self._transaction() as db:
                now = self.clock()  # read after the lock, because the wait can be long
                stay = (listing_id, nights[0], nights[-1])
                # Drop dead holds, and this guest's own hold so that a retry renews it.
                db.execute(
                    """DELETE FROM night_claims
                       WHERE listing_id = ? AND night BETWEEN ? AND ?
                         AND expires_at IS NOT NULL AND (expires_at <= ? OR guest_id = ?)""",
                    (*stay, now, guest_id))
                for night in nights:
                    added = db.execute(
                        """INSERT INTO night_claims VALUES (?, ?, ?, ?)
                           ON CONFLICT (listing_id, night) DO NOTHING""",
                        (listing_id, night, guest_id, now + self.ttl_seconds)).rowcount
                    if added != 1:
                        raise _NightTaken
        except _NightTaken:  # the rollback undid everything
            return False
        # Other database errors, such as a missing guest id, reach the caller.
        return True

    def confirm(self, listing_id: int, guest_id: int, check_in: date, check_out: date) -> None:
        """Raise HoldExpired unless the guest still holds every night, else book the stay."""
        nights = self._nights(check_in, check_out)
        with self._transaction() as db:
            updated = db.execute(
                """UPDATE night_claims SET expires_at = NULL
                   WHERE listing_id = ? AND night BETWEEN ? AND ? AND guest_id = ?
                     AND (expires_at IS NULL OR expires_at > ?)""",
                (listing_id, nights[0], nights[-1], guest_id, self.clock())).rowcount
            if updated != len(nights):
                raise HoldExpired(f"listing {listing_id}: {updated} of {len(nights)} nights held")

    def sweep(self) -> int:
        """Return the number of expired nights that were removed."""
        with self._transaction() as db:
            return db.execute("DELETE FROM night_claims WHERE expires_at <= ?",
                              (self.clock(),)).rowcount


class Mailer(Protocol):
    """Anything with an async send method."""

    def send(self, guest_id: int) -> Awaitable[Any]: ...


async def notify_guests(mailer: Mailer, guest_ids: Sequence[int], timeout_seconds: float = 5.0) -> list[int]:
    """Return the guest ids whose message failed."""

    async def send_one(guest_id: int) -> None:
        await asyncio.wait_for(mailer.send(guest_id), timeout_seconds)

    # gather keeps a reference to every task and waits for all of them.
    results = await asyncio.gather(*(send_one(g) for g in guest_ids), return_exceptions=True)
    return [g for g, outcome in zip(guest_ids, results) if isinstance(outcome, BaseException)]


# ---------------------------------------------------------------- PR 4 (Python model of the Java rules)

MAX_LONG = 2 ** 63 - 1


def count_nights(check_in: str, check_out: str) -> int:
    """Return the number of nights between two YYYY-MM-DD days."""
    days = []
    for text in (check_in, check_out):
        match = re.fullmatch(r"([0-9]{4})-([0-9]{2})-([0-9]{2})", text)
        if match is None:
            raise ValueError(f"not a YYYY-MM-DD day: {text!r}")
        days.append(date(*map(int, match.groups())))  # raises ValueError for 31 February
    if days[1] <= days[0]:
        raise ValueError("check_out must be after check_in")
    return (days[1] - days[0]).days


def quote_total(nightly_minor: int, nights: int, cleaning_minor: int) -> int:
    """Return the full price in minor currency units."""
    if nightly_minor < 0 or nights < 1 or cleaning_minor < 0:
        raise ValueError("amounts must not be negative and nights must be at least 1")
    total = nightly_minor * nights + cleaning_minor
    if total > MAX_LONG:  # Java raises here through Math.multiplyExact and Math.addExact
        raise OverflowError("the total does not fit in a signed 64-bit integer")
    return total
