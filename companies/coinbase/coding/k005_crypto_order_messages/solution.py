"""Order status from a stream of order messages: NEW, FILLED and CANCEL lines."""
from __future__ import annotations

import re
from decimal import Context, Decimal
from typing import Iterable, NamedTuple, Optional

BUY = "BUY"
SELL = "SELL"

# Status values that get_order_status returns.
NEW = "NEW"
IN_PROGRESS = "IN_PROGRESS"
COMPLETED = "COMPLETED"
CANCELED = "CANCELED"
NOT_FOUND = "NOT_FOUND"

# Outcomes that consume returns. Only APPLIED means that something changed.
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


# ------------------------------------------------------------------- parsing

# [0-9] accepts the ten ASCII digits only, while \d and str.isdigit accept more.
_QUANTITY = re.compile(r"[0-9]{1,18}(\.[0-9]{1,18})?")
# Two 36-digit numbers add exactly in 60 digits. The default context keeps 28.
_EXACT = Context(prec=60)


def _split(line: str, field_count: int) -> list[str]:
    """Split a line into exactly field_count non-empty fields, or raise ValueError."""
    if not isinstance(line, str):
        raise ValueError(f"a message must be a string, not {line!r}")
    fields = [field.strip() for field in line.split(",")]
    if len(fields) != field_count or not all(fields):
        raise ValueError(f"expected {field_count} non-empty fields: {line!r}")
    return fields


def _build(fields: list[str]) -> Message:
    """Check the five order fields and convert the quantity."""
    order_id, operation, symbol, quantity_text, order_type = fields
    if operation not in (BUY, SELL):
        raise ValueError(f"unknown operation {operation!r}")
    if order_type not in ("NEW", "FILLED", "CANCEL"):
        raise ValueError(f"unknown order type {order_type!r}")
    if not _QUANTITY.fullmatch(quantity_text):
        raise ValueError(f"bad quantity {quantity_text!r}")
    quantity = Decimal(quantity_text)
    if quantity == 0:
        raise ValueError("the quantity must be positive")
    return Message(order_id, operation, symbol, quantity, order_type)


def parse_message(line: str) -> Message:
    """Return the Message for "orderId, operation, symbol, quantity, orderType".

    Spaces around a field are ignored. Raise ValueError for a malformed line.
    """
    return _build(_split(line, 5))


def parse_keyed_message(line: str) -> tuple[str, Message]:
    """Return (key, Message) for a line whose sixth field is an idempotency key.

    Raise ValueError for a malformed line.
    """
    fields = _split(line, 6)
    return fields[5], _build(fields[:5])


# ------------------------------------------------------------------ consumer

class _Order:
    """Mutable state of one order. The status is computed, so it cannot drift."""

    __slots__ = ("sequence", "order_id", "operation", "symbol", "total", "filled", "canceled")

    def __init__(self, sequence: int, message: Message) -> None:
        self.sequence = sequence
        self.order_id = message.order_id
        self.operation = message.operation
        self.symbol = message.symbol
        self.total = message.quantity
        self.filled = Decimal(0)
        self.canceled = False

    def status(self) -> str:
        if self.canceled:
            return CANCELED
        if self.filled == 0:
            return NEW
        return COMPLETED if self.filled == self.total else IN_PROGRESS

    def view(self) -> OrderView:
        return OrderView(self.order_id, self.operation, self.symbol,
                         self.total, self.filled, self.status())


class OrderConsumer:
    """Reads order messages and answers questions about the stored orders."""

    def __init__(self) -> None:
        self._orders: dict[str, _Order] = {}
        self._by_sequence: list[_Order] = []  # order number n sits at index n - 1

    def consume(self, line: str) -> str:
        """Process one line and return its outcome constant.

        Every outcome except APPLIED leaves the stored orders unchanged.
        """
        try:
            message = parse_message(line)
        except ValueError:
            return MALFORMED
        return self._apply(message)

    def consume_messages(self, lines: Iterable[str]) -> list[str]:
        """Process the lines in order and return one outcome for each line.

        Raise ValueError when lines is a single string.
        """
        if isinstance(lines, str):
            raise ValueError("pass a sequence of lines, not one string")
        return [self.consume(line) for line in lines]

    def get_order_status(self, order_id: str) -> str:
        """Return the status of the order, or NOT_FOUND for an unknown id.

        Raise ValueError when order_id is not a string.
        """
        view = self.get_order(order_id)
        return NOT_FOUND if view is None else view.status

    def get_order(self, order_id: str) -> Optional[OrderView]:
        """Return the details of the order, or None for an unknown id.

        Raise ValueError when order_id is not a string.
        """
        if not isinstance(order_id, str):
            raise ValueError(f"an order id is a string, not {order_id!r}")
        order = self._orders.get(order_id)
        return None if order is None else order.view()

    def list_orders(
        self, limit: int, cursor: Optional[int] = None
    ) -> tuple[list[OrderView], Optional[int]]:
        """Return (page, next_cursor), with the most recently placed order first.

        Orders are numbered 1, 2, 3, ... as their NEW lines are applied. The page
        holds up to limit orders whose number is below cursor. A cursor of None
        starts at the newest order. next_cursor is the number of the last order
        on the page, or None when no older order remains.
        Raise ValueError unless limit and cursor are positive integers.
        """
        if type(limit) is not int or limit < 1:
            raise ValueError(f"limit must be a positive integer, not {limit!r}")
        if cursor is not None and (type(cursor) is not int or cursor < 1):
            raise ValueError(f"cursor must be a positive integer or None, not {cursor!r}")
        count = len(self._by_sequence)
        # Orders numbered below the cursor occupy indices 0 .. end - 1.
        end = count if cursor is None else min(count, cursor - 1)
        start = max(0, end - limit)
        page = [order.view() for order in reversed(self._by_sequence[start:end])]
        return page, (start + 1 if start > 0 else None)

    def _apply(self, message: Message) -> str:
        """Run one parsed message through the state machine."""
        order = self._orders.get(message.order_id)
        if message.order_type == "NEW":
            if order is not None:
                return ORDER_EXISTS
            order = _Order(len(self._by_sequence) + 1, message)
            self._orders[message.order_id] = order
            self._by_sequence.append(order)
            return APPLIED

        if order is None:
            return UNKNOWN_ORDER
        if (message.operation, message.symbol) != (order.operation, order.symbol):
            return MISMATCH
        if message.order_type == "FILLED":
            return self._fill(order, message.quantity)
        return self._cancel(order, message.quantity)

    @staticmethod
    def _fill(order: _Order, quantity: Decimal) -> str:
        if order.canceled:
            return ORDER_CANCELED
        new_filled = _EXACT.add(order.filled, quantity)
        if new_filled > order.total:
            return OVERFILL
        order.filled = new_filled
        return APPLIED

    @staticmethod
    def _cancel(order: _Order, quantity: Decimal) -> str:
        if quantity != order.total:  # a CANCEL line repeats the original size
            return MISMATCH
        if order.canceled:
            return ORDER_CANCELED
        if order.filled > 0:
            return CANCEL_REFUSED
        order.canceled = True
        return APPLIED


class KeyedOrderConsumer(OrderConsumer):
    """Same service, for lines that carry an idempotency key as a sixth field."""

    def __init__(self) -> None:
        super().__init__()
        self._applied: dict[str, Message] = {}

    def consume(self, line: str) -> str:
        """Process one six-field line and return its outcome constant.

        When an earlier line with the same key was APPLIED, nothing changes. The
        outcome is then DUPLICATE for equal order fields and KEY_CONFLICT for
        different ones.
        """
        try:
            key, message = parse_keyed_message(line)
        except ValueError:
            return MALFORMED
        earlier = self._applied.get(key)
        if earlier is not None:
            return DUPLICATE if earlier == message else KEY_CONFLICT
        outcome = self._apply(message)
        # A refused line changed nothing, so its key stays free for a retry.
        if outcome == APPLIED:
            self._applied[key] = message
        return outcome
