"""k007: Crypto order system with pause, resume and cancel."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

# Number of fields in a line, counting the action itself.
_FIELD_COUNTS = {"PLACE": 5, "PAUSE": 2, "RESUME": 2, "CANCEL": 2, "FILL": 3}

# The statuses in which each action is legal. PLACE is absent because it creates the order.
_LEGAL_FROM = {
    "PAUSE": frozenset({"NEW", "IN_PROGRESS"}),
    "RESUME": frozenset({"PAUSED"}),
    "CANCEL": frozenset({"NEW", "IN_PROGRESS", "PAUSED"}),
    "FILL": frozenset({"NEW", "IN_PROGRESS"}),
}

# [0-9] accepts only the ten ASCII digits, while \d and str.isdigit accept more.
# At most 10 + 18 = 28 digits, which fits the default precision of Decimal exactly.
_QUANTITY = re.compile(r"[0-9]{1,10}(\.[0-9]{1,18})?")


@dataclass
class _Order:
    side: str
    symbol: str
    quantity: Decimal
    filled: Decimal = Decimal(0)
    paused: bool = False
    canceled: bool = False

    @property
    def status(self) -> str:
        # The status is computed from the facts, so the two can never disagree.
        if self.canceled:
            return "CANCELED"
        if self.filled == self.quantity:
            return "COMPLETED"
        if self.paused:
            return "PAUSED"
        return "IN_PROGRESS" if self.filled else "NEW"


def _split(line: str) -> tuple[str, ...]:
    return tuple(field.strip() for field in line.split(","))


def _check_name(text: str) -> None:
    """Ids and symbols must survive a round trip through one line of text."""
    if not text or "," in text or any(ch.isspace() for ch in text):
        raise ValueError("MALFORMED")


def _parse_quantity(text: str) -> Decimal:
    if not _QUANTITY.fullmatch(text) or Decimal(text) == 0:
        raise ValueError("INVALID_QUANTITY")
    return Decimal(text)


def parse_line(line: str) -> tuple[str, ...]:
    """Return the fields of one line without the spaces around them.

    Raise ValueError("UNKNOWN_ACTION") when the first field is not an action.
    Raise ValueError("MALFORMED") when the number of fields is wrong, or when
    the order id or the symbol is empty or contains whitespace.
    """
    fields = _split(line)
    if fields[0] not in _FIELD_COUNTS:
        raise ValueError("UNKNOWN_ACTION")
    if len(fields) != _FIELD_COUNTS[fields[0]]:
        raise ValueError("MALFORMED")
    _check_name(fields[1])
    if fields[0] == "PLACE":
        _check_name(fields[3])
    return fields


class OrderSystem:
    """Keep the state of every order and accept only legal actions.

    fills=True turns on the FILL action. cancel_partial=True lets CANCEL stop
    an order that is already partly filled.
    """

    def __init__(self, fills: bool = False, cancel_partial: bool = False) -> None:
        self._fills = fills
        self._cancel_partial = cancel_partial
        self._orders: dict[str, _Order] = {}
        # symbol -> ids of its open orders. A dict keeps them in placement order.
        self._open: dict[str, dict[str, None]] = {}
        # request id -> (fields of the line, reply)
        self._replies: dict[str, tuple[tuple[str, ...], str]] = {}

    # ----- base problem -----

    def place(self, order_id: str, side: str, symbol: str, quantity: str) -> str:
        """Create an order and return its status. Raise ValueError(reason) on rejection."""
        _check_name(order_id)
        _check_name(symbol)
        if side not in ("BUY", "SELL"):
            raise ValueError("INVALID_SIDE")
        amount = _parse_quantity(quantity)
        if order_id in self._orders:
            raise ValueError("DUPLICATE_ORDER")
        order = _Order(side, symbol, amount)
        self._orders[order_id] = order
        self._open.setdefault(symbol, {})[order_id] = None
        return order.status

    def pause(self, order_id: str) -> str:
        """Pause an order and return its status. Raise ValueError(reason) on rejection."""
        order = self._require(order_id, "PAUSE")
        order.paused = True
        return order.status

    def resume(self, order_id: str) -> str:
        """Resume an order and return its status. Raise ValueError(reason) on rejection."""
        order = self._require(order_id, "RESUME")
        order.paused = False
        return order.status

    def cancel(self, order_id: str) -> str:
        """Cancel an order and return its status. Raise ValueError(reason) on rejection."""
        order = self._require(order_id, "CANCEL")
        # Look at the filled amount, because the status PAUSED does not show it.
        if order.filled and not self._cancel_partial:
            raise ValueError("INVALID_TRANSITION")
        order.canceled = True
        self._close(order_id, order)
        return order.status

    def status(self, order_id: str) -> str:
        """Return the status of an order. Raise ValueError("UNKNOWN_ORDER") if it is unknown."""
        return self._find(order_id).status

    def apply(self, line: str) -> str:
        """Run one line and return "OK <id> <status>" or "ERROR <id> <reason>"."""
        if not self._fills and _split(line)[0] == "FILL":
            return "ERROR - UNKNOWN_ACTION"  # this system has no such action
        try:
            action, order_id, *rest = parse_line(line)
        except ValueError as error:
            return f"ERROR - {error}"  # no id can be trusted yet
        handlers = {
            "PLACE": self.place,
            "PAUSE": self.pause,
            "RESUME": self.resume,
            "CANCEL": self.cancel,
            "FILL": self.fill,
        }
        try:
            return f"OK {order_id} {handlers[action](order_id, *rest)}"
        except ValueError as error:
            return f"ERROR {order_id} {error}"

    # ----- variant 1: fills -----

    def fill(self, order_id: str, quantity: str) -> str:
        """Execute part or all of an order and return its status.

        Raise ValueError(reason) on rejection.
        """
        if not self._fills:
            raise ValueError("UNKNOWN_ACTION")
        amount = _parse_quantity(quantity)
        order = self._require(order_id, "FILL")
        # Subtracting stays exact. Adding first could need one digit too many.
        if amount > order.quantity - order.filled:
            raise ValueError("QUANTITY_TOO_LARGE")
        order.filled += amount
        if order.status == "COMPLETED":
            self._close(order_id, order)
        return order.status

    def remaining(self, order_id: str) -> Decimal:
        """Return the quantity that can still be filled, which is 0 for a canceled order.

        Raise ValueError("UNKNOWN_ORDER") if the order is unknown.
        """
        order = self._find(order_id)
        return Decimal(0) if order.canceled else order.quantity - order.filled

    # ----- variant 2: retried requests -----

    def apply_once(self, request_id: str, line: str) -> str:
        """Run a line the first time and return the first reply for each repeat.

        Return "ERROR - REQUEST_ID_REUSED" when the id comes back with other
        fields. Raise ValueError("MALFORMED") for a bad request id.
        """
        _check_name(request_id)
        fields = _split(line)
        if request_id not in self._replies:
            self._replies[request_id] = (fields, self.apply(line))
        first_fields, reply = self._replies[request_id]
        return reply if first_fields == fields else "ERROR - REQUEST_ID_REUSED"

    # ----- variant 3: one action for a whole symbol -----

    def apply_to_symbol(self, action: str, symbol: str) -> list[str]:
        """Pause, resume or cancel every order of a symbol that allows it.

        Return the ids that changed, in the order in which they were placed.
        Raise ValueError("UNKNOWN_ACTION") for any other action.
        """
        handlers = {"PAUSE": self.pause, "RESUME": self.resume, "CANCEL": self.cancel}
        if action not in handlers:
            raise ValueError("UNKNOWN_ACTION")
        changed = []
        # Copy the ids, because cancel removes entries during the loop.
        for order_id in list(self._open.get(symbol, ())):
            try:
                handlers[action](order_id)
            except ValueError:
                continue  # this order does not allow the action, so it stays as it is
            changed.append(order_id)
        return changed

    # ----- helpers -----

    def _find(self, order_id: str) -> _Order:
        if order_id not in self._orders:
            raise ValueError("UNKNOWN_ORDER")
        return self._orders[order_id]

    def _require(self, order_id: str, action: str) -> _Order:
        order = self._find(order_id)
        if order.status not in _LEGAL_FROM[action]:
            raise ValueError("INVALID_TRANSITION")
        return order

    def _close(self, order_id: str, order: _Order) -> None:
        ids = self._open[order.symbol]
        del ids[order_id]
        if not ids:
            del self._open[order.symbol]


def run_lines(lines: Iterable[str]) -> list[str]:
    """Run the lines on a new default OrderSystem and return one reply per non-blank line."""
    system = OrderSystem()
    return [system.apply(line) for line in lines if line.strip()]
