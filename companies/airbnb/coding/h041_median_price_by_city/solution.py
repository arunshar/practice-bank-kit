"""h041: Median listing price per city."""

from __future__ import annotations

import random
import sqlite3
from collections import defaultdict
from typing import Iterable, Mapping, Sequence, Union

Median = Union[int, float]

MAX_RECORDS = 200_000
MAX_PRICE = 10**9

_ASCII_DIGITS = frozenset("0123456789")

# A city with c rows has its middle rows at positions (c + 1) / 2 and
# (c + 2) / 2 with integer division. They are the same row when c is odd.
_MEDIAN_QUERY = """
WITH ranked AS (
    SELECT city,
           price,
           ROW_NUMBER() OVER (PARTITION BY city ORDER BY price) AS position,
           COUNT(*) OVER (PARTITION BY city) AS total
    FROM listings
)
SELECT city, AVG(price) AS median_price
FROM ranked
WHERE position IN ((total + 1) / 2, (total + 2) / 2)
GROUP BY city
ORDER BY city
"""


def _check_record(city: object, price: object) -> None:
    if not isinstance(city, str) or city.split() != [city]:
        raise ValueError(f"city must be a non-empty name without spaces: {city!r}")
    # bool is a subclass of int, so it needs its own test.
    if isinstance(price, bool) or not isinstance(price, int):
        raise ValueError(f"price must be an integer: {price!r}")
    if not 1 <= price <= MAX_PRICE:
        raise ValueError(f"price is out of range: {price!r}")


def _group(records: Iterable[tuple[str, int]]) -> dict[str, list[int]]:
    prices_by_city: dict[str, list[int]] = defaultdict(list)
    for city, price in records:
        _check_record(city, price)
        prices_by_city[city].append(price)
    return prices_by_city


def _average(low: int, high: int) -> Median:
    """Average two integers, and keep a whole result as an int."""
    total = low + high
    return total // 2 if total % 2 == 0 else total / 2


def median_by_city(records: Iterable[tuple[str, int]]) -> list[tuple[str, Median]]:
    """Return (city, median price) pairs in lexicographic city order.

    A whole median is an int, and any other median is a float.
    Raise ValueError for a bad city or price.
    """
    prices_by_city = _group(records)
    result: list[tuple[str, Median]] = []
    for city in sorted(prices_by_city):
        prices = sorted(prices_by_city[city])
        count = len(prices)
        # For an odd count both indices name the same element.
        result.append((city, _average(prices[(count - 1) // 2], prices[count // 2])))
    return result


def _parse_number(token: str) -> int:
    # int() would also accept "+5", "1_000" and non-ASCII digits.
    if not token or not _ASCII_DIGITS.issuperset(token):
        raise ValueError(f"expected a plain number: {token!r}")
    return int(token)


def solve(text: str) -> str:
    """Read the input text and return one 'city median' line per city.

    Raise ValueError when the text breaks the input format or a limit.
    """
    lines = text.rstrip().split("\n")
    expected = _parse_number(lines[0].strip())
    if not 1 <= expected <= MAX_RECORDS:
        raise ValueError(f"n is out of range: {expected}")
    if len(lines) - 1 != expected:
        raise ValueError(f"expected {expected} records, found {len(lines) - 1}")

    records: list[tuple[str, int]] = []
    for line in lines[1:]:
        fields = line.split()
        if len(fields) != 2:
            raise ValueError(f"expected 'city price': {line!r}")
        records.append((fields[0], _parse_number(fields[1])))
    return "\n".join(f"{city} {median}" for city, median in median_by_city(records))


def median_from_rows(rows: Iterable[Mapping[str, object]]) -> list[tuple[str, Median]]:
    """Return the median_by_city result for rows with keys 'city' and 'price'.

    Raise ValueError when a row lacks a key or holds a bad value.
    """
    records = []
    for row in rows:
        if "city" not in row or "price" not in row:
            raise ValueError(f"row needs 'city' and 'price': {row!r}")
        records.append((row["city"], row["price"]))
    return median_by_city(records)  # type: ignore[arg-type]


def median_from_price_lists(
    prices_by_city: Mapping[str, Sequence[int]],
) -> list[tuple[str, Median]]:
    """Return the median_by_city result for a mapping of city to its prices.

    Raise ValueError for a bad value or for a city with no prices.
    """
    for city, prices in prices_by_city.items():
        if len(prices) == 0:
            raise ValueError(f"city has no prices: {city!r}")
    return median_by_city(
        (city, price) for city, prices in prices_by_city.items() for price in prices
    )


def median_by_city_sql(connection: sqlite3.Connection) -> list[tuple[str, Median]]:
    """Return (city, median price) pairs from the table listings(city, price).

    The order and the number types match median_by_city.
    """
    # AVG gives a float in SQLite, so a whole value goes back to int here.
    return [
        (city, int(value) if value == int(value) else value)
        for city, value in connection.execute(_MEDIAN_QUERY)
    ]


def _kth_smallest(values: list[int], k: int, rng: random.Random) -> int:
    """Quickselect with a three-way split. k counts from 0."""
    while True:
        pivot = rng.choice(values)
        smaller = [value for value in values if value < pivot]
        if k < len(smaller):
            values = smaller
            continue
        k -= len(smaller)
        equal = values.count(pivot)
        if k < equal:
            return pivot
        k -= equal
        values = [value for value in values if value > pivot]


def median_by_city_without_sorting_prices(
    records: Iterable[tuple[str, int]],
) -> list[tuple[str, Median]]:
    """Return the median_by_city result without sorting the prices of a city.

    City names may still be sorted for the output order.
    """
    rng = random.Random(41)  # The seed changes only the running time.
    prices_by_city = _group(records)
    result: list[tuple[str, Median]] = []
    for city in sorted(prices_by_city):
        prices = prices_by_city[city]
        count = len(prices)
        high = _kth_smallest(prices, count // 2, rng)
        low = high if count % 2 else _kth_smallest(prices, count // 2 - 1, rng)
        result.append((city, _average(low, high)))
    return result


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
