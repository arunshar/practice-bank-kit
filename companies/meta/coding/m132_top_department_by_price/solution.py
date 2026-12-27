"""m132: Department with the highest average item price.

Averages are compared as the exact values of the decimal prices as written.
Only the returned number is rounded to a float.
"""

from __future__ import annotations

import math
import re
import sys
from collections.abc import Sequence
from fractions import Fraction

HEADER: tuple[str, str, str] = ("item", "department", "price")

# ASCII digits only, with an optional decimal part. No sign and no exponent.
_PRICE_TEXT = re.compile(r"[0-9]+(\.[0-9]+)?")
_COUNT_TEXT = re.compile(r"[0-9]+")
# A larger price would make float() fail when the average is returned.
_MAX_PRICE = sys.float_info.max


def _price_value(price: object) -> Fraction:
    """Check one numeric price and return the decimal value that it prints as."""
    # bool is a subclass of int, so it needs its own check.
    if isinstance(price, bool) or not isinstance(price, (int, float)):
        raise ValueError(f"price must be a number, got {price!r}")
    if isinstance(price, float) and not math.isfinite(price):
        raise ValueError(f"price must be finite, got {price!r}")
    if price < 0:
        raise ValueError(f"price must not be negative, got {price!r}")
    if isinstance(price, int):
        return Fraction(price)
    # repr gives the shortest decimal that reads back as the same float.
    # Fraction(0.1) alone would keep the binary rounding error.
    return Fraction(repr(float(price)))


class PriceBoard:
    """Items that arrive one at a time, queried for the top department."""

    def __init__(self) -> None:
        # department -> [sum of prices, item count]. A dict keeps the order in
        # which the departments first appeared.
        self._totals: dict[str, list] = {}

    def add(self, item: str, department: str, price: float) -> None:
        """Record one item. Raise ValueError when the price is not valid."""
        self._record(department, _price_value(price))

    def _record(self, department: str, value: Fraction) -> None:
        if value > _MAX_PRICE:
            raise ValueError("price is too large")
        entry = self._totals.setdefault(department, [Fraction(0), 0])
        entry[0] += value
        entry[1] += 1

    def averages(self) -> list[tuple[str, float]]:
        """Return (department, average) pairs in first-appearance order."""
        return [(name, float(total / count))
                for name, (total, count) in self._totals.items()]

    def best(self) -> tuple[str, float]:
        """Return (department, average) for the highest average price.

        A tie goes to the department that appeared first. Raise ValueError
        when no item has been added.
        """
        if not self._totals:
            raise ValueError("no items")
        # max returns the first of several equal maxima.
        name, (total, count) = max(
            self._totals.items(), key=lambda kv: kv[1][0] / kv[1][1])
        return name, float(total / count)


def _load(table: Sequence[Sequence[object]]) -> PriceBoard:
    """Check the header and every row, then collect the rows."""
    if not table or tuple(table[0]) != HEADER:
        raise ValueError("the first row must be the header")
    board = PriceBoard()
    for row in table[1:]:
        if len(row) != 3:
            raise ValueError(f"each row needs three fields, got {row!r}")
        board.add(*row)
    return board


def highest_average_department(
        table: Sequence[Sequence[object]]) -> tuple[str, float]:
    """Return (department, average price) for the highest average price.

    The first row of table is the header. A tie goes to the department whose
    first row comes earliest. Raise ValueError for invalid input.
    """
    return _load(table).best()


def department_averages(
        table: Sequence[Sequence[object]]) -> list[tuple[str, float]]:
    """Return every (department, average price), highest average first.

    Equal averages stay in first-appearance order.
    """
    totals = _load(table)._totals
    # sorted is stable, also with reverse=True, so ties keep their order.
    ranked = sorted(totals.items(), key=lambda kv: kv[1][0] / kv[1][1],
                    reverse=True)
    return [(name, float(total / count)) for name, (total, count) in ranked]


def solve_text(text: str) -> str:
    """Solve the text form and return the printed tuple.

    The first line is n. Each of the next n lines is "item department price".
    Blank lines at the end are ignored. Raise ValueError for invalid input.
    """
    lines = text.rstrip().split("\n")
    first = lines[0].strip()
    if not _COUNT_TEXT.fullmatch(first):
        raise ValueError(f"the first line must be a count, got {first!r}")
    if int(first) != len(lines) - 1:
        raise ValueError("the count does not match the number of item lines")
    board = PriceBoard()
    for line in lines[1:]:
        fields = line.split()
        if len(fields) != 3 or not _PRICE_TEXT.fullmatch(fields[2]):
            raise ValueError(f"bad item line: {line!r}")
        board._record(fields[1], Fraction(fields[2]))
    return repr(board.best())


# SQL form. The table is items(id, item, department, price_cents), where id
# records the input order and price_cents is an integer.
TOP_DEPARTMENT_SQL = """
SELECT department, SUM(price_cents) / (100.0 * COUNT(*)) AS average_price
FROM items
GROUP BY department
ORDER BY SUM(price_cents) * 1.0 / COUNT(*) DESC, MIN(id)
LIMIT 1
"""
