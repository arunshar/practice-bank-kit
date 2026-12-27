"""j034: Payment state machine."""

from __future__ import annotations

import shlex
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

# The allowed moves of the base problem.
ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "CREATED": frozenset({"APPROVED", "CANCELED"}),
    "APPROVED": frozenset({"PARTIALLY_CAPTURED", "SUCCEEDED"}),
    "PARTIALLY_CAPTURED": frozenset({"SUCCEEDED"}),
}

_FIELD_COUNT = 5
_MAX_AMOUNT_LENGTH = 18
_ASCII_DIGITS = frozenset("0123456789")

# For each command: does it need the payer and payee, and does it need the amount?
_SHAPES: dict[str, tuple[bool, bool]] = {
    "CREATE": (True, True),
    "APPROVE": (False, True),
    "CAPTURE": (False, True),
    "CANCEL": (False, False),
    "REFUND": (False, True),
}


class _Rejected(Exception):
    """Carries the reason for a rejected command up to execute()."""


@dataclass
class _Payment:
    payer: str
    payee: str
    amount: int
    state: str = "CREATED"
    approved: int = 0
    captured: int = 0
    refunded: int = 0


def _parse_amount(text: str) -> int:
    if not 1 <= len(text) <= _MAX_AMOUNT_LENGTH or not _ASCII_DIGITS.issuperset(text):
        raise _Rejected("INVALID_AMOUNT")
    amount = int(text)
    if amount == 0:
        raise _Rejected("INVALID_AMOUNT")
    return amount


def _is_clean_id(text: str) -> bool:
    return text != "" and not any(ch.isspace() for ch in text)


def parse_line(line: str) -> list[str]:
    """Return the fields of one text line. Raise ValueError when a quote is not closed."""
    lexer = shlex.shlex(line, posix=True)
    lexer.whitespace_split = True
    lexer.commenters = ""  # "#" is ordinary text here
    lexer.quotes = '"'  # an apostrophe in a name is ordinary text
    lexer.escape = ""  # so is a backslash
    return list(lexer)


class PaymentProcessor:
    """Return one output line per command and keep the state of every payment."""

    def __init__(
        self,
        cancel_scope: str = "one",
        repeat_partial: bool = False,
        refunds: bool = False,
    ) -> None:
        if cancel_scope not in ("one", "all"):
            raise ValueError("cancel_scope must be 'one' or 'all'")
        self._cancel_scope = cancel_scope
        self._payments: dict[str, _Payment] = {}
        self._unapproved: set[str] = set()  # ids of payments still in CREATED
        # Each processor copies the table, so an option never leaks into another one.
        self._allowed = dict(ALLOWED_TRANSITIONS)
        # CREATE is not listed, because it is the only command without a stored payment.
        self._handlers = {
            "APPROVE": self._approve,
            "CAPTURE": self._capture,
            "CANCEL": self._cancel,
        }
        if repeat_partial:
            self._allowed["PARTIALLY_CAPTURED"] |= {"PARTIALLY_CAPTURED"}
        if refunds:
            after_refund = frozenset({"PARTIALLY_REFUNDED", "REFUNDED"})
            self._allowed["SUCCEEDED"] = after_refund
            self._allowed["PARTIALLY_REFUNDED"] = after_refund
            self._handlers["REFUND"] = self._refund

    # ----- public API -----

    def execute(self, fields: Sequence[str]) -> str:
        """Return the output line for one command."""
        if (
            not isinstance(fields, (list, tuple))
            or len(fields) != _FIELD_COUNT
            or not all(isinstance(field, str) for field in fields)
        ):
            return "ERROR - MALFORMED_COMMAND"
        command, payment_id, payer, payee, amount_text = fields
        id_is_clean = _is_clean_id(payment_id)
        shown_id = payment_id if id_is_clean else "-"
        try:
            if command != "CREATE" and command not in self._handlers:
                raise _Rejected("UNKNOWN_COMMAND")
            needs_names, needs_amount = _SHAPES[command]
            if (
                not id_is_clean
                or (payer != "") != needs_names
                or (payee != "") != needs_names
                or (amount_text != "" and not needs_amount)
            ):
                raise _Rejected("MALFORMED_COMMAND")
            amount = _parse_amount(amount_text) if needs_amount else 0
            if command == "CREATE":
                result = self._create(payment_id, payer, payee, amount)
            else:
                if payment_id not in self._payments:
                    raise _Rejected("UNKNOWN_PAYMENT")
                item = self._payments[payment_id]
                result = self._handlers[command](payment_id, item, amount)
        except _Rejected as rejection:
            return f"ERROR {shown_id} {rejection}"
        return f"OK {payment_id} {result}"

    def payment(self, payment_id: str) -> dict[str, str | int]:
        """Return the fields of one payment. Raise ValueError for an unknown id."""
        if payment_id not in self._payments:
            raise ValueError(f"unknown payment: {payment_id!r}")
        return dict(vars(self._payments[payment_id]))

    def payee_totals(self) -> dict[str, int]:
        """Return captured minus refunded cents for every payee of a created payment."""
        totals: dict[str, int] = {}
        for item in self._payments.values():
            net = item.captured - item.refunded
            totals[item.payee] = totals.get(item.payee, 0) + net
        return totals

    # ----- the one place that reads the table -----

    def _require(self, item: _Payment, *targets: str) -> None:
        """Reject unless the table allows a move to at least one of the targets."""
        if self._allowed.get(item.state, frozenset()).isdisjoint(targets):
            raise _Rejected("INVALID_TRANSITION")

    # ----- handlers: every check comes before the first change -----

    def _create(self, payment_id: str, payer: str, payee: str, amount: int) -> str:
        if payment_id in self._payments:
            raise _Rejected("DUPLICATE_PAYMENT")
        self._payments[payment_id] = _Payment(payer, payee, amount)
        self._unapproved.add(payment_id)
        return "CREATED"

    def _approve(self, payment_id: str, item: _Payment, amount: int) -> str:
        self._require(item, "APPROVED")
        if amount > item.amount:
            raise _Rejected("AMOUNT_TOO_LARGE")
        item.approved = amount
        item.state = "APPROVED"
        self._unapproved.discard(payment_id)
        return item.state

    def _capture(self, payment_id: str, item: _Payment, amount: int) -> str:
        self._require(item, "PARTIALLY_CAPTURED", "SUCCEEDED")
        total = item.captured + amount
        if total > item.approved:
            raise _Rejected("AMOUNT_TOO_LARGE")
        target = "SUCCEEDED" if total == item.approved else "PARTIALLY_CAPTURED"
        self._require(item, target)
        item.captured = total
        item.state = target
        return target

    def _cancel(self, payment_id: str, item: _Payment, amount: int) -> str:
        if self._cancel_scope == "all":
            count = len(self._unapproved)
            for open_id in self._unapproved:
                self._payments[open_id].state = "CANCELED"
            self._unapproved.clear()
            return f"CANCELED {count}"
        self._require(item, "CANCELED")
        item.state = "CANCELED"
        self._unapproved.discard(payment_id)
        return item.state

    def _refund(self, payment_id: str, item: _Payment, amount: int) -> str:
        self._require(item, "PARTIALLY_REFUNDED", "REFUNDED")
        total = item.refunded + amount
        if total > item.captured:
            raise _Rejected("AMOUNT_TOO_LARGE")
        target = "REFUNDED" if total == item.captured else "PARTIALLY_REFUNDED"
        self._require(item, target)
        item.refunded = total
        item.state = target
        return target


def process_commands(commands: Iterable[Sequence[str]]) -> list[str]:
    """Return the output lines of the commands, run in order on a new processor."""
    processor = PaymentProcessor()
    return [processor.execute(fields) for fields in commands]


def process_lines(lines: Iterable[str]) -> list[str]:
    """Return the output lines of the text lines, run in order on a new processor.

    Blank lines give no output. A line with an unclosed quote is a malformed command.
    """
    processor = PaymentProcessor()
    output: list[str] = []
    for line in lines:
        if not line.strip():
            continue
        try:
            fields = parse_line(line)
        except ValueError:
            fields = []
        output.append(processor.execute(fields))
    return output


if __name__ == "__main__":
    demo = ["CREATE p1 alice shop 100", 'APPROVE p1 "" "" 80', 'CAPTURE p1 "" "" 80']
    print("\n".join(process_lines(demo)))
