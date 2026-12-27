"""Study model for the AI-assisted debugging round: a small money-transfer backend.

The broken version of this module is broken_app.py. Both have the same public names.
"""

from __future__ import annotations

import re
import threading
from typing import Any, Mapping, NamedTuple, Optional, Protocol
from urllib.parse import unquote


class UnknownAccount(Exception):
    """Raised when an account id was never opened."""


class InsufficientFunds(Exception):
    """Raised when the source holds less money than the transfer needs."""


class RequestConflict(Exception):
    """Raised when a request id comes back with a different source, target or amount."""


class HistoryEntry(NamedTuple):
    """One line of an account's history. change_cents is negative for money sent."""

    transfer_id: int
    other_account: str
    change_cents: int
    balance_after: int


class Store(Protocol):
    """The storage that a Ledger needs."""

    def read(self, account_id: str) -> Optional[int]:
        """Return the balance in cents, or None when the account does not exist."""

    def write(self, balances: Mapping[str, int]) -> None:
        """Save every given balance, or raise an exception and save none of them."""


class MemoryStore:
    """A Store that keeps balances in memory."""

    def __init__(self) -> None:
        self._balances: dict[str, int] = {}

    def read(self, account_id: str) -> Optional[int]:
        """Return the balance in cents, or None when the account does not exist."""
        return self._balances.get(account_id)

    def write(self, balances: Mapping[str, int]) -> None:
        """Save every given balance, or raise an exception and save none of them."""
        self._balances.update(balances)


_AMOUNT = re.compile(r"([0-9]+)(?:\.([0-9]{1,2}))?")


def parse_amount(text: str) -> int:
    """Return the number of cents in an amount typed in dollars, such as "12", "12.5" or "12.50".

    Raise ValueError for any other form, including signs, spaces and a third decimal digit.
    """
    match = _AMOUNT.fullmatch(text) if isinstance(text, str) else None
    if match is None:
        raise ValueError("an amount looks like 12, 12.5 or 12.50")
    dollars, fraction = match.group(1), match.group(2) or ""
    # Whole-number arithmetic only: a binary float cannot hold 19.99 exactly.
    return int(dollars) * 100 + int(fraction.ljust(2, "0"))


def _check_id(value: Any, name: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")


def _check_whole(value: Any, name: str, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


class Ledger:
    """Accounts with balances in cents, and transfers between them."""

    def __init__(self, store: Optional[Store] = None) -> None:
        """Use the given store, or a new MemoryStore when none is given."""
        self._store: Store = MemoryStore() if store is None else store
        # One lock makes "read both balances, decide, write both" a single step.
        self._lock = threading.Lock()
        self._next_transfer_id = 1
        self._history: dict[str, list[HistoryEntry]] = {}
        # request id -> ((source, target, cents), transfer id)
        self._finished: dict[str, tuple[tuple[str, str, int], int]] = {}

    def open_account(self, account_id: str, opening_cents: int = 0) -> None:
        """Open an account. Raise ValueError for bad input or an id that is already in use."""
        _check_id(account_id, "account id")
        _check_whole(opening_cents, "opening balance", 0)
        with self._lock:
            if self._store.read(account_id) is not None:
                raise ValueError("the account id is already in use")
            self._store.write({account_id: opening_cents})

    def balance(self, account_id: str) -> int:
        """Return the balance in cents. Raise UnknownAccount for an id that was never opened."""
        with self._lock:
            return self._read(account_id)

    def transfer(self, source: str, target: str, cents: int, request_id: Optional[str] = None) -> int:
        """Move cents from source to target and return the transfer id (1, 2, 3, ...).

        A repeated request_id with the same source, target and cents returns the first
        transfer id and moves nothing. The same request_id with other details raises
        RequestConflict. Raise ValueError for bad input or equal accounts, UnknownAccount
        for a missing account, and InsufficientFunds when source holds less than cents.
        A call that raises changes nothing.
        """
        _check_id(source, "source")
        _check_id(target, "target")
        _check_whole(cents, "amount", 1)
        if request_id is not None:
            _check_id(request_id, "request id")
        if source == target:
            raise ValueError("source and target must differ")
        details = (source, target, cents)

        with self._lock:
            if request_id is not None and request_id in self._finished:
                first_details, first_id = self._finished[request_id]
                if first_details != details:
                    raise RequestConflict("this request id was used for another transfer")
                return first_id

            # Every check happens before the first change.
            source_after = self._read(source) - cents
            target_after = self._read(target) + cents
            if source_after < 0:
                raise InsufficientFunds("the source does not hold enough money")

            # One write carries both sides, so no one can see or keep half a transfer.
            self._store.write({source: source_after, target: target_after})

            transfer_id = self._next_transfer_id
            self._next_transfer_id += 1
            self._history.setdefault(source, []).append(
                HistoryEntry(transfer_id, target, -cents, source_after))
            self._history.setdefault(target, []).append(
                HistoryEntry(transfer_id, source, cents, target_after))
            if request_id is not None:
                self._finished[request_id] = (details, transfer_id)
            return transfer_id

    def history(self, account_id: str, limit: Optional[int] = None) -> list[HistoryEntry]:
        """Return the account's transfers, newest first, and at most limit of them.

        None means no limit. Raise UnknownAccount for an id that was never opened, and
        ValueError when limit is not an integer of at least 0.
        """
        if limit is not None:
            _check_whole(limit, "limit", 0)
        with self._lock:
            self._read(account_id)
            entries = self._history.get(account_id, [])
            count = len(entries) if limit is None else min(limit, len(entries))
            return [entries[-1 - step] for step in range(count)]

    def _read(self, account_id: str) -> int:
        balance = self._store.read(account_id)
        if balance is None:
            raise UnknownAccount(f"no account {account_id!r}")
        return balance


def handle_request(ledger: Ledger, method: str, path: str,
                   body: Optional[Mapping[str, Any]] = None) -> tuple[int, dict[str, Any]]:
    """Answer one HTTP request with (status, JSON-ready reply).

    GET /accounts/<id> replies 200 with account and balance_cents.
    GET /accounts/<id>/history replies 200 with account and entries. Each entry has
    transfer_id, other_account, change_cents and balance_after, newest first.
    POST /transfers takes from, to, amount (text in dollars) and an optional request_id,
    and replies 201 with transfer_id.
    An error replies with the key error: 400 for bad input, 404 for an unknown account
    or route, and 409 for too little money or a reused request id.
    """
    parts = [unquote(part) for part in path.split("/")[1:]]
    try:
        if method == "GET" and len(parts) == 2 and parts[0] == "accounts":
            return 200, {"account": parts[1], "balance_cents": ledger.balance(parts[1])}
        if method == "GET" and len(parts) == 3 and parts[0] == "accounts" and parts[2] == "history":
            entries = [entry._asdict() for entry in ledger.history(parts[1])]
            return 200, {"account": parts[1], "entries": entries}
        if method == "POST" and parts == ["transfers"]:
            if not isinstance(body, Mapping):
                raise ValueError("the body must be a JSON object")
            transfer_id = ledger.transfer(body.get("from"), body.get("to"),
                                          parse_amount(body.get("amount")), body.get("request_id"))
            return 201, {"transfer_id": transfer_id}
    except ValueError as error:
        return 400, {"error": str(error)}
    except UnknownAccount as error:
        return 404, {"error": str(error)}
    except (InsufficientFunds, RequestConflict) as error:
        return 409, {"error": str(error)}
    return 404, {"error": "no such route"}
