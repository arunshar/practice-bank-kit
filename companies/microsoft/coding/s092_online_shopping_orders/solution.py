"""Online shopping: catalog, inventory, payment and orders whose status follows fixed rules.

All money is a whole number of cents, and all times are whole seconds.
"""
from __future__ import annotations

import threading
import time
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Mapping, Optional


class OrderStatus(Enum):
    PENDING = "pending"  # placed, units held, not paid
    PAID = "paid"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    RETURNED = "returned"


class OrderEvent(Enum):
    PAY = "pay"
    SHIP = "ship"
    DELIVER = "deliver"
    CANCEL = "cancel"
    RETURN = "return"


class InvalidTransition(Exception):
    """The order's current status does not allow the requested event."""


class OutOfStock(Exception):
    """At least one product has too few available units."""


class PaymentDeclined(Exception):
    """The payment method refused the charge and took no money."""


# ---------------------------------------------------------------- order status

# Every legal move is one entry. A missing pair is an illegal move.
_NEXT = {
    (OrderStatus.PENDING, OrderEvent.PAY): OrderStatus.PAID,
    (OrderStatus.PENDING, OrderEvent.CANCEL): OrderStatus.CANCELLED,
    (OrderStatus.PAID, OrderEvent.SHIP): OrderStatus.SHIPPED,
    (OrderStatus.PAID, OrderEvent.CANCEL): OrderStatus.CANCELLED,
    (OrderStatus.SHIPPED, OrderEvent.DELIVER): OrderStatus.DELIVERED,
    (OrderStatus.DELIVERED, OrderEvent.RETURN): OrderStatus.RETURNED,
}


def next_status(status: OrderStatus, event: OrderEvent) -> OrderStatus:
    """Return the status after the event, or raise InvalidTransition."""
    try:
        return _NEXT[(status, event)]
    except KeyError:
        raise InvalidTransition(f"cannot {event.value} an order that is {status.value}") from None


class OrderState:
    """Variant: one object per status. By default a state refuses every event."""

    status: OrderStatus

    def transition(self, event: OrderEvent) -> "OrderState":
        """Return the state after the event, or raise InvalidTransition."""
        raise InvalidTransition(f"cannot {event.value} an order that is {self.status.value}")


class _Pending(OrderState):
    status = OrderStatus.PENDING

    def transition(self, event: OrderEvent) -> OrderState:
        if event is OrderEvent.PAY:
            return _Paid()
        if event is OrderEvent.CANCEL:
            return _Cancelled()
        return super().transition(event)


class _Paid(OrderState):
    status = OrderStatus.PAID

    def transition(self, event: OrderEvent) -> OrderState:
        if event is OrderEvent.SHIP:
            return _Shipped()
        if event is OrderEvent.CANCEL:
            return _Cancelled()
        return super().transition(event)


class _Shipped(OrderState):
    status = OrderStatus.SHIPPED

    def transition(self, event: OrderEvent) -> OrderState:
        if event is OrderEvent.DELIVER:
            return _Delivered()
        return super().transition(event)


class _Delivered(OrderState):
    status = OrderStatus.DELIVERED

    def transition(self, event: OrderEvent) -> OrderState:
        if event is OrderEvent.RETURN:
            return _Returned()
        return super().transition(event)


class _Cancelled(OrderState):
    status = OrderStatus.CANCELLED


class _Returned(OrderState):
    status = OrderStatus.RETURNED


def state_for(status: OrderStatus) -> OrderState:
    """Return the state object that stands for this status."""
    for cls in (_Pending, _Paid, _Shipped, _Delivered, _Cancelled, _Returned):
        if cls.status is status:
            return cls()
    raise ValueError(f"unknown status: {status!r}")


# ---------------------------------------------------------- catalog, inventory

def _check_count(value: object, what: str) -> None:
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{what} must be a positive integer, got {value!r}")


def _check_items(items: Mapping[str, int]) -> None:
    if not items:
        raise ValueError("at least one product is required")
    for sku, quantity in items.items():
        _check_count(quantity, f"quantity of {sku!r}")


class Catalog:
    """Products and their current unit prices in cents."""

    def __init__(self, prices: Mapping[str, int]) -> None:
        self._prices: dict[str, int] = {}
        for sku, price in prices.items():
            self.set_price(sku, price)

    def set_price(self, sku: str, price: int) -> None:
        """Add a product, or change the price of a known one."""
        _check_count(price, f"price of {sku!r}")
        self._prices[sku] = price

    def price(self, sku: str) -> int:
        """Return the current unit price, or raise ValueError for an unknown product."""
        if sku not in self._prices:
            raise ValueError(f"unknown product: {sku!r}")
        return self._prices[sku]


class Inventory:
    """Unit counts. Available units are the units on hand that no order holds."""

    def __init__(self) -> None:
        self._on_hand: dict[str, int] = {}
        self._held: dict[str, int] = {}
        self._lock = threading.Lock()

    def on_hand(self, sku: str) -> int:
        """Return the units in the warehouse, held ones included."""
        return self._on_hand.get(sku, 0)

    def available(self, sku: str) -> int:
        """Return the units that a new order could take."""
        with self._lock:
            return self._available(sku)

    def _available(self, sku: str) -> int:
        return self._on_hand.get(sku, 0) - self._held.get(sku, 0)

    def add(self, items: Mapping[str, int]) -> None:
        """Put units into the warehouse."""
        _check_items(items)
        with self._lock:
            for sku, quantity in items.items():
                self._on_hand[sku] = self._on_hand.get(sku, 0) + quantity

    def hold(self, items: Mapping[str, int]) -> None:
        """Hold every requested unit, or raise OutOfStock and hold nothing."""
        _check_items(items)
        with self._lock:
            # Check everything first, so a failure leaves nothing to undo.
            for sku, quantity in items.items():
                if quantity > self._available(sku):
                    raise OutOfStock(f"{sku!r}: wanted {quantity}, available {self._available(sku)}")
            for sku, quantity in items.items():
                self._held[sku] = self._held.get(sku, 0) + quantity

    def release(self, items: Mapping[str, int]) -> None:
        """End a hold and make the units available again."""
        self._end_hold(items, leaves_warehouse=False)

    def ship(self, items: Mapping[str, int]) -> None:
        """End a hold because the units left the warehouse."""
        self._end_hold(items, leaves_warehouse=True)

    def _end_hold(self, items: Mapping[str, int], leaves_warehouse: bool) -> None:
        _check_items(items)
        with self._lock:
            for sku, quantity in items.items():
                if quantity > self._held.get(sku, 0):
                    raise ValueError(f"{sku!r}: fewer than {quantity} units are held")
            for sku, quantity in items.items():
                self._held[sku] -= quantity
                if leaves_warehouse:
                    self._on_hand[sku] -= quantity


# --------------------------------------------------------------------- payment

class PaymentMethod(ABC):
    """What the shop needs from any way of paying."""

    @abstractmethod
    def charge(self, order_id: int, amount: int) -> str:
        """Take the amount and return a receipt, or raise PaymentDeclined.

        A repeated charge for the same order returns the first receipt and takes nothing more.
        """

    @abstractmethod
    def refund(self, receipt: str) -> None:
        """Give back the full charge behind the receipt. Raise ValueError if it is not refundable."""


class _RecordedPayment(PaymentMethod):
    """Shared receipt keeping. A subclass only says how money moves."""

    def __init__(self) -> None:
        self._by_order: dict[int, tuple[str, int]] = {}
        self._refundable: dict[str, int] = {}

    def charge(self, order_id: int, amount: int) -> str:
        _check_count(amount, "amount")
        if order_id in self._by_order:
            receipt, charged = self._by_order[order_id]
            if charged != amount:
                raise ValueError(f"order {order_id} was already charged {charged}")
            return receipt
        self._take(amount)
        receipt = f"receipt-{len(self._by_order) + 1}"
        self._by_order[order_id] = (receipt, amount)
        self._refundable[receipt] = amount
        return receipt

    def refund(self, receipt: str) -> None:
        if receipt not in self._refundable:
            raise ValueError(f"nothing to refund for {receipt!r}")
        self._give_back(self._refundable.pop(receipt))

    @abstractmethod
    def _take(self, amount: int) -> None: ...

    @abstractmethod
    def _give_back(self, amount: int) -> None: ...


class Wallet(_RecordedPayment):
    """Prepaid money. A charge above the balance is declined."""

    def __init__(self, balance: int) -> None:
        if isinstance(balance, bool) or not isinstance(balance, int) or balance < 0:
            raise ValueError("balance must be a non-negative integer")
        super().__init__()
        self.balance = balance

    def _take(self, amount: int) -> None:
        if amount > self.balance:
            raise PaymentDeclined("the wallet balance is too low")
        self.balance -= amount

    def _give_back(self, amount: int) -> None:
        self.balance += amount


class CreditCard(_RecordedPayment):
    """Borrowed money. A charge that would push the debt above the limit is declined."""

    def __init__(self, limit: int) -> None:
        _check_count(limit, "limit")
        super().__init__()
        self.limit = limit
        self.owed = 0

    def _take(self, amount: int) -> None:
        if self.owed + amount > self.limit:
            raise PaymentDeclined("the card limit is too low")
        self.owed += amount

    def _give_back(self, amount: int) -> None:
        self.owed -= amount


# ---------------------------------------------------------------------- orders

@dataclass(frozen=True)
class OrderLine:
    sku: str
    quantity: int
    unit_price: int


@dataclass(frozen=True)
class OrderView:
    """A read-only picture of one order. Later changes do not alter it."""

    order_id: int
    customer_id: str
    lines: tuple[OrderLine, ...]
    total: int
    status: OrderStatus
    history: tuple[tuple[OrderStatus, int], ...]  # (status, time), oldest first


class _Order:
    """The changing record. Only ShoppingService holds a reference to it."""

    def __init__(self, order_id: int, customer_id: str, lines: tuple[OrderLine, ...], now: int) -> None:
        self.order_id = order_id
        self.customer_id = customer_id
        self.lines = lines
        self.total = sum(line.quantity * line.unit_price for line in lines)
        self.items = {line.sku: line.quantity for line in lines}
        self.placed_at = now
        self.status = OrderStatus.PENDING
        self.history = [(self.status, now)]
        self.payment: Optional[tuple[PaymentMethod, str]] = None

    def move_to(self, status: OrderStatus, now: int) -> None:
        self.status = status
        self.history.append((status, now))

    def refund(self) -> None:
        if self.payment is not None:
            method, receipt = self.payment
            method.refund(receipt)

    def view(self) -> OrderView:
        return OrderView(self.order_id, self.customer_id, self.lines, self.total,
                         self.status, tuple(self.history))


class ShoppingService:
    """Places orders and moves them through their life.

    A refused action or a failed payment call changes nothing in the shop, except
    that place_order and pay may first cancel overdue orders.
    """

    # Every action uses the same order: check the status, move the money, then
    # record the stock change and the new status. The step that can fail for
    # outside reasons comes before anything that would need an undo.

    def __init__(self, catalog: Catalog, inventory: Inventory,
                 clock: Optional[Callable[[], int]] = None,
                 hold_seconds: Optional[int] = None) -> None:
        """Create a shop with no orders. Without hold_seconds, unpaid orders never expire."""
        if hold_seconds is not None:
            _check_count(hold_seconds, "hold_seconds")
        self._catalog = catalog
        self._inventory = inventory
        self._clock = clock if clock is not None else lambda: int(time.time())
        self._hold_seconds = hold_seconds
        self._orders: dict[int, _Order] = {}
        self._requests: dict[str, tuple[str, dict[str, int], int]] = {}
        self._unpaid: deque[_Order] = deque()  # placement order, so oldest first
        self._lock = threading.RLock()

    def place_order(self, customer_id: str, items: Mapping[str, int],
                    request_id: Optional[str] = None) -> OrderView:
        """Hold the units at today's prices and return a new PENDING order.

        A repeated request_id returns the order that the first call created.
        """
        _check_items(items)
        wanted = dict(items)
        with self._lock:
            self.expire_unpaid()
            if request_id is not None and request_id in self._requests:
                old_customer, old_items, order_id = self._requests[request_id]
                if (old_customer, old_items) != (customer_id, wanted):
                    raise ValueError(f"request id {request_id!r} was used for another order")
                return self._orders[order_id].view()
            # Unknown products fail here, before any stock is held.
            lines = tuple(OrderLine(sku, n, self._catalog.price(sku)) for sku, n in wanted.items())
            self._inventory.hold(wanted)
            order = _Order(len(self._orders) + 1, customer_id, lines, self._clock())
            self._orders[order.order_id] = order
            if self._hold_seconds is not None:
                self._unpaid.append(order)
            if request_id is not None:
                self._requests[request_id] = (customer_id, wanted, order.order_id)
            return order.view()

    def get_order(self, order_id: int) -> OrderView:
        """Return the order as it is now, or raise ValueError for an unknown id."""
        with self._lock:
            return self._find(order_id).view()

    def pay(self, order_id: int, method: PaymentMethod) -> OrderView:
        """Charge the total and return the PAID order. A declined order stays PENDING."""
        with self._lock:
            self.expire_unpaid()
            order = self._find(order_id)
            status = next_status(order.status, OrderEvent.PAY)
            receipt = method.charge(order_id, order.total)
            order.payment = (method, receipt)
            return self._move(order, status)

    def ship(self, order_id: int) -> OrderView:
        """Send the units out of the warehouse and return the SHIPPED order."""
        with self._lock:
            order = self._find(order_id)
            status = next_status(order.status, OrderEvent.SHIP)
            self._inventory.ship(order.items)
            return self._move(order, status)

    def deliver(self, order_id: int) -> OrderView:
        """Return the DELIVERED order."""
        with self._lock:
            order = self._find(order_id)
            return self._move(order, next_status(order.status, OrderEvent.DELIVER))

    def cancel(self, order_id: int) -> OrderView:
        """Refund any payment, free the units and return the CANCELLED order."""
        with self._lock:
            order = self._find(order_id)
            status = next_status(order.status, OrderEvent.CANCEL)
            order.refund()
            self._inventory.release(order.items)
            return self._move(order, status)

    def return_order(self, order_id: int) -> OrderView:
        """Refund the payment, restock the units and return the RETURNED order."""
        with self._lock:
            order = self._find(order_id)
            status = next_status(order.status, OrderEvent.RETURN)
            order.refund()
            self._inventory.add(order.items)
            return self._move(order, status)

    def expire_unpaid(self) -> list[int]:
        """Cancel each PENDING order that is at least hold_seconds old. Return their ids, oldest first."""
        expired: list[int] = []
        if self._hold_seconds is None:
            return expired
        with self._lock:
            now = self._clock()
            while self._unpaid and now - self._unpaid[0].placed_at >= self._hold_seconds:
                order = self._unpaid.popleft()
                if order.status is OrderStatus.PENDING:  # others were paid or cancelled already
                    self.cancel(order.order_id)
                    expired.append(order.order_id)
        return expired

    def _find(self, order_id: int) -> _Order:
        # True and 1.0 would otherwise find order 1, because they equal 1.
        if type(order_id) is not int or order_id not in self._orders:
            raise ValueError(f"unknown order: {order_id!r}")
        return self._orders[order_id]

    def _move(self, order: _Order, status: OrderStatus) -> OrderView:
        order.move_to(status, self._clock())
        return order.view()
