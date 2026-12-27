"""Shipping cost calculator: flat, tiered and mixed prices, plus variants."""

from __future__ import annotations

import csv
import io
from bisect import bisect_right

RATE_HEADER = ["country", "product", "min", "max", "type", "cost"]
ORDER_HEADER = ["order_id", "country", "product", "quantity"]

_INCREMENTAL = "incremental"
_FIXED = "fixed"


# ---------- shared checks ----------

def _whole(value: object, what: str, least: int = 0) -> int:
    """Return value when it is an int of at least `least`. A bool is refused."""
    if isinstance(value, bool) or not isinstance(value, int) or value < least:
        raise ValueError(f"{what} must be a whole number >= {least}: {value!r}")
    return value


def _quantities(order: dict) -> dict[str, int]:
    """Add up the units of each product, so split lines share their tiers."""
    totals: dict[str, int] = {}
    for item in order["items"]:
        quantity = _whole(item["quantity"], "quantity")
        product = item["product"]
        totals[product] = totals.get(product, 0) + quantity
    return totals


def _country_rates(order: dict, rates: dict) -> dict:
    country = order["country"]
    if country not in rates:
        raise ValueError(f"no rates for country {country!r}")
    return rates[country]


def _product_rate(country_rates: dict, product: str):
    if product not in country_rates:
        raise ValueError(f"no rate for product {product!r}")
    return country_rates[product]


def _clean_tiers(tiers: list[dict]) -> list[dict]:
    """Return checked copies of the tiers, sorted, with all four keys set."""
    cleaned = []
    for tier in tiers:
        low = _whole(tier["min"], "min", 1)
        high = tier["max"]
        if high is not None:
            _whole(high, "max", low)
        kind = tier.get("type", _INCREMENTAL)
        if kind not in (_INCREMENTAL, _FIXED):
            raise ValueError(f"unknown tier type {kind!r}")
        cost = _whole(tier["cost"], "cost")
        cleaned.append({"min": low, "max": high, "type": kind, "cost": cost})
    if not cleaned:
        raise ValueError("a product needs at least one tier")
    cleaned.sort(key=lambda tier: tier["min"])

    expected = 1  # the unit number at which the next tier has to start
    for tier in cleaned:
        # expected is None after an open-ended tier, so nothing may follow it.
        if tier["min"] != expected:
            raise ValueError("tiers must start at 1 with no gap and no overlap")
        expected = None if tier["max"] is None else tier["max"] + 1
    return cleaned


def _check_covered(quantity: int, tiers: list[dict]) -> None:
    last = tiers[-1]["max"]
    if last is not None and quantity > last:
        raise ValueError(f"quantity {quantity} is above the last tier")


def _tier_charge(tier: dict, units: int) -> int:
    """Cost that one tier adds when `units` units (at least 1) are in it."""
    return tier["cost"] if tier["type"] == _FIXED else units * tier["cost"]


def _graduated_cost(quantity: int, tiers: list[dict]) -> int:
    """Charge each tier for the units that fall inside it."""
    _check_covered(quantity, tiers)
    total = 0
    for tier in tiers:
        if quantity < tier["min"]:
            break  # no unit reaches this tier or any later one
        top = quantity if tier["max"] is None else min(quantity, tier["max"])
        total += _tier_charge(tier, top - tier["min"] + 1)
    return total


# ---------- the three parts ----------

def flat_shipping_cost(order: dict, rates: dict) -> int:
    """Return the order cost in cents when every unit has one flat price.

    rates[country][product] is the price of one unit. Raise ValueError for an
    unknown country or product, or for a bad quantity or price.
    """
    country_rates = _country_rates(order, rates)
    return sum(
        quantity * _whole(_product_rate(country_rates, product), "price")
        for product, quantity in _quantities(order).items()
    )


def tiered_shipping_cost(order: dict, rates: dict) -> int:
    """Return the order cost in cents when each unit pays its own tier's price.

    rates[country][product] is a list of tiers with min, max and cost. Raise
    ValueError for a fixed tier, a bad tier list, an unknown name, a bad
    quantity, or a quantity above the last tier.
    """
    country_rates = _country_rates(order, rates)
    total = 0
    for product, quantity in _quantities(order).items():
        tiers = _clean_tiers(_product_rate(country_rates, product))
        if any(tier["type"] == _FIXED for tier in tiers):
            raise ValueError("fixed tiers belong to mixed_shipping_cost")
        total += _graduated_cost(quantity, tiers)
    return total


def mixed_shipping_cost(order: dict, rates: dict) -> int:
    """Return the order cost in cents when tiers may be fixed or incremental.

    An incremental tier charges its cost for each unit inside it. A fixed tier
    charges its cost once when at least one unit is inside it. A tier with no
    type is incremental. Raise ValueError for bad input.
    """
    country_rates = _country_rates(order, rates)
    return sum(
        _graduated_cost(quantity, _clean_tiers(_product_rate(country_rates, product)))
        for product, quantity in _quantities(order).items()
    )


# ---------- variants ----------

def volume_shipping_cost(order: dict, rates: dict) -> int:
    """Return the order cost when a product's total quantity picks one tier.

    An incremental tier charges its cost for every unit of the product. A fixed
    tier charges its cost once. A total of zero costs 0. Raise ValueError for
    bad input.
    """
    country_rates = _country_rates(order, rates)
    total = 0
    for product, quantity in _quantities(order).items():
        tiers = _clean_tiers(_product_rate(country_rates, product))
        _check_covered(quantity, tiers)
        if quantity == 0:
            continue
        chosen = next(
            tier for tier in tiers
            if tier["max"] is None or quantity <= tier["max"]
        )
        total += _tier_charge(chosen, quantity)
    return total


def _csv_rows(text: str, header: list[str]) -> list[list[str]]:
    """Return the stripped data rows after checking the header and the widths."""
    # strict=True reports broken quotes. Without it, an open quote would swallow
    # the lines that follow.
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        rows = [[cell.strip() for cell in row] for row in reader]
    except csv.Error as error:
        raise ValueError(f"line {reader.line_num}: {error}") from error
    # Only a blank line is skipped. A row of empty cells is a broken row.
    rows = [row for row in rows if row not in ([], [""])]
    if not rows or rows[0] != header:
        raise ValueError(f"expected the header {','.join(header)}")
    for row in rows[1:]:
        if len(row) != len(header):
            raise ValueError(f"wrong number of cells: {row!r}")
    return rows[1:]


def _csv_number(cell: str) -> int:
    # str.isdigit also accepts other scripts and superscripts, so compare
    # against the ten ASCII digits.
    if not cell or any(ch not in "0123456789" for ch in cell):
        raise ValueError(f"not a whole number: {cell!r}")
    return int(cell)


def parse_rates_csv(text: str) -> dict:
    """Return rates[country][product] as tier lists read from CSV text.

    Each tier has the keys min, max, type and cost, and each list is sorted by
    min. An empty max gives None, and an empty type gives "incremental". Raise
    ValueError for a bad header, a bad row or a bad tier list.
    """
    rates: dict[str, dict[str, list[dict]]] = {}
    for country, product, low, high, kind, cost in _csv_rows(text, RATE_HEADER):
        if not country or not product:
            raise ValueError("country and product must not be empty")
        rates.setdefault(country, {}).setdefault(product, []).append({
            "min": _csv_number(low),
            "max": _csv_number(high) if high else None,
            "type": kind or _INCREMENTAL,
            "cost": _csv_number(cost),
        })
    return {
        country: {name: _clean_tiers(tiers) for name, tiers in products.items()}
        for country, products in rates.items()
    }


class ShippingQuoter:
    """Prices many orders against one set of mixed rates."""

    def __init__(self, rates: dict) -> None:
        """Take the rates and raise ValueError when any tier list is bad."""
        # For each product keep the sorted tiers, their start units, and the
        # full cost of all the tiers below each one.
        self._tables: dict[str, dict[str, tuple]] = {}
        for country, products in rates.items():
            table = self._tables[country] = {}
            for product, raw in products.items():
                tiers = _clean_tiers(raw)
                starts = [tier["min"] for tier in tiers]
                below = [0]
                for tier in tiers[:-1]:
                    size = tier["max"] - tier["min"] + 1
                    below.append(below[-1] + _tier_charge(tier, size))
                table[product] = (tiers, starts, below)

    def quote(self, order: dict) -> int:
        """Return the same cost in cents as mixed_shipping_cost.

        Raise ValueError for an unknown name, a bad quantity, or a quantity
        above the last tier.
        """
        table = _country_rates(order, self._tables)
        total = 0
        for product, quantity in _quantities(order).items():
            tiers, starts, below = _product_rate(table, product)
            _check_covered(quantity, tiers)
            if quantity == 0:
                continue
            index = bisect_right(starts, quantity) - 1
            units = quantity - starts[index] + 1
            total += below[index] + _tier_charge(tiers[index], units)
        return total


def quote_orders_csv(rates_text: str, orders_text: str) -> dict[str, int]:
    """Return the cost in cents of each order ID, in order of first appearance.

    Raise ValueError for bad CSV text, for an order ID with two countries, or
    for an order that the rates cannot price.
    """
    quoter = ShippingQuoter(parse_rates_csv(rates_text))
    orders: dict[str, dict] = {}
    for order_id, country, product, quantity in _csv_rows(orders_text, ORDER_HEADER):
        if not order_id:
            raise ValueError("order_id must not be empty")
        order = orders.setdefault(order_id, {"country": country, "items": []})
        if order["country"] != country:
            raise ValueError(f"order {order_id!r} has two countries")
        order["items"].append({"product": product, "quantity": _csv_number(quantity)})
    return {order_id: quoter.quote(order) for order_id, order in orders.items()}
