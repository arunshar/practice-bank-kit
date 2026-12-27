"""Weighted random selection.

WeightedPicker uses prefix sums and binary search. FastWeightedPicker uses an
integer alias table for constant-time draws. CityPicker and run_city_draws
apply the same idea to cities weighted by population.
"""

from __future__ import annotations

import random
import re
from bisect import bisect_right
from itertools import accumulate
from typing import Optional, Sequence

_FIELD = re.compile(r"[^ \t\r\f\v]+")


def _validate_weights(weights: Sequence[int]) -> list[int]:
    """Copy the weights and make sure that they are positive integers."""
    result = list(weights)
    if not result:
        raise ValueError("weights must not be empty")
    for value in result:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"weight is not an integer: {value!r}")
        if value <= 0:
            raise ValueError(f"weight is not positive: {value!r}")
    return result


def _validate_ticket(ticket: int, count: int) -> None:
    """Reject tickets that are not integers or that fall outside the range."""
    if isinstance(ticket, bool) or not isinstance(ticket, int):
        raise ValueError(f"ticket is not an integer: {ticket!r}")
    if ticket < 0 or ticket > count:
        raise ValueError(f"ticket out of range: {ticket}")


def _parse_int(token: str) -> int:
    """Parse a non-negative integer made of ASCII digits."""
    if not (token.isascii() and token.isdigit()):
        raise ValueError(f"expected a non-negative integer, got {token!r}")
    return int(token)


class WeightedPicker:
    """Picks index i with probability weights[i] / sum(weights)."""

    def __init__(
        self, weights: Sequence[int], rng: Optional[random.Random] = None
    ) -> None:
        self._prefix = list(accumulate(_validate_weights(weights)))
        self._rng = rng if rng is not None else random.Random()

    @property
    def total(self) -> int:
        """The sum of all weights."""
        return self._prefix[-1]

    def index_for_ticket(self, ticket: int) -> int:
        """Return the index that owns the given ticket."""
        _validate_ticket(ticket, self.total)
        return bisect_right(self._prefix, ticket)

    def pick_index(self) -> int:
        """Return one random index in O(log n) time."""
        return self.index_for_ticket(self._rng.randrange(self.total))


class FastWeightedPicker:
    """Same distribution as WeightedPicker, with O(1) draws.

    The constructor builds an alias table in O(n) time. Every bucket has the
    same capacity and holds its own index plus at most one alias.
    """

    def __init__(
        self, weights: Sequence[int], rng: Optional[random.Random] = None
    ) -> None:
        values = _validate_weights(weights)
        n = len(values)
        capacity = sum(values)
        scaled = [value * n for value in values]

        self._capacity = capacity
        self._threshold = [capacity] * n
        self._alias = list(range(n))
        self._rng = rng if rng is not None else random.Random()

        small = [i for i, mass in enumerate(scaled) if mass < capacity]
        large = [i for i, mass in enumerate(scaled) if mass >= capacity]
        while small:
            receiver = small.pop()
            donor = large[-1]
            self._threshold[receiver] = scaled[receiver]
            self._alias[receiver] = donor
            scaled[donor] -= capacity - scaled[receiver]
            if scaled[donor] <= 0:
                large.pop()

    @property
    def ticket_count(self) -> int:
        """The number of equally likely tickets."""
        return self._capacity * len(self._threshold)

    def index_for_ticket(self, ticket: int) -> int:
        """Return the index that owns the given ticket."""
        _validate_ticket(ticket, self.ticket_count)
        bucket, offset = divmod(ticket, self._capacity)
        if offset < self._threshold[bucket]:
            return bucket
        return self._alias[bucket]

    def pick_index(self) -> int:
        """Return one random index in O(1) time."""
        return self.index_for_ticket(self._rng.randrange(self.ticket_count))


class CityPicker:
    """Picks a city with probability proportional to its population."""

    def __init__(
        self,
        cities: Sequence[str],
        populations: Sequence[int],
        rng: Optional[random.Random] = None,
    ) -> None:
        if len(cities) != len(populations):
            raise ValueError("cities and populations must have the same length")
        self._cities = list(cities)
        self._picker = WeightedPicker(populations, rng)

    @property
    def total(self) -> int:
        """The sum of all populations."""
        return self._picker.total

    def city_for_ticket(self, ticket: int) -> str:
        """Return the city that owns the given ticket."""
        return self._cities[self._picker.index_for_ticket(ticket)]

    def pick_city(self) -> str:
        """Return one random city, with replacement."""
        return self._cities[self._picker.pick_index()]


def run_city_draws(text: str) -> str:
    """Read cities and tickets from text and return one city per line."""
    rows = [_FIELD.findall(line) for line in text.split("\n")]
    while rows and not rows[-1]:
        rows.pop()
    if not rows or len(rows[0]) != 1:
        raise ValueError("the first line must contain n")
    n = _parse_int(rows[0][0])
    if len(rows) < n + 2:
        raise ValueError("the input is too short")

    cities: list[str] = []
    populations: list[int] = []
    for row in rows[1 : n + 1]:
        if len(row) != 2:
            raise ValueError("a city line must contain a name and a population")
        cities.append(row[0])
        populations.append(_parse_int(row[1]))
    picker = CityPicker(cities, populations)

    if len(rows[n + 1]) != 1:
        raise ValueError("the line after the cities must contain q")
    q = _parse_int(rows[n + 1][0])
    if q == 0:
        return ""
    if len(rows) != n + 3:
        raise ValueError("expected exactly one line of tickets")
    tickets = rows[n + 2]
    if len(tickets) != q:
        raise ValueError(f"expected {q} tickets, got {len(tickets)}")
    return "".join(
        f"{picker.city_for_ticket(_parse_int(token))}\n" for token in tickets
    )
