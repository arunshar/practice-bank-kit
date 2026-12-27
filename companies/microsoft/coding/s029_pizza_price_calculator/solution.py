"""s029: pizza price calculator, plus an itemized quote with configurable prices."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

SIZE_PRICES: dict[str, float] = {"small": 5.0, "medium": 10.0, "large": 15.0}
TOPPING_PRICE: float = 2.0
PREMIUM_CRUST_PRICE: float = 5.0


@dataclass(frozen=True)
class PriceBook:
    """One published set of prices. Every price is a whole number of cents.

    100 tax basis points equal 1 percent.
    """

    version: str
    sizes: Mapping[str, int]
    toppings: Mapping[str, int]
    crusts: Mapping[str, int]
    tax_basis_points: int


@dataclass(frozen=True)
class Pizza:
    """One pizza as entered by staff."""

    size: str
    toppings: tuple[str, ...]
    crust: str


@dataclass(frozen=True)
class QuoteLine:
    """One charge on the receipt, such as ("size", "medium", 1000)."""

    kind: str
    name: str
    cents: int


@dataclass(frozen=True)
class Quote:
    """The itemized price of an order, with the version of the prices used."""

    price_version: str
    lines: tuple[QuoteLine, ...]
    subtotal_cents: int
    tax_cents: int
    total_cents: int


def calculate_pizza_price(size: str, toppings: list, premium_crust: bool) -> float | None:
    """Return the price in dollars, or None when the size is not on the menu.

    Raise ValueError when the size is valid and toppings is not a list or
    tuple, or premium_crust is not a bool.
    """
    # The isinstance check also keeps an unhashable size from raising TypeError.
    if not isinstance(size, str) or size not in SIZE_PRICES:
        return None
    if not isinstance(toppings, (list, tuple)):
        raise ValueError("toppings must be a list")  # len("ham") would charge 3 toppings
    if not isinstance(premium_crust, bool):
        raise ValueError("premium_crust must be True or False")  # "no" is truthy

    price = SIZE_PRICES[size] + TOPPING_PRICE * len(toppings)
    if premium_crust:
        price += PREMIUM_CRUST_PRICE
    return price


def load_price_book(text: str) -> PriceBook:
    """Return the PriceBook described by a JSON document.

    The document is an object with exactly the keys version, sizes, toppings,
    crusts and tax_basis_points. Raise ValueError for anything invalid.
    """
    try:
        data = json.loads(text, object_pairs_hook=_object_without_repeats)
    except RecursionError:  # very deep nesting is not reported as a ValueError
        raise ValueError("the price book is nested too deeply") from None
    expected = {"version", "sizes", "toppings", "crusts", "tax_basis_points"}
    if not isinstance(data, dict) or set(data) != expected:
        raise ValueError(f"the price book needs exactly these keys: {sorted(expected)}")
    if not isinstance(data["version"], str) or not data["version"]:
        raise ValueError("version must be a non-empty string")
    return PriceBook(
        version=data["version"],
        sizes=_checked_prices("sizes", data["sizes"], may_be_empty=False),
        toppings=_checked_prices("toppings", data["toppings"], may_be_empty=True),
        crusts=_checked_prices("crusts", data["crusts"], may_be_empty=False),
        tax_basis_points=_checked_amount("tax_basis_points", data["tax_basis_points"]),
    )


def quote_order(pizzas: Sequence[Pizza], book: PriceBook) -> Quote:
    """Return the itemized quote for an order.

    Each pizza gives a "size" line, one "topping" line per topping in the
    given order, and a "crust" line. Tax is computed once on the subtotal, and
    half a cent rounds up. Raise ValueError for an empty order or for a name
    that the price book does not hold.
    """
    if not pizzas:
        raise ValueError("an order needs at least one pizza")
    lines: list[QuoteLine] = []
    for pizza in pizzas:
        if not isinstance(pizza.toppings, (list, tuple)):
            raise ValueError("toppings must be a list or tuple of names")
        lines.append(_line("size", pizza.size, book.sizes))
        lines.extend(_line("topping", name, book.toppings) for name in pizza.toppings)
        lines.append(_line("crust", pizza.crust, book.crusts))

    subtotal = sum(line.cents for line in lines)
    # Integer half-up rounding. Adding 5,000 is adding half of the divisor.
    tax = (subtotal * book.tax_basis_points + 5_000) // 10_000
    return Quote(book.version, tuple(lines), subtotal, tax, subtotal + tax)


def format_cents(cents: int) -> str:
    """Return a dollar string such as "$19.00". Raise ValueError below zero."""
    _checked_amount("cents", cents)
    return f"${cents // 100}.{cents % 100:02d}"


def _line(kind: str, name: str, prices: Mapping[str, int]) -> QuoteLine:
    if not isinstance(name, str) or name not in prices:
        raise ValueError(f"unknown {kind}: {name!r}")
    return QuoteLine(kind, name, prices[name])


def _checked_amount(label: str, value: object) -> int:
    # bool is a subclass of int, so true in the JSON would otherwise cost 1 cent.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{label} must be a whole number that is at least 0")
    return value


def _checked_prices(label: str, value: object, may_be_empty: bool) -> dict[str, int]:
    if not isinstance(value, dict) or (not value and not may_be_empty):
        raise ValueError(f"{label} must map names to prices")
    return {name: _checked_amount(f"{label}.{name}", cents) for name, cents in value.items()}


def _object_without_repeats(pairs: list[tuple[str, object]]) -> dict[str, object]:
    # json.loads keeps the last of two equal keys, which would hide a price typo.
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"repeated key: {key!r}")
        result[key] = value
    return result
