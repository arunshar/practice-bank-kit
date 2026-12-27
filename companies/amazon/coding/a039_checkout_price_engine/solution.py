"""Checkout price engine with discounts. All money is in whole cents."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Iterable, Optional, Sequence


class Tier(Enum):
    """The tier of a customer."""

    STANDARD = "standard"
    PREMIUM = "premium"


class Stacking(Enum):
    """What happens when several discounts are eligible for one line.

    ADD: each discount is worked out on the full line price, the amounts are
        added, and the line stops at zero.
    BEST: only the discount with the largest amount counts. The earliest
        discount in the engine's list wins a tie.
    SEQUENTIAL: each discount is worked out on what is still owed after the
        discounts before it, in the engine's list order.
    """

    ADD = "add"
    BEST = "best"
    SEQUENTIAL = "sequential"


def _check_int(name: str, value: object, low: int, high: Optional[int] = None) -> None:
    """Raise ValueError unless value is a plain integer in [low, high]."""
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if value < low or (high is not None and value > high):
        raise ValueError(f"{name} is out of range: {value}")


def _round_half_up(numerator: int, denominator: int) -> int:
    """Divide non-negative integers and round a half cent up."""
    return (2 * numerator + denominator) // (2 * denominator)


@dataclass(frozen=True)
class LineItem:
    """One cart line. Raises ValueError on an empty id, a negative price or a
    quantity below 1."""

    product_id: str
    unit_price: int
    quantity: int

    def __post_init__(self) -> None:
        if not isinstance(self.product_id, str) or not self.product_id:
            raise ValueError("product_id must be a non-empty string")
        _check_int("unit_price", self.unit_price, 0)
        _check_int("quantity", self.quantity, 1)

    @property
    def subtotal(self) -> int:
        """Return the line price in cents before any discount."""
        return self.unit_price * self.quantity


@dataclass(frozen=True)
class Customer:
    """The person who checks out. Raises ValueError if tier is not a Tier."""

    tier: Tier = Tier.STANDARD

    def __post_init__(self) -> None:
        if not isinstance(self.tier, Tier):
            raise ValueError("tier must be a Tier")


class Discount(ABC):
    """One discount rule.

    product_ids limits the rule to those products, and None means every product.
    tiers limits the rule to those tiers, and None means every tier.
    Raises ValueError on an empty limit or on a limit with wrong values.
    """

    kind: str = "DISCOUNT"

    def __init__(
        self,
        product_ids: Optional[Iterable[str]] = None,
        tiers: Optional[Iterable[Tier]] = None,
    ) -> None:
        # A bare string would silently become a set of single letters.
        if isinstance(product_ids, str):
            raise ValueError("product_ids must be a collection of ids")
        try:
            self.product_ids = None if product_ids is None else frozenset(product_ids)
            self.tiers = None if tiers is None else frozenset(tiers)
        except TypeError:  # one bare Tier or number, or an unhashable entry
            raise ValueError("product_ids and tiers must be collections") from None
        if self.product_ids is not None and (
            not self.product_ids
            or any(not isinstance(p, str) or not p for p in self.product_ids)
        ):
            raise ValueError("product_ids must hold non-empty strings")
        if self.tiers is not None and (
            not self.tiers or any(not isinstance(t, Tier) for t in self.tiers)
        ):
            raise ValueError("tiers must hold Tier values")

    def is_eligible(self, item: LineItem, customer: Customer) -> bool:
        """Return True if this rule may be used for this line and customer."""
        product_ok = self.product_ids is None or item.product_id in self.product_ids
        tier_ok = self.tiers is None or customer.tier in self.tiers
        return product_ok and tier_ok

    @abstractmethod
    def apply(self, item: LineItem, amount_due: Optional[int] = None) -> int:
        """Return how many cents to take off the line. Change nothing.

        amount_due is what is still owed on the line, and None means the full
        line price. Raises ValueError if it is outside 0 to the line price.
        """


def _owed(item: LineItem, amount_due: Optional[int]) -> int:
    """Return the checked amount that a discount works on."""
    if amount_due is None:
        return item.subtotal
    _check_int("amount_due", amount_due, 0, item.subtotal)
    return amount_due


class PercentOff(Discount):
    """Take a whole percent (1 to 100) off, with half a cent rounded up."""

    kind = "PERCENT_OFF"

    def __init__(
        self,
        percent: int,
        product_ids: Optional[Iterable[str]] = None,
        tiers: Optional[Iterable[Tier]] = None,
    ) -> None:
        super().__init__(product_ids, tiers)
        _check_int("percent", percent, 1, 100)
        self.percent = percent

    def apply(self, item: LineItem, amount_due: Optional[int] = None) -> int:
        owed = _owed(item, amount_due)
        return _round_half_up(owed * self.percent, 100)


class FixedOff(Discount):
    """Take a fixed number of cents (at least 1) off the whole line, and never
    more than what is owed."""

    kind = "FIXED_OFF"

    def __init__(
        self,
        amount: int,
        product_ids: Optional[Iterable[str]] = None,
        tiers: Optional[Iterable[Tier]] = None,
    ) -> None:
        super().__init__(product_ids, tiers)
        _check_int("amount", amount, 1)
        self.amount = amount

    def apply(self, item: LineItem, amount_due: Optional[int] = None) -> int:
        owed = _owed(item, amount_due)
        return min(self.amount, owed)


class BuyXGetY(Discount):
    """Make y units free for every x units paid. Both are at least 1.

    With allow_partial False, only a complete group of x + y units earns free
    units. With allow_partial True, units after the x paid ones of an
    incomplete last group are free too.
    """

    kind = "BUY_X_GET_Y"

    def __init__(
        self,
        x: int,
        y: int,
        product_ids: Optional[Iterable[str]] = None,
        tiers: Optional[Iterable[Tier]] = None,
        allow_partial: bool = False,
    ) -> None:
        super().__init__(product_ids, tiers)
        _check_int("x", x, 1)
        _check_int("y", y, 1)
        self.x = x
        self.y = y
        self.allow_partial = allow_partial

    def _free_units(self, quantity: int) -> int:
        """Return how many of quantity units are free. Raises ValueError if
        quantity is below 1."""
        _check_int("quantity", quantity, 1)
        groups, left_over = divmod(quantity, self.x + self.y)
        free = groups * self.y
        if self.allow_partial:
            free += max(0, left_over - self.x)
        return free

    def apply(self, item: LineItem, amount_due: Optional[int] = None) -> int:
        owed = _owed(item, amount_due)
        # At full price this is exactly free units times unit price. After an
        # earlier discount, each unit is worth owed / quantity.
        return _round_half_up(owed * self._free_units(item.quantity), item.quantity)


class TierUnitPrice(Discount):
    """A fourth kind: customers of one tier pay at most unit_price per unit."""

    kind = "TIER_UNIT_PRICE"

    def __init__(
        self,
        tier: Tier,
        unit_price: int,
        product_ids: Optional[Iterable[str]] = None,
    ) -> None:
        super().__init__(product_ids, [tier])
        _check_int("unit_price", unit_price, 0)
        self.unit_price = unit_price

    def apply(self, item: LineItem, amount_due: Optional[int] = None) -> int:
        owed = _owed(item, amount_due)
        return max(0, owed - self.unit_price * item.quantity)


@dataclass(frozen=True)
class LineQuote:
    """The price of one line, with (kind, cents) for each discount used on it.

    applied follows the engine's list order and skips a discount that took off
    nothing.
    """

    product_id: str
    subtotal: int
    applied: tuple[tuple[str, int], ...]
    total: int


@dataclass(frozen=True)
class Quote:
    """The price of a cart: its lines in cart order and the three sums."""

    lines: tuple[LineQuote, ...]
    subtotal: int
    discount: int
    total: int


class PriceEngine:
    """Price carts with a list of discounts and one stacking rule."""

    def __init__(
        self, discounts: Sequence[Discount], stacking: Stacking = Stacking.ADD
    ) -> None:
        """Raises ValueError if an argument has the wrong type."""
        if isinstance(discounts, Discount):
            raise ValueError("discounts must be a collection of Discount objects")
        self._discounts = tuple(discounts)
        if any(not isinstance(d, Discount) for d in self._discounts):
            raise ValueError("discounts must hold Discount objects")
        if not isinstance(stacking, Stacking):
            raise ValueError("stacking must be a Stacking")
        self._stacking = stacking

    def compute_total(self, items: Iterable[LineItem], customer: Customer) -> int:
        """Return the final total of the cart in cents."""
        return self.quote(items, customer).total

    def quote(self, items: Iterable[LineItem], customer: Customer) -> Quote:
        """Return the priced cart with its lines. An empty cart costs 0.

        Raises ValueError if two lines have the same product_id, or if a
        discount returns something other than a non-negative integer.
        """
        lines: list[LineQuote] = []
        seen: set[str] = set()
        for item in items:
            if item.product_id in seen:
                raise ValueError(f"duplicate product_id: {item.product_id}")
            seen.add(item.product_id)
            lines.append(self._price_line(item, customer))
        subtotal = sum(line.subtotal for line in lines)
        total = sum(line.total for line in lines)
        return Quote(tuple(lines), subtotal, subtotal - total, total)

    def _price_line(self, item: LineItem, customer: Customer) -> LineQuote:
        """Apply the eligible discounts to one line."""
        due = item.subtotal
        applied: list[tuple[str, int]] = []
        for discount in self._discounts:
            if not discount.is_eligible(item, customer):
                continue
            # Only SEQUENTIAL looks at the price that earlier discounts left.
            base = due if self._stacking is Stacking.SEQUENTIAL else item.subtotal
            amount = discount.apply(item, base)
            _check_int("discount amount", amount, 0)
            if self._stacking is Stacking.BEST:
                amount = min(amount, item.subtotal)
                # A strict comparison keeps the earliest discount on a tie.
                if amount > (applied[0][1] if applied else 0):
                    applied = [(discount.kind, amount)]
                    due = item.subtotal - amount
            else:
                amount = min(amount, due)  # the line never goes below zero
                if amount > 0:
                    applied.append((discount.kind, amount))
                    due -= amount
        return LineQuote(item.product_id, item.subtotal, tuple(applied), due)
