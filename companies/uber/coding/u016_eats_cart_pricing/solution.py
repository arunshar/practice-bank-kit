"""u016: food delivery cart and pricing engine. All money is integer cents."""

from __future__ import annotations

import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, replace
from enum import Enum, IntEnum
from types import MappingProxyType
from typing import Callable, Iterable, Mapping, Sequence

# Rates are integers in basis points: 10,000 means 100 percent, or 1.0x.
FULL_RATE = 10_000


def _check_int(name: str, value: int, low: int, high: int | None = None) -> int:
    """Return value if it is a real int in range, otherwise raise ValueError."""
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if value < low or (high is not None and value > high):
        raise ValueError(f"{name} is out of range: {value}")
    return value


def _check_id(name: str, value: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")
    return value


def _check_expiry(value: int | None) -> int | None:
    return None if value is None else _check_int("expires_at", value, 0)


def _share(amount: int, rate: int) -> int:
    """Return amount * rate for a non-negative amount, with half a cent rounded up."""
    return (amount * rate + FULL_RATE // 2) // FULL_RATE


def _expired(expires_at: int | None, now: int) -> bool:
    """An offer is valid strictly before expires_at."""
    return expires_at is not None and now >= expires_at


# ------------------------------------------------------------------ errors


class VersionConflict(Exception):
    """The caller acted on an old version of the cart or of a line."""


class CartNotOpen(Exception):
    """The cart is locked for payment or already checked out."""


class PaymentDeclined(Exception):
    """The payment was refused, and the cart is open again."""


class PriceChanged(Exception):
    """The total differs from the one the customer saw. `receipt` is the new one."""

    def __init__(self, receipt: Receipt) -> None:
        super().__init__(f"the total is now {receipt.total}")
        self.receipt = receipt


# -------------------------------------------------------------------- menu


@dataclass(frozen=True)
class Customization:
    """One choice for an item. price_delta may be positive, zero or negative."""

    option_id: str
    name: str
    price_delta: int

    def __post_init__(self) -> None:
        _check_id("option_id", self.option_id)
        if isinstance(self.price_delta, bool) or not isinstance(self.price_delta, int):
            raise ValueError("price_delta must be an integer")


@dataclass(frozen=True)
class Item:
    """An item with its base price and the customizations chosen for it."""

    item_id: str
    name: str
    base_price: int
    customizations: tuple[Customization, ...] = ()

    def __post_init__(self) -> None:
        _check_id("item_id", self.item_id)
        _check_int("base_price", self.base_price, 0)

    @property
    def add_ons(self) -> int:
        """Sum of the price deltas, cut so that the unit price is at least 0."""
        return max(-self.base_price, sum(c.price_delta for c in self.customizations))

    @property
    def unit_price(self) -> int:
        """Price of one unit with its customizations."""
        return self.base_price + self.add_ons


class Menu:
    """The current items of one merchant, with the options each item allows."""

    def __init__(self, items: Iterable[Item]) -> None:
        """Hold the items. `customizations` of each one lists its allowed options.

        Raise ValueError if two items share an id, or two options of one item do.
        """
        self._items: dict[str, Item] = {}
        for item in items:
            if item.item_id in self._items:
                raise ValueError(f"duplicate item: {item.item_id}")
            option_ids = [c.option_id for c in item.customizations]
            if len(set(option_ids)) != len(option_ids):
                raise ValueError(f"duplicate option on item: {item.item_id}")
            self._items[item.item_id] = item

    def set_price(self, item_id: str, base_price: int) -> None:
        """Change the base price of an item. Raise ValueError if it is unknown."""
        self._items[item_id] = replace(self._find(item_id), base_price=base_price)

    def configure(self, item_id: str, option_ids: Sequence[str] = ()) -> Item:
        """Return the item at its current price with exactly the chosen options.

        Raise ValueError for an unknown item or an option it does not allow.
        """
        entry = self._find(item_id)
        allowed = {c.option_id: c for c in entry.customizations}
        for option_id in option_ids:
            if option_id not in allowed:
                raise ValueError(f"unknown option for {item_id}: {option_id}")
        return replace(entry, customizations=tuple(allowed[o] for o in option_ids))

    def _find(self, item_id: str) -> Item:
        if item_id not in self._items:
            raise ValueError(f"unknown item: {item_id}")
        return self._items[item_id]


@dataclass(frozen=True)
class LineItem:
    """An item, how many units of it, and the computed prices of the line."""

    item: Item
    quantity: int

    def __post_init__(self) -> None:
        _check_int("quantity", self.quantity, 1)

    @property
    def base_total(self) -> int:
        """Base price of all units."""
        return self.item.base_price * self.quantity

    @property
    def add_on_total(self) -> int:
        """Customization amount of all units."""
        return self.item.add_ons * self.quantity

    @property
    def line_price(self) -> int:
        """Price of the whole line."""
        return self.base_total + self.add_on_total


# ----------------------------------------------------------------- receipt


class Kind(Enum):
    """The receipt section that an adjustment belongs to."""

    DISCOUNT = "discount"
    SURGE = "surge"
    FEE = "fee"
    TAX = "tax"


@dataclass(frozen=True)
class Adjustment:
    """One receipt row. A discount has an amount <= 0, and other kinds have >= 0."""

    kind: Kind
    label: str
    amount: int


@dataclass(frozen=True)
class PricingDelta:
    """What one strategy contributes: receipt rows and notes for the customer."""

    adjustments: tuple[Adjustment, ...] = ()
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Receipt:
    """The full price breakdown of a cart. It never changes once it is made."""

    lines: tuple[LineItem, ...]
    adjustments: tuple[Adjustment, ...]
    notes: tuple[str, ...] = ()

    def _sum(self, kind: Kind) -> int:
        return sum(a.amount for a in self.adjustments if a.kind is kind)

    @property
    def base_price(self) -> int:
        """Base price of all items."""
        return sum(line.base_total for line in self.lines)

    @property
    def add_ons(self) -> int:
        """Customization amount of all items."""
        return sum(line.add_on_total for line in self.lines)

    @property
    def subtotal(self) -> int:
        """Base price plus add-ons."""
        return self.base_price + self.add_ons

    @property
    def discounts(self) -> int:
        """Sum of the discount rows, which is at most 0."""
        return self._sum(Kind.DISCOUNT)

    @property
    def surge(self) -> int:
        """Sum of the surge rows."""
        return self._sum(Kind.SURGE)

    @property
    def fees(self) -> int:
        """Sum of the fee rows."""
        return self._sum(Kind.FEE)

    @property
    def tax(self) -> int:
        """Sum of the tax rows."""
        return self._sum(Kind.TAX)

    @property
    def total(self) -> int:
        """The amount to pay."""
        return self.subtotal + sum(a.amount for a in self.adjustments)


# -------------------------------------------------------------- strategies


class Stage(IntEnum):
    """When a strategy runs. A lower stage runs earlier."""

    ITEM_PROMOTION = 1
    COUPON = 2
    SURGE = 3
    MEMBERSHIP = 4
    DELIVERY = 5
    TAX = 6


@dataclass(frozen=True)
class PricingContext:
    """What a strategy may read. `running` is the amount after all earlier rows."""

    lines: tuple[LineItem, ...]
    subtotal: int
    running: int
    coupon_codes: tuple[str, ...]
    is_member: bool
    now: int


class PricingStrategy(ABC):
    """One pricing rule. A subclass sets `stage` and implements `apply`."""

    stage: Stage

    @abstractmethod
    def apply(self, context: PricingContext) -> PricingDelta:
        """Return what this rule contributes. It must not change any input."""


class BuyOneGetOne(PricingStrategy):
    """In every two units of one item, one unit's base price is free."""

    stage = Stage.ITEM_PROMOTION

    def __init__(self, item_id: str, expires_at: int | None = None) -> None:
        """Cover one item. The offer is valid while now < expires_at."""
        self.item_id = _check_id("item_id", item_id)
        self.expires_at = _check_expiry(expires_at)

    def apply(self, context: PricingContext) -> PricingDelta:
        """Return one discount row, or nothing if no unit is free."""
        if _expired(self.expires_at, context.now):
            return PricingDelta()
        # Add-ons stay payable. A cheaper option can bring a unit below its base
        # price, so the credit is never more than the unit costs.
        groups = sorted(
            (min(line.item.base_price, line.item.unit_price), line.quantity)
            for line in context.lines
            if line.item.item_id == self.item_id
        )
        free_left = sum(quantity for _, quantity in groups) // 2
        credit = 0
        for unit_credit, quantity in groups:  # cheapest units are free first
            taken = min(quantity, free_left)
            credit += taken * unit_credit
            free_left -= taken
        if credit == 0:
            return PricingDelta()
        label = f"Buy one get one: {self.item_id}"
        return PricingDelta((Adjustment(Kind.DISCOUNT, label, -credit),))


@dataclass(frozen=True)
class Coupon:
    """A code that takes off either percent_bp of the amount or amount_off cents.

    Exactly one of the two is given. The code needs a subtotal of at least
    min_subtotal, and it is valid while now < expires_at.
    """

    code: str
    percent_bp: int | None = None
    amount_off: int | None = None
    min_subtotal: int = 0
    expires_at: int | None = None

    def __post_init__(self) -> None:
        _check_id("code", self.code)
        if (self.percent_bp is None) == (self.amount_off is None):
            raise ValueError("give exactly one of percent_bp and amount_off")
        if self.percent_bp is not None:
            _check_int("percent_bp", self.percent_bp, 1, FULL_RATE)
        if self.amount_off is not None:
            _check_int("amount_off", self.amount_off, 1)
        _check_int("min_subtotal", self.min_subtotal, 0)
        _check_expiry(self.expires_at)


class CouponPromotions(PricingStrategy):
    """Applies the coupon codes that the customer entered."""

    stage = Stage.COUPON

    def __init__(self, coupons: Iterable[Coupon]) -> None:
        """Know these coupons. Raise ValueError if two share a code."""
        self._coupons: dict[str, Coupon] = {}
        for coupon in coupons:
            if coupon.code in self._coupons:
                raise ValueError(f"duplicate coupon: {coupon.code}")
            self._coupons[coupon.code] = coupon

    def apply(self, context: PricingContext) -> PricingDelta:
        """Return a row per code used and a note "CODE: reason" per code refused.

        The reasons are "unknown code", "expired" and "minimum not met".
        """
        usable: list[Coupon] = []
        notes: list[str] = []
        for code in sorted(context.coupon_codes):
            coupon = self._coupons.get(code)
            if coupon is None:
                notes.append(f"{code}: unknown code")
            elif _expired(coupon.expires_at, context.now):
                notes.append(f"{code}: expired")
            elif context.subtotal < coupon.min_subtotal:
                notes.append(f"{code}: minimum not met")
            else:
                usable.append(coupon)
        # Percent codes go first, then flat codes, and code order breaks ties.
        # The total therefore does not depend on the order of typing.
        usable.sort(key=lambda c: (c.percent_bp is None, c.code))
        left = context.running
        rows: list[Adjustment] = []
        for coupon in usable:
            if coupon.percent_bp is not None:
                off = _share(left, coupon.percent_bp)
            else:
                off = min(left, coupon.amount_off or 0)
            left -= off
            rows.append(Adjustment(Kind.DISCOUNT, f"Coupon {coupon.code}", -off))
        return PricingDelta(tuple(rows), tuple(notes))


class SurgePricing(PricingStrategy):
    """Multiplies the running amount. 12,000 means 1.2x."""

    stage = Stage.SURGE

    def __init__(self, multiplier_bp: int) -> None:
        """Take a multiplier of at least 1.0x."""
        self.multiplier_bp = _check_int("multiplier_bp", multiplier_bp, FULL_RATE)

    def apply(self, context: PricingContext) -> PricingDelta:
        """Return one surge row, or nothing at 1.0x."""
        if self.multiplier_bp == FULL_RATE:
            return PricingDelta()
        extra = _share(context.running, self.multiplier_bp - FULL_RATE)
        return PricingDelta((Adjustment(Kind.SURGE, "Surge", extra),))


class MembershipDiscount(PricingStrategy):
    """Takes a fixed percent off the running amount for members."""

    stage = Stage.MEMBERSHIP

    def __init__(self, percent_bp: int) -> None:
        """Take a percent from 0.01 to 100, in basis points."""
        self.percent_bp = _check_int("percent_bp", percent_bp, 1, FULL_RATE)

    def apply(self, context: PricingContext) -> PricingDelta:
        """Return one discount row for a member, or nothing."""
        if not context.is_member:
            return PricingDelta()
        off = _share(context.running, self.percent_bp)
        return PricingDelta((Adjustment(Kind.DISCOUNT, "Membership", -off),))


class DeliveryFee(PricingStrategy):
    """Charges a delivery fee that depends on the subtotal. Members pay 0."""

    stage = Stage.DELIVERY

    def __init__(self, tiers: Sequence[tuple[int, int]]) -> None:
        """Take (min_subtotal, fee) pairs with rising minimums that start at 0."""
        if not tiers or tiers[0][0] != 0:
            raise ValueError("the first tier must start at 0")
        for minimum, fee in tiers:
            _check_int("min_subtotal", minimum, 0)
            _check_int("fee", fee, 0)
        if any(a[0] >= b[0] for a, b in zip(tiers, tiers[1:])):
            raise ValueError("tier minimums must rise")
        self.tiers = tuple(tiers)

    def apply(self, context: PricingContext) -> PricingDelta:
        """Return one fee row. The highest minimum that the subtotal reaches counts."""
        if context.is_member:
            row = Adjustment(Kind.FEE, "Delivery fee (free for members)", 0)
        else:
            fee = [f for minimum, f in self.tiers if minimum <= context.subtotal][-1]
            row = Adjustment(Kind.FEE, "Delivery fee", fee)
        return PricingDelta((row,))


class SalesTax(PricingStrategy):
    """Charges tax on the whole running amount, including the delivery fee."""

    stage = Stage.TAX

    def __init__(self, rate_bp: int) -> None:
        """Take a rate from 0 to 100 percent, in basis points."""
        self.rate_bp = _check_int("rate_bp", rate_bp, 0, FULL_RATE)

    def apply(self, context: PricingContext) -> PricingDelta:
        """Return one tax row."""
        amount = _share(context.running, self.rate_bp)
        return PricingDelta((Adjustment(Kind.TAX, "Tax", amount),))


class PricingEngine:
    """Runs strategies by stage and builds the receipt."""

    def __init__(self, strategies: Iterable[PricingStrategy]) -> None:
        """Hold the rules. Rules of the same stage keep the given order."""
        self._strategies = sorted(strategies, key=lambda s: s.stage)

    def price(
        self,
        lines: Sequence[LineItem],
        *,
        coupon_codes: Sequence[str] = (),
        is_member: bool = False,
        now: int = 0,
    ) -> Receipt:
        """Return the receipt. An empty cart has no rows and costs 0.

        Raise ValueError if a strategy returns a non-integer amount, a wrong
        sign, or a discount larger than what is still owed.
        """
        fixed = tuple(lines)
        subtotal = sum(line.line_price for line in fixed)
        if not fixed:
            return Receipt((), ())
        running = subtotal
        rows: list[Adjustment] = []
        notes: list[str] = []
        for strategy in self._strategies:
            delta = strategy.apply(
                PricingContext(
                    fixed, subtotal, running, tuple(coupon_codes), is_member, now
                )
            )
            for row in delta.adjustments:
                amount = row.amount
                if isinstance(amount, bool) or not isinstance(amount, int):
                    raise ValueError(f"{row.label}: the amount must be an integer")
                wrong_sign = amount > 0 if row.kind is Kind.DISCOUNT else amount < 0
                if wrong_sign or running + amount < 0:
                    raise ValueError(f"{row.label}: bad amount {amount}")
                running += amount
                rows.append(row)
            notes.extend(delta.notes)
        return Receipt(fixed, tuple(rows), tuple(notes))


# -------------------------------------------------------- cart and checkout


class CartStatus(Enum):
    """OPEN accepts changes, LOCKED waits for payment, CHECKED_OUT is final."""

    OPEN = "open"
    LOCKED = "locked"
    CHECKED_OUT = "checked_out"


@dataclass(frozen=True)
class CartLine:
    """One line of a cart."""

    line_id: int
    item_id: str
    option_ids: tuple[str, ...]
    quantity: int
    version: int


@dataclass(frozen=True)
class Cart:
    """A cart at one version."""

    cart_id: str
    customer_id: str
    merchant_id: str
    status: CartStatus = CartStatus.OPEN
    version: int = 1
    lines: Mapping[int, CartLine] = field(default_factory=dict)
    coupon_codes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Quote:
    """A receipt and the cart version that it was made from."""

    version: int
    receipt: Receipt


@dataclass(frozen=True)
class Order:
    """A placed order."""

    order_id: str
    cart_id: str
    version: int
    receipt: Receipt


class CartService:
    """Shared carts of one merchant menu that several devices may use at once.

    Every change takes the version that the caller last saw. A successful change
    raises the cart version by 1 and returns the new version. A failed call
    leaves the cart as it was. An unknown cart id raises ValueError.
    """

    def __init__(
        self,
        menu: Menu,
        engine: PricingEngine,
        is_member: Callable[[str], bool],
        charge: Callable[[str, int], bool],
    ) -> None:
        """Hold the parts.

        charge(token, amount) returns True if paid and False if declined. It must
        give the same answer, and move money at most once, for a repeated token.
        """
        self._menu = menu
        self._engine = engine
        self._is_member = is_member
        self._charge = charge
        self._carts: dict[str, Cart] = {}
        self._open: dict[tuple[str, str], str] = {}
        self._orders: dict[str, Order] = {}  # cart_id to its frozen order
        self._next_line_id = 1
        self._lock = threading.Lock()  # stands in for a database transaction

    def open_cart(self, customer_id: str, merchant_id: str) -> Cart:
        """Return the customer's active cart at this merchant, or make a new one.

        A cart is active until it is checked out.
        """
        key = (_check_id("customer_id", customer_id), _check_id("merchant_id", merchant_id))
        with self._lock:
            if key not in self._open:
                cart_id = f"cart-{len(self._carts) + 1}"
                self._carts[cart_id] = Cart(
                    cart_id, customer_id, merchant_id, lines=MappingProxyType({})
                )
                self._open[key] = cart_id
            return self._carts[self._open[key]]

    def get(self, cart_id: str) -> Cart:
        """Return the current view of the cart."""
        with self._lock:
            return self._find(cart_id)

    def add_item(
        self,
        cart_id: str,
        item_id: str,
        option_ids: Sequence[str],
        quantity: int,
        expected_version: int,
    ) -> int:
        """Add units. The same item with the same options joins its existing line.

        Raise ValueError for bad input, CartNotOpen, or VersionConflict.
        """
        _check_int("quantity", quantity, 1)
        # Check before sorting, because mixed types cannot be sorted.
        options = tuple(sorted(_check_id("option_id", o) for o in option_ids))
        self._menu.configure(item_id, options)  # rejects unknown ids
        with self._lock:
            cart = self._for_change(cart_id, expected_version)
            lines = dict(cart.lines)
            for line in lines.values():
                if (line.item_id, line.option_ids) == (item_id, options):
                    lines[line.line_id] = replace(
                        line, quantity=line.quantity + quantity, version=line.version + 1
                    )
                    break
            else:
                line_id = self._next_line_id
                self._next_line_id += 1
                lines[line_id] = CartLine(line_id, item_id, options, quantity, 1)
            return self._save(cart, lines=MappingProxyType(lines))

    def set_quantity(
        self, cart_id: str, line_id: int, quantity: int, expected_version: int
    ) -> int:
        """Set the units of a line, and delete the line at 0.

        Raise ValueError for a bad quantity or line, CartNotOpen, or
        VersionConflict.
        """
        _check_int("quantity", quantity, 0)
        with self._lock:
            cart = self._for_change(cart_id, expected_version)
            if line_id not in cart.lines:
                raise ValueError(f"unknown line: {line_id}")
            return self._write_quantity(cart, line_id, quantity)

    def set_line_quantity(
        self, cart_id: str, line_id: int, quantity: int, expected_line_version: int
    ) -> int:
        """Like set_quantity, but only a change to this same line is a conflict.

        Return the new cart version. Raise VersionConflict if the line changed or
        is gone.
        """
        _check_int("quantity", quantity, 0)
        with self._lock:
            cart = self._for_change(cart_id, None)
            line = cart.lines.get(line_id)
            if line is None or line.version != expected_line_version:
                raise VersionConflict(f"line {line_id} changed")
            return self._write_quantity(cart, line_id, quantity)

    def apply_coupon(self, cart_id: str, code: str, expected_version: int) -> int:
        """Attach a code. The quote decides whether it is valid.

        Raise ValueError if the code is empty or already attached, CartNotOpen, or
        VersionConflict.
        """
        _check_id("code", code)
        with self._lock:
            cart = self._for_change(cart_id, expected_version)
            if code in cart.coupon_codes:
                raise ValueError(f"coupon already attached: {code}")
            return self._save(cart, coupon_codes=cart.coupon_codes + (code,))

    def remove_coupon(self, cart_id: str, code: str, expected_version: int) -> int:
        """Detach a code. Raise ValueError if absent, CartNotOpen, or VersionConflict."""
        with self._lock:
            cart = self._for_change(cart_id, expected_version)
            if code not in cart.coupon_codes:
                raise ValueError(f"coupon not attached: {code}")
            left = tuple(c for c in cart.coupon_codes if c != code)
            return self._save(cart, coupon_codes=left)

    def quote(self, cart_id: str, now: int) -> Quote:
        """Price the cart with current menu prices and offers.

        After checkout starts, return the receipt that was fixed for the order.
        """
        with self._lock:
            cart = self._find(cart_id)
            if cart_id in self._orders:
                return Quote(cart.version, self._orders[cart_id].receipt)
            return Quote(cart.version, self._price(cart, now))

    def checkout(
        self, cart_id: str, expected_version: int, seen_total: int, now: int
    ) -> Order:
        """Charge the customer and place the order.

        Repeating a call with the same version returns the same order. Raise
        VersionConflict if the cart moved on, ValueError if it is empty, and
        PriceChanged if the total is no longer seen_total. A declined payment
        reopens the cart at a new version and raises PaymentDeclined. If charge
        itself raises, the cart stays LOCKED and a repeated call finishes it.
        """
        with self._lock:
            cart = self._find(cart_id)
            if cart.version != expected_version:
                raise VersionConflict(f"cart is at version {cart.version}")
            order = self._orders.get(cart_id)
            if order is None:
                if not cart.lines:
                    raise ValueError("the cart is empty")
                receipt = self._price(cart, now)
                if receipt.total != seen_total:
                    raise PriceChanged(receipt)
                order_id = f"{cart_id}:{cart.version}"
                order = Order(order_id, cart_id, cart.version, receipt)
                # The receipt is frozen before any money moves.
                self._orders[cart_id] = order
                self._carts[cart_id] = replace(cart, status=CartStatus.LOCKED)
            elif cart.status is CartStatus.CHECKED_OUT:
                return order

        # The slow payment call runs outside the lock. Its token makes a repeat safe.
        paid = self._charge(order.order_id, order.receipt.total)

        with self._lock:
            cart = self._carts[cart_id]
            # A repeated call may have finished this same attempt already.
            still_ours = cart.status is CartStatus.LOCKED and cart.version == order.version
            if paid:
                if still_ours:
                    self._carts[cart_id] = replace(cart, status=CartStatus.CHECKED_OUT)
                    del self._open[(cart.customer_id, cart.merchant_id)]
                return order
            if still_ours:
                # A new version gives the next attempt a new payment token.
                del self._orders[cart_id]
                self._carts[cart_id] = replace(
                    cart, status=CartStatus.OPEN, version=cart.version + 1
                )
            raise PaymentDeclined(order.order_id)

    # The helpers below expect the caller to hold the lock.

    def _find(self, cart_id: str) -> Cart:
        if cart_id not in self._carts:
            raise ValueError(f"unknown cart: {cart_id}")
        return self._carts[cart_id]

    def _for_change(self, cart_id: str, expected_version: int | None) -> Cart:
        cart = self._find(cart_id)
        if cart.status is not CartStatus.OPEN:
            raise CartNotOpen(cart_id)
        if expected_version is not None and cart.version != expected_version:
            raise VersionConflict(f"cart is at version {cart.version}")
        return cart

    def _save(self, cart: Cart, **changes: object) -> int:
        saved = replace(cart, version=cart.version + 1, **changes)
        self._carts[cart.cart_id] = saved
        return saved.version

    def _write_quantity(self, cart: Cart, line_id: int, quantity: int) -> int:
        lines = dict(cart.lines)
        if quantity == 0:
            del lines[line_id]
        else:
            line = lines[line_id]
            lines[line_id] = replace(line, quantity=quantity, version=line.version + 1)
        return self._save(cart, lines=MappingProxyType(lines))

    def _price(self, cart: Cart, now: int) -> Receipt:
        lines = [
            LineItem(self._menu.configure(c.item_id, c.option_ids), c.quantity)
            for c in cart.lines.values()
        ]
        return self._engine.price(
            lines,
            coupon_codes=cart.coupon_codes,
            is_member=self._is_member(cart.customer_id),
            now=now,
        )
