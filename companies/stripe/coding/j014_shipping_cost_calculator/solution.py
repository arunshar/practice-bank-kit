"""Shipping cost calculator: one function for three price shapes, plus variants."""

from __future__ import annotations

import csv
import io
import math
from bisect import bisect_right
from typing import Iterable, NamedTuple

RATE_HEADER = ["country", "product", "minQuantity", "maxQuantity", "type", "cost"]
ORDER_HEADER = ["order_id", "country", "product", "quantity"]

_INCREMENTAL = "incremental"
_FIXED = "fixed"


class _Tier(NamedTuple):
    """One checked tier. It covers units first to last, and last is None when it is open."""

    first: int
    last: int | None
    kind: str
    cost: int


# ---------- shared checks ----------

def _whole(value: object, what: str) -> int:
    """Return value when it is an int of zero or more. A bool is refused."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{what} must be a whole number >= 0: {value!r}")
    return value


def _quantities(order: dict) -> dict[str, int]:
    """Add up the units of each product, so split lines share their tiers."""
    totals: dict[str, int] = {}
    for item in order["items"]:
        quantity = _whole(item["quantity"], "quantity")
        product = item["product"]
        totals[product] = totals.get(product, 0) + quantity
    return totals


def _entries_by_product(entries: Iterable[dict]) -> dict[str, dict]:
    """Index the entries of one country, and refuse a product that is listed twice."""
    found: dict[str, dict] = {}
    for entry in entries:
        if entry["product"] in found:
            raise ValueError(f"product {entry['product']!r} is listed twice")
        found[entry["product"]] = entry
    return found


def _lookup(table: dict, name: str, what: str):
    if name not in table:
        raise ValueError(f"no shipping cost for {what} {name!r}")
    return table[name]


def _read_tiers(entry: dict, exclusive: bool = False) -> list[_Tier]:
    """Return the checked tiers of one product entry, lowest units first.

    With exclusive=True, maxQuantity is the first unit that the tier does not cover.
    """
    if ("cost" in entry) == ("costs" in entry):
        raise ValueError("a product entry needs either cost or costs")
    if "cost" in entry:
        return [_Tier(1, None, _INCREMENTAL, _whole(entry["cost"], "cost"))]

    rows = []
    for tier in entry["costs"]:
        low = _whole(tier["minQuantity"], "minQuantity")
        high = tier["maxQuantity"]
        if high is not None:
            high = _whole(high, "maxQuantity") - int(exclusive)
        kind = tier.get("type", _INCREMENTAL)
        if kind not in (_INCREMENTAL, _FIXED):
            raise ValueError(f"unknown tier type {kind!r}")
        rows.append((low, high, kind, _whole(tier["cost"], "cost")))
    if not rows:
        raise ValueError("a product needs at least one tier")
    rows.sort(key=lambda row: (row[0], math.inf if row[1] is None else row[1]))

    tiers: list[_Tier] = []
    end: int | None = 0  # the last unit covered so far
    for low, high, kind, cost in rows:
        if end is None:
            raise ValueError("no tier may follow an open tier")
        # A tier may repeat the end before it (0-2, 2-5) or start one later (0-2, 3-5).
        # An exclusive end leaves only the second choice after the first tier.
        starts = (end + 1,) if exclusive and tiers else (end, end + 1)
        if low not in starts:
            raise ValueError("tiers must not leave a gap or overlap")
        if high is not None and high <= end:
            raise ValueError("every tier must cover at least one unit")
        tiers.append(_Tier(end + 1, high, kind, cost))
        end = high
    return tiers


def _check_covered(quantity: int, tiers: list[_Tier]) -> None:
    last = tiers[-1].last
    if last is not None and quantity > last:
        raise ValueError(f"quantity {quantity} is above the last tier")


def _tier_charge(tier: _Tier, units: int) -> int:
    """Cost that one tier adds when `units` units (at least 1) are in it."""
    return tier.cost if tier.kind == _FIXED else units * tier.cost


def _graduated_cost(quantity: int, tiers: list[_Tier]) -> int:
    """Charge each tier for the units that fall inside it."""
    _check_covered(quantity, tiers)
    total = 0
    for tier in tiers:
        if quantity < tier.first:
            break  # no unit reaches this tier or any later one
        top = quantity if tier.last is None else min(quantity, tier.last)
        total += _tier_charge(tier, top - tier.first + 1)
    return total


def _order_cost(order: dict, shipping_cost: dict, exclusive: bool) -> int:
    entries = _entries_by_product(_lookup(shipping_cost, order["country"], "country"))
    return sum(
        _graduated_cost(quantity, _read_tiers(_lookup(entries, product, "product"), exclusive))
        for product, quantity in _quantities(order).items()
    )


# ---------- the problem ----------

def calculate_shipping_cost(order: dict, shipping_cost: dict) -> int:
    """Return the total shipping cost of the order, for all three steps.

    A product entry holds either one unit price in `cost` or a list of tiers in
    `costs`. maxQuantity is the last unit that a tier covers. A tier without a
    type is incremental. Raise ValueError for a broken rule or a missing price.
    """
    return _order_cost(order, shipping_cost, exclusive=False)


# ---------- variants ----------

def exclusive_shipping_cost(order: dict, shipping_cost: dict) -> int:
    """Return the total price when maxQuantity is the first unit that a tier does not cover.

    Units still count from 1. Raise ValueError as calculate_shipping_cost does.
    """
    return _order_cost(order, shipping_cost, exclusive=True)


def volume_shipping_cost(order: dict, shipping_cost: dict) -> int:
    """Return the total price when a product's total quantity picks one tier.

    An incremental tier charges its cost for every unit of the product. A fixed
    tier charges its cost once. A total of zero costs 0. Raise ValueError as
    calculate_shipping_cost does.
    """
    entries = _entries_by_product(_lookup(shipping_cost, order["country"], "country"))
    total = 0
    for product, quantity in _quantities(order).items():
        tiers = _read_tiers(_lookup(entries, product, "product"))
        _check_covered(quantity, tiers)
        if quantity == 0:
            continue
        chosen = next(t for t in tiers if t.last is None or quantity <= t.last)
        total += _tier_charge(chosen, quantity)
    return total


class ShippingQuoter:
    """Prices many orders against one set of shipping costs."""

    def __init__(self, shipping_cost: dict) -> None:
        """Take the shipping costs and raise ValueError when any entry is bad."""
        # For each product keep the sorted tiers, their first units, and the
        # full cost of all the tiers below each one.
        self._tables: dict[str, dict[str, tuple]] = {}
        for country, entries in shipping_cost.items():
            table = self._tables[country] = {}
            for product, entry in _entries_by_product(entries).items():
                tiers = _read_tiers(entry)
                below = [0]
                for tier in tiers[:-1]:
                    below.append(below[-1] + _tier_charge(tier, tier.last - tier.first + 1))
                table[product] = (tiers, [tier.first for tier in tiers], below)

    def quote(self, order: dict) -> int:
        """Return the same total as calculate_shipping_cost.

        Raise ValueError for an unknown name, a bad quantity, or a quantity
        above the last tier.
        """
        table = _lookup(self._tables, order["country"], "country")
        total = 0
        for product, quantity in _quantities(order).items():
            tiers, firsts, below = _lookup(table, product, "product")
            _check_covered(quantity, tiers)
            if quantity == 0:
                continue
            index = bisect_right(firsts, quantity) - 1
            units = quantity - firsts[index] + 1
            total += below[index] + _tier_charge(tiers[index], units)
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


def parse_shipping_cost_csv(text: str) -> dict:
    """Return the Step 3 shipping_cost dictionary that the CSV text describes.

    An empty maxQuantity gives None, and an empty type gives "incremental". Raise
    ValueError for a bad header, a bad row or a bad tier list.
    """
    grouped: dict[str, dict[str, list[dict]]] = {}
    for country, product, low, high, kind, cost in _csv_rows(text, RATE_HEADER):
        if not country or not product:
            raise ValueError("country and product must not be empty")
        grouped.setdefault(country, {}).setdefault(product, []).append({
            "type": kind or _INCREMENTAL,
            "minQuantity": _csv_number(low),
            "maxQuantity": _csv_number(high) if high else None,
            "cost": _csv_number(cost),
        })
    result: dict[str, list[dict]] = {}
    for country, products in grouped.items():
        result[country] = []
        for product, costs in products.items():
            _read_tiers({"product": product, "costs": costs})  # raises for a bad list
            # Two tiers may share a minQuantity (1-1 and 1-3), so maxQuantity breaks the tie.
            costs.sort(key=lambda t: (t["minQuantity"], t["maxQuantity"] is None, t["maxQuantity"] or 0))
            result[country].append({"product": product, "costs": costs})
    return result


def quote_orders_csv(rates_text: str, orders_text: str) -> dict[str, int]:
    """Return the cost of each order ID, in order of first appearance.

    Raise ValueError for bad CSV text, for an order ID with two countries, or
    for an order that the rates cannot price.
    """
    quoter = ShippingQuoter(parse_shipping_cost_csv(rates_text))
    orders: dict[str, dict] = {}
    for order_id, country, product, quantity in _csv_rows(orders_text, ORDER_HEADER):
        if not order_id:
            raise ValueError("order_id must not be empty")
        order = orders.setdefault(order_id, {"country": country, "items": []})
        if order["country"] != country:
            raise ValueError(f"order {order_id!r} has two countries")
        order["items"].append({"product": product, "quantity": _csv_number(quantity)})
    return {order_id: quoter.quote(order) for order_id, order in orders.items()}


def nested_shipping_cost(order: dict, rates: dict) -> int:
    """Return the total price when rates[country][product] is a unit price or a tier list.

    A tier has the keys min, max, cost and an optional type. Raise ValueError as
    calculate_shipping_cost does.
    """
    country = order["country"]
    entries = []
    for product, rate in _lookup(rates, country, "country").items():
        if isinstance(rate, list):
            costs = [{"type": tier.get("type", _INCREMENTAL), "minQuantity": tier["min"],
                      "maxQuantity": tier["max"], "cost": tier["cost"]} for tier in rate]
            entries.append({"product": product, "costs": costs})
        else:
            entries.append({"product": product, "cost": rate})
    return calculate_shipping_cost(order, {country: entries})
