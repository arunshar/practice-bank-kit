"""j024: Payment reconciliation with a clearing API.

Public entry points, in the order of the four parts:

Part 1  parse_payments, load_payments, format_payments, summarize
Part 2  build_entries, format_clearing_file, parse_clearing_file, ClearingClient
Part 3  reconcile_by_id, reconcile_by_time (variant), report_payload
Part 4  apply_disputes, report_payload with disputes, run_reconciliation

The client takes a `send` function (Request -> Response). The same code
therefore runs against a real server or against a fake one in a test.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import time
import urllib.error
import urllib.request
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Optional, Sequence, Union

ID_WIDTH = 12
TIMESTAMP_WIDTH = 14
AMOUNT_WIDTH = 12
CURRENCY_WIDTH = 3

_ASCII_DIGITS = frozenset("0123456789")
_LOWER_LETTERS = frozenset("abcdefghijklmnopqrstuvwxyz")
_TIME_FORMAT = "%Y%m%d%H%M%S"
_MAX_TIME = 253402300799  # 9999-12-31 23:59:59 UTC, the last 4-digit year
_RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})


# --------------------------------------------------------------------------
# Records
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Payment:
    """One payment. amount is in the smallest currency unit."""

    merchant: str
    amount: int
    currency: str
    transaction_id: Optional[str] = None
    created: Optional[int] = None


@dataclass(frozen=True)
class CurrencySummary:
    """The number of payments in one currency and the sum of their amounts."""

    count: int
    total: int


@dataclass(frozen=True)
class ClearingEntry:
    """One line of the clearing file. timestamp is in Unix seconds, UTC."""

    transaction_id: str
    timestamp: int
    amount: int
    currency: str


@dataclass(frozen=True)
class BankRecord:
    """One bank transaction. transaction_id is None when the bank has none."""

    bank_id: str
    timestamp: int
    amount: int
    currency: str
    transaction_id: Optional[str] = None


@dataclass(frozen=True)
class Dispute:
    """One contested payment. amount may be less than the whole payment."""

    dispute_id: str
    transaction_id: str
    amount: int
    currency: str
    status: str = "open"


@dataclass(frozen=True)
class Pair:
    """A clearing entry and the bank record that belongs to it."""

    entry: ClearingEntry
    record: BankRecord


@dataclass
class Reconciliation:
    """The result of comparing a clearing file with the bank records.

    Every entry and every bank record appears in exactly one of the lists.
    """

    matched: list[Pair] = field(default_factory=list)
    mismatched: list[Pair] = field(default_factory=list)
    missing_in_bank: list[ClearingEntry] = field(default_factory=list)
    unexpected_in_bank: list[BankRecord] = field(default_factory=list)


@dataclass
class DisputeOutcome:
    """The effect of the disputes. All totals are keyed by currency."""

    applied: list[Dispute]
    unresolved: list[Dispute]
    matched_totals: dict[str, int]
    disputed_totals: dict[str, int]
    settled_totals: dict[str, int]


# --------------------------------------------------------------------------
# Field checks, shared by every parser
# --------------------------------------------------------------------------


def _load_json(text: str) -> Any:
    """Parse JSON and raise ValueError for any bad text."""
    try:
        return json.loads(text)  # JSONDecodeError is a ValueError
    except RecursionError:
        raise ValueError("the JSON is nested too deeply") from None


def _check_amount(value: Any) -> int:
    # bool is a subclass of int, so isinstance would let True through.
    if type(value) is not int or value < 0:
        raise ValueError(f"amount must be a non-negative integer: {value!r}")
    if value >= 10**AMOUNT_WIDTH:
        raise ValueError(f"amount does not fit in {AMOUNT_WIDTH} digits: {value}")
    return value


def _check_currency(value: Any) -> str:
    # isascii comes first, because the Kelvin sign lowers to a plain "k".
    if isinstance(value, str) and value.isascii():
        lowered = value.lower()
        if len(lowered) == CURRENCY_WIDTH and set(lowered) <= _LOWER_LETTERS:
            return lowered
    raise ValueError(f"currency must be three ASCII letters: {value!r}")


def _check_transaction_id(value: Any) -> str:
    # Printable ASCII without the space (padding) and the comma (separator).
    if (
        isinstance(value, str)
        and 1 <= len(value) <= ID_WIDTH
        and all("!" <= ch <= "~" and ch != "," for ch in value)
    ):
        return value
    raise ValueError(f"bad transaction ID: {value!r}")


def _check_time(value: Any) -> int:
    if type(value) is not int or not 0 <= value <= _MAX_TIME:
        raise ValueError(f"bad Unix time: {value!r}")
    return value


def _check_text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string: {value!r}")
    return value


def _format_time(timestamp: int) -> str:
    moment = datetime.fromtimestamp(_check_time(timestamp), timezone.utc)
    return moment.strftime(_TIME_FORMAT)


def _parse_time(text: Any) -> int:
    # strptime is lenient about digit counts, so the shape is checked first.
    if (
        not isinstance(text, str)
        or len(text) != TIMESTAMP_WIDTH
        or not set(text) <= _ASCII_DIGITS
    ):
        raise ValueError(f"bad timestamp: {text!r}")
    moment = datetime.strptime(text, _TIME_FORMAT).replace(tzinfo=timezone.utc)
    return _check_time(int(moment.timestamp()))


def _check_unique(ids: Iterable[str], name: str) -> None:
    seen: set[str] = set()
    for value in ids:
        if value in seen:
            raise ValueError(f"duplicate {name}: {value!r}")
        seen.add(value)


# --------------------------------------------------------------------------
# Part 1: read payment data
# --------------------------------------------------------------------------


def parse_payments(text: str) -> list[Payment]:
    """Return the payments in one JSON document, in order.

    Raise ValueError when the document or any record is malformed.
    """
    rows = _load_json(text)
    if not isinstance(rows, list):
        raise ValueError("payment data must be a JSON list")
    payments = []
    for index, row in enumerate(rows):
        try:
            if not isinstance(row, dict):
                raise ValueError("not an object")
            raw_id, created = row.get("id"), row.get("created")
            payments.append(
                Payment(
                    merchant=_check_text(row.get("merchant"), "merchant"),
                    amount=_check_amount(row.get("amt")),
                    currency=_check_currency(row.get("currency")),
                    transaction_id=(
                        None if raw_id is None else _check_transaction_id(raw_id)
                    ),
                    created=None if created is None else _check_time(created),
                )
            )
        except ValueError as error:
            raise ValueError(f"payment {index}: {error}") from error
    return payments


def load_payments(paths: Iterable[Union[str, Path]]) -> list[Payment]:
    """Return the payments of all files, in file order and then record order.

    Raise ValueError that names the file when its content is malformed.
    """
    payments: list[Payment] = []
    for path in paths:
        try:
            payments.extend(parse_payments(Path(path).read_text(encoding="utf-8")))
        except ValueError as error:
            raise ValueError(f"{path}: {error}") from error
    return payments


def format_payments(payments: Sequence[Payment]) -> str:
    """Return one aligned line per payment: merchant, amount and currency.

    The merchant is left-aligned and the amount is right-aligned, each to the
    widest value. Two spaces follow the merchant and one follows the amount.
    """
    name_width = max((len(p.merchant) for p in payments), default=0)
    amount_width = max((len(str(p.amount)) for p in payments), default=0)
    return "\n".join(
        f"{p.merchant:<{name_width}}  {p.amount:>{amount_width}} {p.currency}"
        for p in payments
    )


def summarize(payments: Iterable[Payment]) -> dict[str, CurrencySummary]:
    """Return the payment count and total amount for each currency."""
    counts: dict[str, int] = defaultdict(int)
    totals: dict[str, int] = defaultdict(int)
    for payment in payments:
        counts[payment.currency] += 1
        totals[payment.currency] += payment.amount
    return {c: CurrencySummary(counts[c], totals[c]) for c in counts}


# --------------------------------------------------------------------------
# Part 2: the clearing file
# --------------------------------------------------------------------------


def build_entries(payments: Sequence[Payment], batch_time: int) -> list[ClearingEntry]:
    """Return one clearing entry per payment, in order.

    A payment without an ID gets "txn" plus its 1-based position in nine
    digits. A payment without a time gets batch_time. Raise ValueError when
    two entries would share an ID.
    """
    _check_time(batch_time)
    entries = [
        ClearingEntry(
            transaction_id=(
                f"txn{position:09d}"
                if payment.transaction_id is None
                else payment.transaction_id
            ),
            timestamp=batch_time if payment.created is None else payment.created,
            amount=payment.amount,
            currency=payment.currency,
        )
        for position, payment in enumerate(payments, start=1)
    ]
    _check_unique((e.transaction_id for e in entries), "transaction ID")
    return entries


def format_clearing_file(entries: Sequence[ClearingEntry]) -> str:
    """Return the clearing file text. Every line ends with a newline.

    Raise ValueError when a value does not fit its field or an ID repeats.
    """
    _check_unique((e.transaction_id for e in entries), "transaction ID")
    lines = []
    for entry in entries:
        # A value that is too wide raises. Cutting it would corrupt money data.
        fields = (
            _check_transaction_id(entry.transaction_id).ljust(ID_WIDTH),
            _format_time(entry.timestamp),
            str(_check_amount(entry.amount)).zfill(AMOUNT_WIDTH),
            _check_currency(entry.currency),
        )
        lines.append(",".join(fields) + "\n")
    return "".join(lines)


def parse_clearing_file(text: str) -> list[ClearingEntry]:
    """Return the entries of a clearing file, or raise ValueError."""
    if not text:
        return []
    *lines, tail = text.split("\n")
    if tail:
        raise ValueError("the last line must end with a newline")
    widths = [ID_WIDTH, TIMESTAMP_WIDTH, AMOUNT_WIDTH, CURRENCY_WIDTH]
    entries = []
    for number, line in enumerate(lines, start=1):
        fields = line.split(",")
        if [len(value) for value in fields] != widths:
            raise ValueError(f"line {number}: wrong field count or width")
        raw_id, raw_time, raw_amount, currency = fields
        if not set(raw_amount) <= _ASCII_DIGITS:
            raise ValueError(f"line {number}: bad amount {raw_amount!r}")
        entries.append(
            ClearingEntry(
                _check_transaction_id(raw_id.rstrip(" ")),
                _parse_time(raw_time),
                int(raw_amount),
                _check_currency(currency),
            )
        )
    _check_unique((e.transaction_id for e in entries), "transaction ID")
    return entries


# --------------------------------------------------------------------------
# Part 3: compare the clearing file with the bank
# --------------------------------------------------------------------------


def _check_inputs(entries: Sequence[ClearingEntry], bank: Sequence[BankRecord]) -> None:
    _check_unique((e.transaction_id for e in entries), "transaction ID")
    _check_unique((r.bank_id for r in bank), "bank ID")


def _agrees(entry: ClearingEntry, record: BankRecord) -> bool:
    return entry.amount == record.amount and entry.currency == record.currency


def reconcile_by_id(
    entries: Sequence[ClearingEntry], bank: Sequence[BankRecord]
) -> Reconciliation:
    """Compare the two lists by transaction ID and ignore the timestamps.

    An entry is matched with the first bank record that has its ID, amount
    and currency. When records with its ID exist but none agrees, the entry
    and the first of them are mismatched. The other bank records are
    unexpected. Entry lists keep entry order and bank lists keep bank order.
    Raise ValueError when a transaction ID or a bank ID repeats in its list.
    """
    _check_inputs(entries, bank)
    by_transaction: dict[str, list[BankRecord]] = defaultdict(list)
    for record in bank:
        if record.transaction_id is not None:
            by_transaction[record.transaction_id].append(record)

    result = Reconciliation()
    used: set[str] = set()
    for entry in entries:
        candidates = by_transaction.get(entry.transaction_id, [])
        if not candidates:
            result.missing_in_bank.append(entry)
            continue
        agreeing = next((r for r in candidates if _agrees(entry, r)), None)
        if agreeing is not None:
            result.matched.append(Pair(entry, agreeing))
            used.add(agreeing.bank_id)
        else:
            result.mismatched.append(Pair(entry, candidates[0]))
            used.add(candidates[0].bank_id)
    result.unexpected_in_bank = [r for r in bank if r.bank_id not in used]
    return result


def reconcile_by_time(
    entries: Sequence[ClearingEntry],
    bank: Sequence[BankRecord],
    tolerance: int,
) -> Reconciliation:
    """Compare the two lists without using transaction IDs.

    A pair needs the same amount and currency, and timestamps that differ by
    at most tolerance seconds. Each entry and each record is used at most
    once, and the number of matched pairs is as large as possible. Nothing is
    mismatched. Entry lists keep entry order and bank lists keep bank order.
    Raise ValueError for a negative tolerance or a repeated ID.
    """
    if tolerance < 0:
        raise ValueError("tolerance must not be negative")
    _check_inputs(entries, bank)
    records_by_key: dict[tuple[str, int], list[BankRecord]] = defaultdict(list)
    for record in bank:
        records_by_key[(record.currency, record.amount)].append(record)
    entries_by_key: dict[tuple[str, int], list[ClearingEntry]] = defaultdict(list)
    for entry in entries:
        entries_by_key[(entry.currency, entry.amount)].append(entry)

    partner: dict[str, BankRecord] = {}
    for key, group in entries_by_key.items():
        left = sorted(group, key=lambda e: e.timestamp)
        right = sorted(records_by_key.get(key, []), key=lambda r: r.timestamp)
        i = j = 0
        while i < len(left) and j < len(right):
            gap = right[j].timestamp - left[i].timestamp
            if gap > tolerance:
                i += 1  # Every later record is even further from this entry.
            elif gap < -tolerance:
                j += 1  # Every later entry is even further from this record.
            else:
                partner[left[i].transaction_id] = right[j]
                i += 1
                j += 1

    result = Reconciliation()
    for entry in entries:
        if entry.transaction_id in partner:
            result.matched.append(Pair(entry, partner[entry.transaction_id]))
        else:
            result.missing_in_bank.append(entry)
    used = {record.bank_id for record in partner.values()}
    result.unexpected_in_bank = [r for r in bank if r.bank_id not in used]
    return result


# --------------------------------------------------------------------------
# Part 4: disputes, and the report body for Parts 3 and 4
# --------------------------------------------------------------------------


def apply_disputes(
    result: Reconciliation, disputes: Iterable[Dispute]
) -> DisputeOutcome:
    """Subtract the disputed amounts from the matched totals.

    Disputes with status "won" are left out completely. The rest are applied
    per transaction. All disputes of one transaction are unresolved when the
    transaction is not matched, when a currency differs, or when together
    they exceed the payment. Unresolved disputes change no total. An exact
    repeat of a dispute counts once. Raise ValueError when one dispute ID
    carries two different contents. Lists keep the order of the disputes.
    """
    unique: dict[str, Dispute] = {}
    for dispute in disputes:
        if unique.setdefault(dispute.dispute_id, dispute) != dispute:
            raise ValueError(f"conflicting dispute: {dispute.dispute_id!r}")
    active = [d for d in unique.values() if d.status != "won"]

    matched = {pair.entry.transaction_id: pair.entry for pair in result.matched}
    by_transaction: dict[str, list[Dispute]] = defaultdict(list)
    for dispute in active:
        by_transaction[dispute.transaction_id].append(dispute)

    resolved: set[str] = set()
    for transaction_id, group in by_transaction.items():
        entry = matched.get(transaction_id)
        if (
            entry is not None
            and all(d.currency == entry.currency for d in group)
            and sum(d.amount for d in group) <= entry.amount
        ):
            resolved.add(transaction_id)

    applied = [d for d in active if d.transaction_id in resolved]
    unresolved = [d for d in active if d.transaction_id not in resolved]
    matched_totals: dict[str, int] = defaultdict(int)
    for entry in matched.values():
        matched_totals[entry.currency] += entry.amount
    disputed_totals = {currency: 0 for currency in matched_totals}
    for dispute in applied:
        disputed_totals[dispute.currency] += dispute.amount
    return DisputeOutcome(
        applied=applied,
        unresolved=unresolved,
        matched_totals=dict(matched_totals),
        disputed_totals=disputed_totals,
        settled_totals={
            c: matched_totals[c] - disputed_totals[c] for c in matched_totals
        },
    )


def _pair_payload(pair: Pair) -> dict[str, str]:
    return {
        "transaction_id": pair.entry.transaction_id,
        "bank_id": pair.record.bank_id,
    }


def report_payload(
    result: Reconciliation, disputes: Sequence[Dispute] = ()
) -> dict[str, Any]:
    """Return the JSON body for /validate_reconciliation_report.

    Without disputes the body has the five Part 3 keys. With at least one
    dispute it also has the four Part 4 keys. question.md lists the keys.
    """
    outcome = apply_disputes(result, disputes)
    payload: dict[str, Any] = {
        "matched": [_pair_payload(p) for p in result.matched],
        "mismatched": [_pair_payload(p) for p in result.mismatched],
        "missing_in_bank": [e.transaction_id for e in result.missing_in_bank],
        "unexpected_in_bank": [r.bank_id for r in result.unexpected_in_bank],
        "matched_totals": outcome.matched_totals,
    }
    if disputes:
        payload["disputes"] = [
            {
                "dispute_id": d.dispute_id,
                "transaction_id": d.transaction_id,
                "amount": d.amount,
            }
            for d in outcome.applied
        ]
        payload["unresolved_disputes"] = [d.dispute_id for d in outcome.unresolved]
        payload["disputed_totals"] = outcome.disputed_totals
        payload["settled_totals"] = outcome.settled_totals
    return payload


# --------------------------------------------------------------------------
# The API client
# --------------------------------------------------------------------------


class NetworkError(Exception):
    """No complete response arrived, so the outcome is unknown."""


class ApiError(Exception):
    """The service answered, and the answer is not usable."""


@dataclass(frozen=True)
class Request:
    """One HTTP request."""

    method: str
    path: str
    headers: Mapping[str, str] = field(default_factory=dict)
    body: Optional[str] = None


@dataclass(frozen=True)
class Response:
    """One HTTP response with its body as text."""

    status: int
    body: str = ""


@dataclass(frozen=True)
class Validation:
    """The verdict of the service on a report."""

    valid: bool
    errors: tuple[str, ...] = ()


Send = Callable[[Request], Response]


def http_transport(base_url: str, timeout: float = 10.0) -> Send:
    """Return a send function that talks to the HTTP server at base_url.

    An error status is returned as a Response. A failed or cut connection
    raises NetworkError. Raise ValueError when base_url is not http or https.
    """
    if not base_url.startswith(("http://", "https://")):
        raise ValueError("base_url must start with http:// or https://")

    def send(request: Request) -> Response:
        raw = urllib.request.Request(
            base_url.rstrip("/") + request.path,
            data=None if request.body is None else request.body.encode("utf-8"),
            headers=dict(request.headers),
            method=request.method,
        )
        try:
            try:
                reply = urllib.request.urlopen(raw, timeout=timeout)
            except urllib.error.HTTPError as error:
                reply = error  # It has a status and a body like any reply.
            with reply:
                text = reply.read().decode("utf-8", errors="replace")
                return Response(reply.getcode(), text)
        except (OSError, http.client.HTTPException) as error:
            raise NetworkError(str(error)) from error

    return send


def _bank_record(row: Any) -> BankRecord:
    transaction_id = row.get("transaction_id")
    return BankRecord(
        bank_id=_check_text(row.get("bank_id"), "bank_id"),
        timestamp=_parse_time(row.get("timestamp")),
        amount=_check_amount(row.get("amount")),
        currency=_check_currency(row.get("currency")),
        transaction_id=(
            None
            if transaction_id is None
            else _check_text(transaction_id, "transaction_id")
        ),
    )


def _dispute(row: Any) -> Dispute:
    return Dispute(
        dispute_id=_check_text(row.get("dispute_id"), "dispute_id"),
        transaction_id=_check_text(row.get("transaction_id"), "transaction_id"),
        amount=_check_amount(row.get("amount")),
        currency=_check_currency(row.get("currency")),
        status=_check_text(row.get("status", "open"), "status"),
    )


class ClearingClient:
    """Calls the clearing service as described in question.md.

    Every method raises ApiError for an unusable answer. It raises
    NetworkError when the last allowed attempt got no answer.
    """

    def __init__(
        self,
        send: Send,
        client_id: str,
        secret: str,
        sleep: Callable[[float], None] = time.sleep,
        max_attempts: int = 4,
        base_delay: float = 0.5,
    ) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        self._send = send
        self._client_id = client_id
        self._secret = secret
        self._sleep = sleep
        self._max_attempts = max_attempts
        self._base_delay = base_delay
        self._api_key: Optional[str] = None

    def login(self) -> None:
        """Get an API key and keep it for the later calls."""
        body = json.dumps({"client_id": self._client_id, "secret": self._secret})
        headers = {"Content-Type": "application/json"}
        reply = self._attempt(Request("POST", "/login", headers, body))
        key = self._decode(reply, "/login").get("api_key")
        if not isinstance(key, str) or not key:
            raise ApiError("/login: the answer has no api_key")
        self._api_key = key

    def submit_clearing_file(self, text: str) -> str:
        """Upload the file and return its file_id.

        Raise ApiError unless the service accepted every line. Raise
        ValueError when the file is empty.
        """
        if not text:
            raise ValueError("the clearing file is empty")
        path = "/submit_clearing_file"
        # The key depends only on the content, so every attempt at this file
        # carries the same one, even after a restart of the program.
        headers = {
            "Content-Type": "text/plain",
            "Idempotency-Key": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        }
        answer = self._call("POST", path, headers, text)
        if answer.get("status") != "accepted":
            raise ApiError(f"{path}: not accepted: {answer}")
        # The type check matters for a one-line file, because True == 1 in Python.
        count = answer.get("record_count")
        if type(count) is not int or count != text.count("\n"):
            raise ApiError(f"{path}: wrong record_count: {answer}")
        file_id = answer.get("file_id")
        if not isinstance(file_id, str) or not file_id:
            raise ApiError(f"{path}: the answer has no file_id")
        return file_id

    def bank_transactions(self) -> list[BankRecord]:
        """Return the bank records, in the order of the service."""
        return self._fetch(
            "/get_bank_account_transactions", "transactions", _bank_record
        )

    def disputes(self) -> list[Dispute]:
        """Return the disputes, in the order of the service."""
        return self._fetch("/get_disputes", "disputes", _dispute)

    def validate_report(self, payload: Mapping[str, Any]) -> Validation:
        """Send the report and return the verdict. An invalid report is no error."""
        path = "/validate_reconciliation_report"
        headers = {"Content-Type": "application/json"}
        answer = self._call("POST", path, headers, json.dumps(payload))
        valid, errors = answer.get("valid"), answer.get("errors", [])
        if not isinstance(valid, bool) or not isinstance(errors, list):
            raise ApiError(f"{path}: unexpected answer: {answer}")
        return Validation(valid, tuple(str(error) for error in errors))

    # -- helpers ----------------------------------------------------------

    def _fetch(self, path: str, key: str, build: Callable[[Any], Any]) -> list[Any]:
        rows = self._call("GET", path, {}, None).get(key)
        if not isinstance(rows, list):
            raise ApiError(f"{path}: the answer has no list {key!r}")
        try:
            return [build(row) for row in rows]
        except (ValueError, AttributeError) as error:
            raise ApiError(f"{path}: bad record: {error}") from error

    def _call(
        self, method: str, path: str, headers: Mapping[str, str], body: Optional[str]
    ) -> dict[str, Any]:
        """Make one authorized call, with one new login after a 401."""
        if self._api_key is None:
            self.login()
        reply = self._attempt(self._authorized(method, path, headers, body))
        if reply.status == 401:
            self.login()
            reply = self._attempt(self._authorized(method, path, headers, body))
        return self._decode(reply, path)

    def _authorized(
        self, method: str, path: str, headers: Mapping[str, str], body: Optional[str]
    ) -> Request:
        bearer = {"Authorization": f"Bearer {self._api_key}"}
        return Request(method, path, {**headers, **bearer}, body)

    def _attempt(self, request: Request) -> Response:
        """Send, and repeat after failures that can pass on their own."""
        for attempt in range(self._max_attempts):
            last = attempt == self._max_attempts - 1
            try:
                reply = self._send(request)
            except NetworkError:
                if last:
                    raise
            else:
                if last or reply.status not in _RETRY_STATUSES:
                    return reply
            self._sleep(self._base_delay * 2**attempt)
        raise AssertionError("unreachable: max_attempts is at least 1")

    @staticmethod
    def _decode(reply: Response, path: str) -> dict[str, Any]:
        if not 200 <= reply.status < 300:
            raise ApiError(f"{path}: status {reply.status}: {reply.body[:200]}")
        try:
            answer = _load_json(reply.body)
        except ValueError as error:
            raise ApiError(f"{path}: the answer is not JSON") from error
        if not isinstance(answer, dict):
            raise ApiError(f"{path}: the answer is not a JSON object")
        return answer


def run_reconciliation(
    client: ClearingClient, payments: Sequence[Payment], batch_time: int
) -> tuple[dict[str, Any], Validation]:
    """Run all four parts and return the report body and the verdict."""
    text = format_clearing_file(build_entries(payments, batch_time))
    client.submit_clearing_file(text)
    # The file that was sent is the reference, so it is read back here.
    result = reconcile_by_id(parse_clearing_file(text), client.bank_transactions())
    payload = report_payload(result, client.disputes())
    return payload, client.validate_report(payload)
