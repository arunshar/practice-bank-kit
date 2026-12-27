"""Invoice and payment reconciliation: base problem and variants."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from dataclasses import dataclass
from datetime import date
from typing import Callable, Optional

# re.ASCII keeps the case folding to A-Z, and re.DOTALL lets a memo hold line breaks.
_MARKER = re.compile(r"paying (?:for|off):(.*)", re.IGNORECASE | re.ASCII | re.DOTALL)
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_DIGITS = re.compile(r"[0-9]+")

# A smaller number is a stronger kind of match.
_BY_ID, _BY_EXACT_AMOUNT, _BY_TOLERANCE = 0, 1, 2


@dataclass(frozen=True)
class _Payment:
    payment_id: str
    amount: Optional[int]  # None means that the payment string was malformed.
    reference: str  # An empty string means that the memo names no invoice.
    currency: str = ""


@dataclass(frozen=True)
class _Invoice:
    invoice_id: str
    due: str
    amount: int
    currency: str = ""


# ---------------------------------------------------------------- parsing


def _parse_amount(text: str) -> Optional[int]:
    text = text.strip()
    if not _DIGITS.fullmatch(text):
        return None
    try:
        return int(text)
    except ValueError:  # Python refuses to convert extremely long digit strings.
        return None


def _is_iso_date(text: str) -> bool:
    if not _DATE.fullmatch(text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def _parse_payment(line: str, with_currency: bool = False) -> _Payment:
    """Parse a payment line. This function never raises on bad text."""
    fixed_fields = 3 if with_currency else 2
    # The split limit leaves every later comma inside the memo.
    parts = line.split(", ", fixed_fields)
    parts += [""] * (fixed_fields + 1 - len(parts))

    amount = _parse_amount(parts[1])
    currency = parts[2].strip().upper() if with_currency else ""
    if with_currency and not currency:
        amount = None

    found = _MARKER.search(parts[-1])
    reference = found.group(1).strip() if found else ""
    return _Payment(parts[0].strip(), amount, reference, currency)


def _parse_invoice(line: str, with_currency: bool = False) -> Optional[_Invoice]:
    """Parse an invoice line, or return None when the line is malformed."""
    parts = [part.strip() for part in line.split(", ")]
    if len(parts) != (4 if with_currency else 3):
        return None
    amount = _parse_amount(parts[2])
    if not parts[0] or amount is None or not _is_iso_date(parts[1]):
        return None
    if with_currency and not parts[3]:
        return None
    return _Invoice(parts[0], parts[1], amount, parts[3].upper() if with_currency else "")


# --------------------------------------------------------------- matching


def _tier(payment: _Payment, invoice: _Invoice, forgiveness: int) -> Optional[int]:
    """Return the strongest rule that links the two, or None."""
    assert payment.amount is not None
    if invoice.invoice_id == payment.reference:
        return _BY_ID
    if invoice.amount == payment.amount:
        return _BY_EXACT_AMOUNT
    # With forgiveness 0 this test is false, because equality was handled above.
    if abs(invoice.amount - payment.amount) <= forgiveness:
        return _BY_TOLERANCE
    return None


def _sentence(payment: _Payment, invoice: Optional[_Invoice]) -> str:
    if invoice is None:
        return f"Payment {payment.payment_id} could not be matched to any invoice"
    return (
        f"Payment {payment.payment_id} paid {payment.amount} "
        f"for invoice {invoice.invoice_id} due on {invoice.due}"
    )


def _check_forgiveness(forgiveness: int) -> None:
    if forgiveness < 0:
        raise ValueError("forgiveness must be zero or more")


def reconcile_payment(payment: str, invoices: list[str], forgiveness: int = 0) -> str:
    """Return the sentence that says which invoice the payment settles.

    An ID match outranks an exact amount match, and an exact amount match
    outranks a match within forgiveness. The earliest due date wins inside a
    level, and then the earliest position in the list. Raise ValueError when
    forgiveness is negative.
    """
    _check_forgiveness(forgiveness)
    paid = _parse_payment(payment)
    if paid.amount is None:
        return _sentence(paid, None)

    best: Optional[_Invoice] = None
    best_key: Optional[tuple[int, str]] = None
    for line in invoices:
        invoice = _parse_invoice(line)
        if invoice is None:
            continue
        tier = _tier(paid, invoice, forgiveness)
        if tier is None:
            continue
        # ISO dates of equal width sort correctly as plain text.
        key = (tier, invoice.due)
        # A strict comparison keeps the earlier row on a full tie.
        if best_key is None or key < best_key:
            best, best_key = invoice, key
    return _sentence(paid, best)


def reconcile_by_reference(payment: str, invoices: list[str]) -> str:
    """Return the same sentences as reconcile_payment, using only the ID rule."""
    paid = _parse_payment(payment)
    if paid.amount is None:
        return _sentence(paid, None)
    rows = (_parse_invoice(line) for line in invoices)
    named = [row for row in rows if row is not None and row.invoice_id == paid.reference]
    # min returns the first of several equal rows, so input order breaks ties.
    return _sentence(paid, min(named, key=lambda row: row.due, default=None))


def reconcile_with_currency(
    payment: str,
    invoices: list[str],
    forgiveness: int = 0,
    require_same_currency: bool = False,
) -> str:
    """Return the matching sentence when payments and invoices carry a currency.

    Inside one priority level, an invoice in the payment's currency beats an
    invoice in another currency, and then the earliest due date wins. When
    require_same_currency is true, the amount levels ignore other currencies.
    Raise ValueError when forgiveness is negative.
    """
    _check_forgiveness(forgiveness)
    paid = _parse_payment(payment, with_currency=True)
    if paid.amount is None:
        return _sentence(paid, None)

    candidates: list[tuple[int, bool, str, int, _Invoice]] = []
    for position, line in enumerate(invoices):
        invoice = _parse_invoice(line, with_currency=True)
        if invoice is None:
            continue
        tier = _tier(paid, invoice, forgiveness)
        other_currency = invoice.currency != paid.currency
        if tier is None or (require_same_currency and other_currency and tier != _BY_ID):
            continue
        # False sorts before True. The position is unique, so rows are never compared.
        candidates.append((tier, other_currency, invoice.due, position, invoice))
    return _sentence(paid, min(candidates)[-1] if candidates else None)


def distribute_payment(payment: str, invoices: list[str]) -> tuple[list[tuple[str, int]], int]:
    """Return the (invoice ID, cents applied) pairs in order, and the cents left.

    The invoice named in the memo is paid first. The others follow by due date
    and then by position in the list. The last invoice may be paid in part.
    """
    paid = _parse_payment(payment)
    if paid.amount is None:
        return [], 0

    rows = [row for row in map(_parse_invoice, invoices) if row is not None and row.amount > 0]
    rows.sort(key=lambda row: (row.invoice_id != paid.reference, row.due))  # stable sort

    left = paid.amount
    applied: list[tuple[str, int]] = []
    for row in rows:
        if left == 0:
            break
        share = min(left, row.amount)
        applied.append((row.invoice_id, share))
        left -= share
    return applied, left


# ------------------------------------------------------ integration round


def make_run_id(payment: str, invoice_text: str, forgiveness: int = 0) -> str:
    """Return 32 lowercase hexadecimal characters that depend only on the inputs."""
    # JSON marks where each field ends, so two different inputs cannot be joined
    # into the same bytes.
    material = json.dumps([payment, invoice_text, forgiveness]).encode("utf-8")
    return hashlib.sha256(material).hexdigest()[:32]


def build_post(
    url: str, token: str, body: bytes, content_type: str, run_id: str, step: str
) -> urllib.request.Request:
    """Return a POST request that carries the token, the run ID and the step key.

    Raise ValueError when the token is empty.
    """
    if not token.strip():
        raise ValueError("token must not be empty")
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": content_type,
        "Reconciliation-Id": run_id,
        "Idempotency-Key": f"{run_id}:{step}",
    }
    return urllib.request.Request(url, data=body, headers=headers, method="POST")


def _send_with_retry(
    send: Callable[[urllib.request.Request], tuple[int, bytes]],
    request: urllib.request.Request,
    max_attempts: int,
) -> bytes:
    problem = ""
    for _ in range(max_attempts):
        try:
            status, body = send(request)
        except OSError as error:  # The reply was lost, so the server may have acted.
            problem = f"network error: {error}"
            continue
        if 200 <= status <= 299:
            return body
        problem = f"status {status}"
        if status < 500:
            break  # Sending the same bad request again cannot help.
    raise RuntimeError(f"POST {request.full_url} failed with {problem}")


def reconcile_over_http(
    base_url: str,
    token: str,
    payment: str,
    invoice_text: str,
    send: Callable[[urllib.request.Request], tuple[int, bytes]],
    forgiveness: int = 0,
    max_attempts: int = 3,
) -> str:
    """Upload the invoice text, match the payment, report it, and return the sentence.

    send takes a request and returns (status, body bytes). Raise RuntimeError
    when a call fails, and ValueError when max_attempts is below 1 or
    forgiveness is negative.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    _check_forgiveness(forgiveness)
    base = base_url.rstrip("/")
    run_id = make_run_id(payment, invoice_text, forgiveness)

    upload = build_post(
        f"{base}/invoices", token, invoice_text.encode("utf-8"), "text/csv", run_id, "upload"
    )
    rows = json.loads(_send_with_retry(send, upload, max_attempts))["invoices"]
    result = reconcile_payment(payment, rows, forgiveness)

    report = {"reconciliation_id": run_id, "payment": payment, "result": result}
    message = build_post(
        f"{base}/reconciliations",
        token,
        json.dumps(report).encode("utf-8"),
        "application/json",
        run_id,
        "result",
    )
    _send_with_retry(send, message, max_attempts)
    return result
