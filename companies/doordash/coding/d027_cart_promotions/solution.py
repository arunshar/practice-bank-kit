"""d027: choose the promotion that gives the lowest payment for a cart.

All money is a whole number of cents. Percentages are basis points, so 10000 means 100%.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Iterable, Optional

FULL_BASIS_POINTS = 10_000


def _check_int(value: object, label: str, low: int, high: Optional[int] = None) -> None:
    """Raise ValueError unless value is a plain int in [low, high]."""
    # type() is used because bool is a subclass of int.
    if type(value) is not int or value < low or (high is not None and value > high):
        limit = "" if high is None else f" and at most {high}"
        raise ValueError(f"{label} must be a whole number of at least {low}{limit}")


@dataclass(frozen=True)
class CartItem:
    """One line of a cart. Bad prices or quantities raise ValueError."""

    name: str
    unit_price_cents: int
    quantity: int = 1

    def __post_init__(self) -> None:
        if type(self.unit_price_cents) is not int or self.unit_price_cents < 0:
            raise ValueError("unit_price_cents must be a whole number of at least 0")
        if type(self.quantity) is not int or self.quantity < 1:
            raise ValueError("quantity must be a whole number of at least 1")


@dataclass(frozen=True)
class Cart:
    """Items plus one shipping fee. Bad items or a bad fee raise ValueError."""

    items: tuple[CartItem, ...]
    shipping_cents: int = 0

    def __post_init__(self) -> None:
        # Copy the items, so later changes to the caller's list cannot reach the cart.
        object.__setattr__(self, "items", tuple(self.items))
        if not all(isinstance(item, CartItem) for item in self.items):
            raise ValueError("every item must be a CartItem")
        _check_int(self.shipping_cents, "shipping_cents", 0)
        # The cart is frozen, so the sum is computed once and then reused by every promotion.
        subtotal = sum(item.unit_price_cents * item.quantity for item in self.items)
        object.__setattr__(self, "_subtotal_cents", subtotal)

    @property
    def subtotal_cents(self) -> int:
        """Return the price of all items without shipping."""
        return self._subtotal_cents

    @property
    def total_cents(self) -> int:
        """Return the price of all items plus shipping."""
        return self.subtotal_cents + self.shipping_cents


class Promotion(ABC):
    """Any offer that can lower the payment for a cart."""

    name: str

    def applies_to(self, cart: Cart) -> bool:
        """Return True when this promotion may be used on the cart."""
        return True

    @abstractmethod
    def discount_cents(self, cart: Cart) -> int:
        """Return the cents saved on this cart, from 0 up to the cart total."""


@dataclass(frozen=True)
class PercentagePromotion(Promotion):
    """A percentage off the item total. Shipping is never reduced."""

    name: str
    basis_points: int

    def __post_init__(self) -> None:
        _check_int(self.basis_points, "basis_points", 0, FULL_BASIS_POINTS)

    def discount_cents(self, cart: Cart) -> int:
        """Return the cents saved, rounded to the nearest cent with halves going up."""
        half = FULL_BASIS_POINTS // 2
        return (cart.subtotal_cents * self.basis_points + half) // FULL_BASIS_POINTS


@dataclass(frozen=True)
class FixedPromotion(Promotion):
    """A set amount off the bill, or off the items only if covers_shipping is False."""

    name: str
    amount_cents: int
    covers_shipping: bool = True

    def __post_init__(self) -> None:
        _check_int(self.amount_cents, "amount_cents", 0)
        if type(self.covers_shipping) is not bool:
            raise ValueError("covers_shipping must be True or False")

    def discount_cents(self, cart: Cart) -> int:
        """Return the cents saved, which never exceed the part of the bill it covers."""
        covered = cart.total_cents if self.covers_shipping else cart.subtotal_cents
        return min(self.amount_cents, covered)


@dataclass(frozen=True)
class MinimumSpendPromotion(Promotion):
    """The inner promotion, valid only when the item total reaches minimum_cents."""

    inner: Promotion
    minimum_cents: int

    def __post_init__(self) -> None:
        _check_promotion(self.inner)
        _check_int(self.minimum_cents, "minimum_cents", 0)

    @property
    def name(self) -> str:
        """Return the name of the inner promotion."""
        return self.inner.name

    def applies_to(self, cart: Cart) -> bool:
        """Return True when the item total reaches the minimum and the inner offer applies."""
        return cart.subtotal_cents >= self.minimum_cents and self.inner.applies_to(cart)

    def discount_cents(self, cart: Cart) -> int:
        """Return the inner discount, or 0 when this offer does not apply."""
        if not self.applies_to(cart):
            return 0
        return self.inner.discount_cents(cart)


@dataclass(frozen=True)
class CappedPromotion(Promotion):
    """The inner promotion, with a saving of at most cap_cents."""

    inner: Promotion
    cap_cents: int

    def __post_init__(self) -> None:
        _check_promotion(self.inner)
        _check_int(self.cap_cents, "cap_cents", 0)

    @property
    def name(self) -> str:
        """Return the name of the inner promotion."""
        return self.inner.name

    def applies_to(self, cart: Cart) -> bool:
        """Return True when the inner promotion may be used on the cart."""
        return self.inner.applies_to(cart)

    def discount_cents(self, cart: Cart) -> int:
        """Return the inner discount, but never more than the cap."""
        return min(self.cap_cents, self.inner.discount_cents(cart))


@dataclass(frozen=True)
class Quote:
    """The final payment and the promotion used, or None when none is used."""

    total_cents: int
    promotion: Optional[Promotion]


@dataclass(frozen=True)
class PairQuote:
    """The final payment and the promotion of each type used, or None for each unused type."""

    total_cents: int
    percentage: Optional[PercentagePromotion]
    fixed: Optional[FixedPromotion]


def _check_promotion(promotion: object) -> None:
    if not isinstance(promotion, Promotion):
        raise ValueError("expected a Promotion")


def _largest_saving(
    cart: Cart, promotions: Iterable[Promotion], required: bool
) -> Quote:
    total = cart.total_cents
    best_saving = 0
    best: Optional[Promotion] = None
    for promotion in promotions:
        _check_promotion(promotion)
        # Eligibility comes first, so an offer that does not apply is never priced or reported.
        if not promotion.applies_to(cart):
            continue
        saving = promotion.discount_cents(cart)
        if not 0 <= saving <= total:
            raise ValueError(f"{promotion.name} gave a discount outside 0 to the total")
        # The strict comparison keeps the earlier promotion in a tie. When one promotion
        # is required, the first usable one is taken even if it saves nothing.
        if saving > best_saving or (required and best is None):
            best_saving, best = saving, promotion
    return Quote(total - best_saving, best)


def best_promotion(cart: Cart, promotions: Iterable[Promotion]) -> Quote:
    """Return the lowest payment with at most one promotion.

    The earlier promotion wins a tie. The promotion is None when nothing saves money.
    A discount outside 0 to the cart total raises ValueError.
    """
    return _largest_saving(cart, promotions, required=False)


def best_required_promotion(cart: Cart, promotions: Iterable[Promotion]) -> Quote:
    """Return the lowest payment when exactly one usable promotion must be applied.

    The earlier promotion wins a tie, even when it saves nothing. The promotion is None
    only when no promotion applies to the cart, including when the list is empty.
    A discount outside 0 to the cart total raises ValueError.
    """
    return _largest_saving(cart, promotions, required=True)


def _split_by_type(
    promotions: Iterable[Promotion],
) -> tuple[list[PercentagePromotion], list[FixedPromotion]]:
    percentages: list[PercentagePromotion] = []
    fixed: list[FixedPromotion] = []
    for promotion in promotions:
        if isinstance(promotion, PercentagePromotion):
            percentages.append(promotion)
        elif isinstance(promotion, FixedPromotion):
            fixed.append(promotion)
        else:
            raise ValueError("only percentage and fixed promotions are accepted")
    return percentages, fixed


def best_pair(cart: Cart, promotions: Iterable[Promotion]) -> PairQuote:
    """Return the lowest payment with at most one percentage and one fixed promotion.

    The percentage comes off the original item total first, and the fixed amount comes
    off what is left. Any other promotion type raises ValueError.
    """
    percentages, fixed = _split_by_type(promotions)
    first = best_promotion(cart, percentages)
    # A percentage never touches shipping, so the rest of the payment is the item part.
    items_left = first.total_cents - cart.shipping_cents
    reduced = Cart((CartItem("items after percentage", items_left),), cart.shipping_cents)
    second = best_promotion(reduced, fixed)
    return PairQuote(second.total_cents, first.promotion, second.promotion)


class PromotionCatalog:
    """A fixed set of percentage and fixed promotions that prices many carts."""

    def __init__(self, promotions: Iterable[Promotion]) -> None:
        """Store the promotions. Any other promotion type raises ValueError."""
        percentages, fixed = _split_by_type(promotions)
        # Within one kind, the larger number saves at least as much on every cart.
        strongest: list[Promotion] = []
        if percentages:
            strongest.append(max(percentages, key=lambda p: p.basis_points))
        for covers_shipping in (True, False):
            group = [p for p in fixed if p.covers_shipping is covers_shipping]
            if group:
                strongest.append(max(group, key=lambda p: p.amount_cents))
        self._strongest = tuple(strongest)

    def lowest_total_cents(self, cart: Cart) -> int:
        """Return the lowest payment for the cart with at most one promotion."""
        return best_promotion(cart, self._strongest).total_cents
