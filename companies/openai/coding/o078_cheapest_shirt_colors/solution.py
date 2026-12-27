"""o078: cheapest daily shirt colors with no color on two days in a row."""

import json
import sys
from collections.abc import Sequence

COLORS = "bgr"


def _check_price(price: int) -> None:
    if not isinstance(price, int) or isinstance(price, bool) or price <= 0:
        raise ValueError(f"price must be a positive integer, got {price!r}")


def _days(
    blue_costs: Sequence[int],
    green_costs: Sequence[int],
    red_costs: Sequence[int],
) -> list[tuple[int, int, int]]:
    """Check the three arrays and return one (blue, green, red) row per day."""
    if not len(blue_costs) == len(green_costs) == len(red_costs):
        raise ValueError("the three price arrays must have the same length")
    if not blue_costs:
        raise ValueError("at least one day is required")
    rows = list(zip(blue_costs, green_costs, red_costs))
    for row in rows:
        for price in row:
            _check_price(price)
    return rows


def lowest_cost(
    blue_costs: Sequence[int],
    green_costs: Sequence[int],
    red_costs: Sequence[int],
) -> list[str]:
    """Return one color per day ('b', 'g' or 'r') with the smallest total price.

    No color appears on two days in a row. Among equal totals, return the
    sequence that comes first in dictionary order.
    """
    rows = _days(blue_costs, green_costs, red_costs)
    n = len(rows)
    # ahead[c] is the cheapest price of days i..n-1 when day i has color c.
    ahead = list(rows[-1])
    # follow[i][c] is the best color for day i+1 when day i has color c.
    follow: list[tuple[int, ...]] = [()] * (n - 1)
    for i in range(n - 2, -1, -1):
        # min keeps the first of equal values, so ties go to the lower color.
        choice = tuple(
            min((d for d in range(3) if d != c), key=ahead.__getitem__)
            for c in range(3)
        )
        follow[i] = choice
        ahead = [rows[i][c] + ahead[choice[c]] for c in range(3)]

    color = min(range(3), key=ahead.__getitem__)
    path = [COLORS[color]]
    for choice in follow:
        color = choice[color]
        path.append(COLORS[color])
    return path


def lowest_total(
    blue_costs: Sequence[int],
    green_costs: Sequence[int],
    red_costs: Sequence[int],
) -> int:
    """Return the smallest total price with no color on two days in a row."""
    rows = _days(blue_costs, green_costs, red_costs)
    blue, green, red = rows[0]
    for day in range(1, len(rows)):
        b, g, r = rows[day]
        blue, green, red = (
            b + min(green, red),
            g + min(blue, red),
            r + min(blue, green),
        )
    return min(blue, green, red)


def lowest_cost_colors(prices: Sequence[Sequence[int]]) -> list[int]:
    """Return one color index per day with the smallest total price.

    prices[day][color] is a price. No index appears on two days in a row.
    Among equal totals, return the sequence that comes first in dictionary
    order. Raise ValueError when no valid sequence exists.
    """
    if not prices:
        raise ValueError("at least one day is required")
    k = len(prices[0])
    if k == 0:
        raise ValueError("at least one color is required")
    for row in prices:
        if len(row) != k:
            raise ValueError("every day needs the same number of colors")
        for price in row:
            _check_price(price)
    n = len(prices)
    if k == 1:
        if n > 1:
            raise ValueError("one color cannot cover two days in a row")
        return [0]

    ahead = list(prices[-1])
    # top[i] holds the best and second best colors of day i, for i >= 1.
    top: list[tuple[int, int]] = [(0, 0)] * n
    for i in range(n - 1, 0, -1):
        first = min(range(k), key=ahead.__getitem__)
        second = min((c for c in range(k) if c != first), key=ahead.__getitem__)
        top[i] = (first, second)
        ahead = [
            prices[i - 1][c] + ahead[second if c == first else first]
            for c in range(k)
        ]

    color = min(range(k), key=ahead.__getitem__)
    path = [color]
    for i in range(1, n):
        first, second = top[i]
        color = second if color == first else first
        path.append(color)
    return path


def run_json(text: str) -> str:
    """Take the input JSON object as text and return the color array as JSON."""
    data = json.loads(text)
    keys = ("blue_costs", "green_costs", "red_costs")
    if not isinstance(data, dict) or not all(
        isinstance(data.get(key), list) for key in keys
    ):
        raise ValueError("the input must be an object with three price arrays")
    path = lowest_cost(*(data[key] for key in keys))
    return json.dumps(path, separators=(",", ":"))


if __name__ == "__main__":
    print(run_json(sys.stdin.read()))
