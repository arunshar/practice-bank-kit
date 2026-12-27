"""Track crypto orders from a stream of NEW, FILLED and CANCEL messages.

OrderConsumer reads five-field lines and keeps one record per order in memory.
KeyedOrderConsumer reads six-field lines, where the last field is an idempotency
key, and applies a redelivered line only once.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable, NamedTuple, Optional

BUY = "BUY"
SELL = "SELL"

# Order statuses.
NEW = "NEW"
IN_PROGRESS = "IN_PROGRESS"
COMPLETED = "COMPLETED"
CANCELED = "CANCELED"
NOT_FOUND = "NOT_FOUND"

# Outcomes of consuming one line.
APPLIED = "APPLIED"
MALFORMED = "MALFORMED"
ORDER_EXISTS = "ORDER_EXISTS"
UNKNOWN_ORDER = "UNKNOWN_ORDER"
MISMATCH = "MISMATCH"
ORDER_CANCELED = "ORDER_CANCELED"
OVERFILL = "OVERFILL"
CANCEL_REFUSED = "CANCEL_REFUSED"
DUPLICATE = "DUPLICATE"
KEY_CONFLICT = "KEY_CONFLICT"

_OPERATIONS = frozenset({BUY, SELL})
_ORDER_TYPES = frozenset({"NEW", "FILLED", "CANCEL"})
_QUANTITY = re.compile(r"[0-9]{1,18}(\.[0-9]{1,18})?")


class Message(NamedTuple):
    """One parsed line. order_type is "NEW", "FILLED" or "CANCEL"."""

    order_id: str
    operation: str
    symbol: str
    quantity: Decimal
    order_type: str


class OrderView(NamedTuple):
    """The details of one order at the moment of the call."""

    order_id: str
    operation: str
    symbol: str
    total: Decimal
    filled: Decimal
    status: str


def _split_fields(line: str, expected: int) -> list[str]:
    """Return the stripped fields of a line, or raise ValueError."""
    if not isinstance(line, str):
        raise ValueError(f"a message must be a string, not {line!r}")
    fields = [field.strip() for field in line.split(",")]
    if len(fields) != expected or not all(fields):
        raise ValueError(f"expected {expected} non-empty fields: {line!r}")
    return fields


def _to_message(fields: list[str]) -> Message:
    """Validate the five order fields and build a Message."""
    order_id, operation, symbol, quantity_text, order_type = fields
    if operation not in _OPERATIONS:
        raise ValueError(f"unknown operation {operation!r}")
    if order_type not in _ORDER_TYPES:
        raise ValueError(f"unknown order type {order_type!r}")
    if not _QUANTITY.fullmatch(quantity_text):
        raise ValueError(f"bad quantity {quantity_text!r}")
    quantity = Decimal(quantity_text)
    if quantity <= 0:
        raise ValueError("the quantity must be positive")
    return Message(order_id, operation, symbol, quantity, order_type)


def parse_message(line: str) -> Message:
    """Parse "orderId, operation, symbol, quantity, orderType".

    Raise ValueError for a malformed line.
    """
    return _to_message(_split_fields(line, 5))


def parse_keyed_message(line: str) -> tuple[str, Message]:
    """Parse a line with a sixth field and return (key, Message).

    Raise ValueError for a malformed line.
    """
    *order_fields, key = _split_fields(line, 6)
    return key, _to_message(order_fields)


@dataclass
class _Order:
    """Mutable record of one order."""

    order_id: str
    operation: str
    symbol: str
    total: Decimal
    filled: Decimal = Decimal(0)
    canceled: bool = False

    @property
    def status(self) -> str:
        if self.canceled:
            return CANCELED
        if self.filled == 0:
            return NEW
        if self.filled < self.total:
            return IN_PROGRESS
        return COMPLETED

    def view(self) -> OrderView:
        return OrderView(self.order_id, self.operation, self.symbol,
                         self.total, self.filled, self.status)


class OrderConsumer:
    """Applies order messages in arrival order and reports on stored orders."""

    def __init__(self) -> None:
        self._orders: dict[str, _Order] = {}
        self._placed: list[_Order] = []  # in the order of their NEW lines

    def consume(self, line: str) -> str:
        """Process one line and return its outcome."""
        try:
            message = parse_message(line)
        except ValueError:
            return MALFORMED
        return self._apply(message)

    def consume_messages(self, lines: Iterable[str]) -> list[str]:
        """Process the lines in order and return one outcome per line."""
        if isinstance(lines, str):
            raise ValueError("pass a sequence of lines, not one string")
        return [self.consume(line) for line in lines]

    def get_order_status(self, order_id: str) -> str:
        """Return the status of an order, or NOT_FOUND for an unknown id."""
        order = self.get_order(order_id)
        return order.status if order is not None else NOT_FOUND

    def get_order(self, order_id: str) -> Optional[OrderView]:
        """Return a snapshot of an order, or None for an unknown id."""
        if not isinstance(order_id, str):
            raise ValueError(f"an order id is a string, not {order_id!r}")
        order = self._orders.get(order_id)
        return order.view() if order is not None else None

    def list_orders(
        self, limit: int, cursor: Optional[int] = None
    ) -> tuple[list[OrderView], Optional[int]]:
        """Return (page, next_cursor), newest order first.

        Orders are numbered 1, 2, 3, ... as they are placed. The page holds up to
        limit orders whose number is below the cursor, and a cursor of None starts
        at the newest order. Pass next_cursor back to get the following page.
        """
        if type(limit) is not int or limit < 1:
            raise ValueError(f"limit must be a positive integer, not {limit!r}")
        if cursor is not None and (type(cursor) is not int or cursor < 1):
            raise ValueError(f"cursor must be a positive integer or None, not {cursor!r}")
        end = len(self._placed)
        if cursor is not None:
            end = min(end, cursor - 1)
        start = max(0, end - limit)
        page = [order.view() for order in reversed(self._placed[start:end])]
        next_cursor = start + 1 if len(page) == limit else None
        return page, next_cursor

    def _apply(self, message: Message) -> str:
        """Route a parsed message to the handler for its order type."""
        order = self._orders.get(message.order_id)
        if message.order_type == "NEW":
            return self._place(message) if order is None else ORDER_EXISTS
        if order is None:
            return UNKNOWN_ORDER
        if message.operation != order.operation or message.symbol != order.symbol:
            return MISMATCH
        if message.order_type == "FILLED":
            return self._fill(order, message.quantity)
        return self._cancel(order, message.quantity)

    def _place(self, message: Message) -> str:
        order = _Order(message.order_id, message.operation, message.symbol, message.quantity)
        self._orders[message.order_id] = order
        self._placed.append(order)
        return APPLIED

    def _fill(self, order: _Order, quantity: Decimal) -> str:
        if order.canceled:
            return ORDER_CANCELED
        new_filled = order.filled + quantity
        if new_filled > order.total:
            return OVERFILL
        order.filled = new_filled
        return APPLIED

    def _cancel(self, order: _Order, quantity: Decimal) -> str:
        if quantity != order.total:
            return MISMATCH
        if order.canceled:
            return ORDER_CANCELED
        if order.filled > 0:
            return CANCEL_REFUSED
        order.canceled = True
        return APPLIED


class KeyedOrderConsumer(OrderConsumer):
    """An OrderConsumer for lines that carry an idempotency key."""

    def __init__(self) -> None:
        super().__init__()
        self._applied: dict[str, tuple[str, str, str, Decimal]] = {}

    def consume(self, line: str) -> str:
        """Process one six-field line and return its outcome.

        A key that was already applied returns DUPLICATE when the line repeats the
        earlier one, and KEY_CONFLICT when it does not.
        """
        try:
            key, message = parse_keyed_message(line)
        except ValueError:
            return MALFORMED
        fingerprint = (message.order_id, message.operation, message.symbol, message.quantity)
        if key in self._applied:
            return DUPLICATE if self._applied[key] == fingerprint else KEY_CONFLICT
        outcome = self._apply(message)
        if outcome == APPLIED:
            self._applied[key] = fingerprint
        return outcome
