"""Reconcile bank payments with open invoices.

The module covers the base matcher, the ID-only matcher, the currency-aware
matcher, the split of one payment over several invoices, and the HTTP flow.
"""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from dataclasses import dataclass
from datetime import date
from typing import Callable, Optional

Sender = Callable[[urllib.request.Request], tuple[int, bytes]]

SEPARATOR = ", "
REFERENCE_PATTERN = re.compile(r"paying (?:for|off):(.*)", re.IGNORECASE | re.ASCII | re.DOTALL)
DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
AMOUNT_PATTERN = re.compile(r"[0-9]+")

ID_MATCH = 0
EXACT_MATCH = 1
TOLERANCE_MATCH = 2


@dataclass(frozen=True)
class Payment:
    payment_id: str
    amount: int
    reference: str
    currency: str = ""


@dataclass(frozen=True)
class Invoice:
    invoice_id: str
    due: str
    amount: int
    currency: str = ""


def _parse_amount(text: str) -> Optional[int]:
    """Return the amount in cents, or None when the text is not a whole number."""
    text = text.strip()
    if not AMOUNT_PATTERN.fullmatch(text):
        return None
    try:
        return int(text)
    except ValueError:
        return None


def _is_valid_date(text: str) -> bool:
    if not DATE_PATTERN.fullmatch(text):
        return False
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def _payment_id(line: str) -> str:
    return line.split(SEPARATOR, 1)[0].strip()


def _find_reference(memo: str) -> str:
    """Return the invoice ID named in the memo, or an empty string."""
    found = REFERENCE_PATTERN.search(memo)
    return found.group(1).strip() if found else ""


def _parse_payment(line: str) -> Optional[Payment]:
    """Parse "payment-id, amount, memo". Commas inside the memo are kept."""
    parts = line.split(SEPARATOR, 2)
    if len(parts) < 2:
        return None
    amount = _parse_amount(parts[1])
    if amount is None:
        return None
    memo = parts[2] if len(parts) == 3 else ""
    return Payment(parts[0].strip(), amount, _find_reference(memo))


def _parse_currency_payment(line: str) -> Optional[Payment]:
    """Parse "payment-id, amount, currency, memo"."""
    parts = line.split(SEPARATOR, 3)
    if len(parts) < 3:
        return None
    amount = _parse_amount(parts[1])
    currency = parts[2].strip()
    if amount is None or not currency:
        return None
    memo = parts[3] if len(parts) == 4 else ""
    return Payment(parts[0].strip(), amount, _find_reference(memo), currency)


def _parse_invoice(line: str, with_currency: bool = False) -> Optional[Invoice]:
    """Parse one invoice row, or return None when the row is malformed."""
    fields = [field.strip() for field in line.split(SEPARATOR)]
    if len(fields) != (4 if with_currency else 3):
        return None
    amount = _parse_amount(fields[2])
    if not fields[0] or amount is None or not _is_valid_date(fields[1]):
        return None
    if not with_currency:
        return Invoice(fields[0], fields[1], amount)
    if not fields[3]:
        return None
    return Invoice(fields[0], fields[1], amount, fields[3].upper())


def _match_level(payment: Payment, invoice: Invoice, forgiveness: int) -> Optional[int]:
    """Return the strongest rule that links the payment to the invoice."""
    if invoice.invoice_id == payment.reference:
        return ID_MATCH
    if invoice.amount == payment.amount:
        return EXACT_MATCH
    if abs(invoice.amount - payment.amount) <= forgiveness:
        return TOLERANCE_MATCH
    return None


def _paid_sentence(payment: Payment, invoice: Invoice) -> str:
    return (
        f"Payment {payment.payment_id} paid {payment.amount} "
        f"for invoice {invoice.invoice_id} due on {invoice.due}"
    )


def _unmatched_sentence(line: str) -> str:
    return f"Payment {_payment_id(line)} could not be matched to any invoice"


def _require_valid_forgiveness(forgiveness: int) -> None:
    if forgiveness < 0:
        raise ValueError("forgiveness must be zero or more")


def reconcile_payment(payment: str, invoices: list[str], forgiveness: int = 0) -> str:
    """Return the sentence that reports which invoice the payment settles.

    The rules are tried in order of strength: invoice ID, exact amount, and
    then an amount within the forgiveness. The invoices are read in one pass.
    """
    _require_valid_forgiveness(forgiveness)
    paid = _parse_payment(payment)
    if paid is None:
        return _unmatched_sentence(payment)

    best: Optional[Invoice] = None
    best_rank: Optional[tuple[int, int, str]] = None
    for line in invoices:
        invoice = _parse_invoice(line)
        if invoice is None:
            continue
        level = _match_level(paid, invoice, forgiveness)
        if level is None:
            continue
        rank = (level, abs(invoice.amount - paid.amount), invoice.due)
        if best_rank is None or rank < best_rank:
            best, best_rank = invoice, rank
    return _paid_sentence(paid, best) if best else _unmatched_sentence(payment)


def reconcile_by_reference(payment: str, invoices: list[str]) -> str:
    """Match the payment by the invoice ID in its memo and by nothing else."""
    paid = _parse_payment(payment)
    if paid is None:
        return _unmatched_sentence(payment)
    best: Optional[Invoice] = None
    for line in invoices:
        invoice = _parse_invoice(line)
        if invoice is None or invoice.invoice_id != paid.reference:
            continue
        if best is None or invoice.due < best.due:
            best = invoice
    return _paid_sentence(paid, best) if best else _unmatched_sentence(payment)


def reconcile_with_currency(
    payment: str,
    invoices: list[str],
    forgiveness: int = 0,
    require_same_currency: bool = False,
) -> str:
    """Match a payment that carries a currency.

    Inside one level, an invoice in the payment's currency is preferred, and
    then the earliest due date wins. With require_same_currency, the amount
    levels skip invoices in any other currency.
    """
    _require_valid_forgiveness(forgiveness)
    paid = _parse_currency_payment(payment)
    if paid is None:
        return _unmatched_sentence(payment)

    best: Optional[Invoice] = None
    best_rank: Optional[tuple[int, bool, str]] = None
    for line in invoices:
        invoice = _parse_invoice(line, with_currency=True)
        if invoice is None:
            continue
        level = _match_level(paid, invoice, forgiveness)
        if level is None:
            continue
        foreign = invoice.currency != paid.currency
        if require_same_currency and foreign and level != ID_MATCH:
            continue
        rank = (level, foreign, invoice.due)
        if best_rank is None or rank < best_rank:
            best, best_rank = invoice, rank
    return _paid_sentence(paid, best) if best else _unmatched_sentence(payment)


def distribute_payment(payment: str, invoices: list[str]) -> tuple[list[tuple[str, int]], int]:
    """Spread one payment over the invoices.

    The invoice named in the memo is paid first, and the rest follow by due
    date. Return the (invoice ID, cents applied) pairs and the cents left over.
    """
    paid = _parse_payment(payment)
    if paid is None:
        return [], 0

    parsed = (_parse_invoice(line) for line in invoices)
    open_invoices = [invoice for invoice in parsed if invoice is not None and invoice.amount > 0]
    open_invoices.sort(key=lambda invoice: (invoice.invoice_id != paid.reference, invoice.due))

    remaining = paid.amount
    applied: list[tuple[str, int]] = []
    for invoice in open_invoices:
        share = min(remaining, invoice.amount)
        applied.append((invoice.invoice_id, share))
        remaining -= share
        if remaining == 0:
            break
    return applied, remaining


def make_run_id(payment: str, invoice_text: str, forgiveness: int = 0) -> str:
    """Return a repeatable ID of 32 hexadecimal characters for these inputs."""
    material = json.dumps([payment, invoice_text, forgiveness]).encode("utf-8")
    return hashlib.sha256(material).hexdigest()[:32]


def build_post(
    url: str, token: str, body: bytes, content_type: str, run_id: str, step: str
) -> urllib.request.Request:
    """Build an authorized POST request with its reconciliation headers."""
    if not token.strip():
        raise ValueError("token must not be empty")
    return urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": content_type,
            "Reconciliation-Id": run_id,
            "Idempotency-Key": f"{run_id}:{step}",
        },
        method="POST",
    )


def _send_with_retry(send: Sender, request: urllib.request.Request, max_attempts: int) -> bytes:
    """Send the request, and try again after a server error or a network error."""
    reason = ""
    for _ in range(max_attempts):
        try:
            status, body = send(request)
        except OSError as error:
            reason = f"network error: {error}"
            continue
        if 200 <= status < 300:
            return body
        reason = f"status {status}"
        if status < 500:
            break
    raise RuntimeError(f"POST {request.full_url} failed with {reason}")


def reconcile_over_http(
    base_url: str,
    token: str,
    payment: str,
    invoice_text: str,
    send: Sender,
    forgiveness: int = 0,
    max_attempts: int = 3,
) -> str:
    """Upload the invoices, match the payment, report the result and return it."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    _require_valid_forgiveness(forgiveness)
    base = base_url.rstrip("/")
    run_id = make_run_id(payment, invoice_text, forgiveness)

    upload = build_post(
        f"{base}/invoices", token, invoice_text.encode("utf-8"), "text/csv", run_id, "upload"
    )
    rows = json.loads(_send_with_retry(send, upload, max_attempts))["invoices"]
    result = reconcile_payment(payment, rows, forgiveness)

    body = json.dumps({"reconciliation_id": run_id, "payment": payment, "result": result})
    report = build_post(
        f"{base}/reconciliations",
        token,
        body.encode("utf-8"),
        "application/json",
        run_id,
        "result",
    )
    _send_with_retry(send, report, max_attempts)
    return result
