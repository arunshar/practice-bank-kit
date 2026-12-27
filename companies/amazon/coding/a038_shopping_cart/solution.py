"""a038: object-oriented shopping cart with pricing rules. Money is integer cents."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, replace
from typing import Iterable, Sequence


def _check_int(name: str, value: int, low: int, high: int | None = None) -> int:
    """Return value if it is a real int in range, otherwise raise ValueError."""
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if value < low or (high is not None and value > high):
        raise ValueError(f"{name} is out of range: {value}")
    return value


def _check_sku(sku: str) -> str:
    if not isinstance(sku, str) or not sku:
        raise ValueError("sku must be a non-empty string")
    return sku


def _percent_of(amount: int, percent: int) -> int:
    """Percent of a non-negative amount in whole cents, with half a cent rounded up."""
    return (amount * percent + 50) // 100


# ---------------------------------------------------------------- products


@dataclass(frozen=True)
class Product:
    """One product: its unique code, display name and unit price in cents."""

    sku: str
    name: str
    unit_price: int

    def __post_init__(self) -> None:
        if not isinstance(self.sku, str) or not self.sku:
            raise ValueError("sku must be a non-empty string")
        price = self.unit_price
        if isinstance(price, bool) or not isinstance(price, int) or price < 0:
            raise ValueError("unit_price must be an integer of at least 0")


class Catalog:
    """The products that the store sells, with their current prices."""

    def __init__(self, products: Iterable[Product]) -> None:
        """Hold the given products. Raise ValueError if two share a SKU."""
        self._products: dict[str, Product] = {}
        for product in products:
            if product.sku in self._products:
                raise ValueError(f"duplicate sku: {product.sku}")
            self._products[product.sku] = product

    def get(self, sku: str) -> Product:
        """Return the current product for sku. Raise ValueError if it is unknown."""
        _check_sku(sku)
        if sku not in self._products:
            raise ValueError(f"unknown sku: {sku}")
        return self._products[sku]

    def set_price(self, sku: str, unit_price: int) -> None:
        """Change the unit price of a known product."""
        self._products[sku] = replace(self.get(sku), unit_price=unit_price)


# ---------------------------------------------------------------- rules


class ItemRule(ABC):
    """A promotion on one product. Subclass it to add a new kind of promotion."""

    def __init__(self, sku: str, label: str) -> None:
        """Store the product code and the text that a receipt shows."""
        self.sku = _check_sku(sku)
        self.label = label

    @abstractmethod
    def line_total(self, unit_price: int, quantity: int) -> int:
        """Return the cost in cents of quantity units under this promotion."""


class PackPrice(ItemRule):
    """Every full group of size units costs price. Leftover units cost the unit price."""

    def __init__(self, sku: str, size: int, price: int) -> None:
        super().__init__(sku, f"{size} for {price}")
        self.size = _check_int("size", size, 2)
        self.price = _check_int("price", price, 0)

    def line_total(self, unit_price: int, quantity: int) -> int:
        """Return the cost in cents of quantity units under this promotion."""
        packs, singles = divmod(quantity, self.size)
        return packs * self.price + singles * unit_price


class BuyXGetY(ItemRule):
    """After each buy paid units, the next free units cost nothing."""

    def __init__(self, sku: str, buy: int, free: int) -> None:
        super().__init__(sku, f"buy {buy} get {free} free")
        self.buy = _check_int("buy", buy, 1)
        self.free = _check_int("free", free, 1)

    def line_total(self, unit_price: int, quantity: int) -> int:
        """Return the cost in cents of quantity units under this promotion."""
        groups, rest = divmod(quantity, self.buy + self.free)
        # In the last, partial group only the first `buy` units are paid.
        paid = groups * self.buy + min(rest, self.buy)
        return paid * unit_price


class VolumePercent(ItemRule):
    """The whole line gets percent off when it has at least min_quantity units."""

    def __init__(self, sku: str, min_quantity: int, percent: int) -> None:
        super().__init__(sku, f"{percent}% off for {min_quantity} or more")
        self.min_quantity = _check_int("min_quantity", min_quantity, 1)
        self.percent = _check_int("percent", percent, 1, 100)

    def line_total(self, unit_price: int, quantity: int) -> int:
        """Return the cost in cents of quantity units under this promotion."""
        regular = unit_price * quantity
        if quantity < self.min_quantity:
            return regular
        return regular - _percent_of(regular, self.percent)


class OrderRule(ABC):
    """A promotion on the whole order. Subclass it to add a new kind."""

    def __init__(self, label: str) -> None:
        """Store the text that a receipt shows."""
        self.label = label

    @abstractmethod
    def discount(self, subtotal: int) -> int:
        """Return the cents to take off subtotal, or 0 if the rule does not apply."""


class SpendAndSave(OrderRule):
    """Take percent off the subtotal when it is at least threshold cents."""

    def __init__(self, threshold: int, percent: int) -> None:
        super().__init__(f"{percent}% off orders from {threshold}")
        self.threshold = _check_int("threshold", threshold, 0)
        self.percent = _check_int("percent", percent, 1, 100)

    def discount(self, subtotal: int) -> int:
        """Return the cents to take off subtotal, or 0 if the rule does not apply."""
        if subtotal < self.threshold:
            return 0
        return _percent_of(subtotal, self.percent)


# ---------------------------------------------------------------- receipt


@dataclass(frozen=True)
class ReceiptLine:
    """One priced line. rule is the label of the promotion used, or an empty string."""

    sku: str
    name: str
    unit_price: int
    quantity: int
    regular_total: int
    total: int
    rule: str


@dataclass(frozen=True)
class Receipt:
    """A priced cart at one moment. It does not change when the cart changes later."""

    lines: tuple[ReceiptLine, ...]
    subtotal: int
    order_discount: int
    order_rule: str
    total: int


# ---------------------------------------------------------------- cart


class Cart:
    """A shopping cart that knows quantities and asks the rules for prices."""

    def __init__(
        self,
        catalog: Catalog,
        item_rules: Iterable[ItemRule] = (),
        order_rules: Iterable[OrderRule] = (),
    ) -> None:
        """Start empty. Raise ValueError if a rule names a SKU not in the catalog."""
        self._catalog = catalog
        # Grouping by SKU means that a line only looks at its own rules.
        self._item_rules: dict[str, list[ItemRule]] = {}
        for rule in item_rules:
            catalog.get(rule.sku)
            self._item_rules.setdefault(rule.sku, []).append(rule)
        self._order_rules = list(order_rules)
        # Only quantities are stored. Prices are read when a receipt is made.
        self._quantities: dict[str, int] = {}

    # ---- changes

    def add(self, sku: str, quantity: int = 1) -> None:
        """Add at least one unit of a known product."""
        self._catalog.get(sku)
        _check_int("quantity", quantity, 1)
        self._store([(sku, self.quantity_of(sku) + quantity)])

    def remove(self, sku: str, quantity: int = 1) -> None:
        """Take units out. Raise ValueError if the cart holds fewer than quantity."""
        held = self.quantity_of(sku)
        _check_int("quantity", quantity, 1)
        if quantity > held:
            raise ValueError(f"cart holds only {held} of {sku}")
        self._store([(sku, held - quantity)])

    def set_quantity(self, sku: str, quantity: int) -> None:
        """Set the exact number of units. Zero deletes the line."""
        self._catalog.get(sku)
        _check_int("quantity", quantity, 0)
        self._store([(sku, quantity)])

    def clear(self) -> None:
        """Delete every line."""
        self._store([(sku, 0) for sku in self._quantities])

    def _store(self, changes: Sequence[tuple[str, int]]) -> None:
        """Write already validated quantities. Every change goes through here."""
        for sku, quantity in changes:
            if quantity:
                self._quantities[sku] = quantity
            else:
                self._quantities.pop(sku, None)

    # ---- questions

    def quantity_of(self, sku: str) -> int:
        """Return the units of a known product in the cart, or 0."""
        self._catalog.get(sku)
        return self._quantities.get(sku, 0)

    def receipt(self) -> Receipt:
        """Return the priced lines, subtotal, order discount and total.

        Raise ValueError if a rule returns something other than a whole number of
        cents, a negative number, or a discount larger than the subtotal.
        """
        lines = tuple(self._price_line(s, q) for s, q in self._quantities.items())
        subtotal = sum(line.total for line in lines)
        discount, label = 0, ""
        for rule in self._order_rules:
            amount = rule.discount(subtotal)
            _check_int(f"discount of rule {rule.label!r}", amount, 0, subtotal)
            if amount > discount:  # strict, so the first rule wins a tie
                discount, label = amount, rule.label
        return Receipt(lines, subtotal, discount, label, subtotal - discount)

    def total(self) -> int:
        """Return the amount to pay in cents."""
        return self.receipt().total

    def _price_line(self, sku: str, quantity: int) -> ReceiptLine:
        product = self._catalog.get(sku)
        regular = product.unit_price * quantity
        best, label = regular, ""
        for rule in self._item_rules.get(sku, ()):
            cost = rule.line_total(product.unit_price, quantity)
            _check_int(f"line total of rule {rule.label!r}", cost, 0)
            if cost < best:  # strict, so regular price and earlier rules win ties
                best, label = cost, rule.label
        return ReceiptLine(
            sku, product.name, product.unit_price, quantity, regular, best, label
        )


# ---------------------------------------------------------------- variant 1


def _check_packs(packs: Iterable[tuple[int, int]]) -> list[tuple[int, int]]:
    return [
        (_check_int("pack size", size, 2), _check_int("pack price", price, 0))
        for size, price in packs
    ]


def best_pack_total(
    unit_price: int, packs: Sequence[tuple[int, int]], quantity: int
) -> int:
    """Return the lowest cost in cents of exactly quantity units.

    packs holds (size, price) offers. Each offer can be used any number of times,
    and single units cost unit_price.
    """
    _check_int("unit_price", unit_price, 0)
    _check_int("quantity", quantity, 0)
    offers = _check_packs(packs)
    # cost[n] is the lowest cost of exactly n units.
    cost = [0] * (quantity + 1)
    for n in range(1, quantity + 1):
        best = cost[n - 1] + unit_price
        for size, price in offers:
            if size <= n:
                best = min(best, cost[n - size] + price)
        cost[n] = best
    return cost[quantity]


class PackMix(ItemRule):
    """Several (size, price) pack offers on one product, which a customer may mix."""

    def __init__(self, sku: str, packs: Sequence[tuple[int, int]]) -> None:
        super().__init__(sku, "mixed packs")
        self.packs = _check_packs(packs)

    def line_total(self, unit_price: int, quantity: int) -> int:
        """Return the cost in cents of quantity units under this promotion."""
        return best_pack_total(unit_price, self.packs, quantity)


# ---------------------------------------------------------------- variant 2


class UndoableCart(Cart):
    """A cart that can reverse its changes, most recent first."""

    def __init__(
        self,
        catalog: Catalog,
        item_rules: Iterable[ItemRule] = (),
        order_rules: Iterable[OrderRule] = (),
    ) -> None:
        """Start empty, with nothing to undo."""
        super().__init__(catalog, item_rules, order_rules)
        self._history: list[list[tuple[str, int]]] = []

    def _store(self, changes: Sequence[tuple[str, int]]) -> None:
        # Save the old quantity of each SKU that really changes.
        before = [
            (sku, self._quantities.get(sku, 0))
            for sku, quantity in changes
            if self._quantities.get(sku, 0) != quantity
        ]
        if before:
            self._history.append(before)
        super()._store(changes)

    def undo(self) -> bool:
        """Reverse the latest change and return True, or return False if none is left."""
        if not self._history:
            return False
        # Call the parent version, so that the undo is not recorded as a new change.
        super()._store(self._history.pop())
        return True
