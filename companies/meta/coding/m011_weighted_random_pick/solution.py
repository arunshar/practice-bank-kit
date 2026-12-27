"""m011: pick a random index in proportion to its weight."""

from __future__ import annotations

import random
import re
from bisect import bisect_right
from itertools import accumulate
from typing import Optional, Sequence

# Only ASCII blanks separate fields, so a name may hold other Unicode spaces.
_FIELD = re.compile(r"[^ \t\r\f\v]+")


def _checked_weights(weights: Sequence[int]) -> list[int]:
    """Return a private copy of the weights, or raise ValueError."""
    copied = list(weights)
    if not copied:
        raise ValueError("at least one weight is required")
    for weight in copied:
        # bool is a subclass of int, so it needs its own check.
        if isinstance(weight, bool) or not isinstance(weight, int):
            raise ValueError(f"weight must be an integer: {weight!r}")
        if weight <= 0:
            raise ValueError(f"weight must be positive: {weight!r}")
    return copied


def _check_ticket(ticket: int, limit: int) -> None:
    """Raise ValueError unless ticket is an integer in [0, limit)."""
    if isinstance(ticket, bool) or not isinstance(ticket, int):
        raise ValueError(f"ticket must be an integer: {ticket!r}")
    if not 0 <= ticket < limit:
        raise ValueError(f"ticket {ticket} is outside [0, {limit})")


def _parse_count(token: str) -> int:
    """Read a non-negative integer written with the ten ASCII digits only."""
    if not token or any(ch not in "0123456789" for ch in token):
        raise ValueError(f"not a non-negative integer: {token!r}")
    return int(token)


class WeightedPicker:
    """Draws index i with probability weights[i] / sum(weights).

    Raise ValueError if weights is empty or holds anything but positive
    integers. Later changes to the caller's list have no effect.
    """

    def __init__(
        self, weights: Sequence[int], rng: Optional[random.Random] = None
    ) -> None:
        """Store the weights. Use rng for randomness, or a new generator."""
        # _ends[i] is the exclusive right end of the interval that i owns.
        self._ends = list(accumulate(_checked_weights(weights)))
        self._rng = rng if rng is not None else random.Random()

    @property
    def total(self) -> int:
        """Return the sum of the weights."""
        return self._ends[-1]

    def index_for_ticket(self, ticket: int) -> int:
        """Return the index whose interval contains ticket.

        Index 0 owns the first weights[0] integers from 0, index 1 owns the
        next weights[1] integers, and so on. Raise ValueError unless ticket is
        an integer with 0 <= ticket < total.
        """
        _check_ticket(ticket, self.total)
        # The owner is the first interval whose exclusive end is > ticket.
        return bisect_right(self._ends, ticket)

    def pick_index(self) -> int:
        """Return one random index. Draws are independent of each other."""
        return self.index_for_ticket(self._rng.randrange(self.total))


class FastWeightedPicker:
    """Same distribution as WeightedPicker, meant for millions of draws.

    Raise ValueError if weights is empty or holds anything but positive
    integers. Later changes to the caller's list have no effect.
    """

    def __init__(
        self, weights: Sequence[int], rng: Optional[random.Random] = None
    ) -> None:
        """Store the weights. Use rng for randomness, or a new generator."""
        # Walker's alias method with Vose's two-stack build, all in integers.
        # Scaling each weight by n makes the average bucket exactly `total`,
        # so there is no floating-point drift.
        copied = _checked_weights(weights)
        n = len(copied)
        capacity = sum(copied)
        mass = [weight * n for weight in copied]

        self._capacity = capacity
        self._keep = [capacity] * n  # offsets below this stay in the bucket
        self._alias = list(range(n))  # the other offsets go to this index
        self._rng = rng if rng is not None else random.Random()

        small = [i for i in range(n) if mass[i] < capacity]
        large = [i for i in range(n) if mass[i] >= capacity]
        while small:
            poor = small.pop()
            # The open buckets average exactly `capacity`, so a bucket below
            # it implies that another one is above it, and large is not empty.
            rich = large.pop()
            self._keep[poor] = mass[poor]
            self._alias[poor] = rich
            mass[rich] -= capacity - mass[poor]
            (small if mass[rich] < capacity else large).append(rich)
        # Every bucket left in large holds exactly `capacity` of its own mass.

    @property
    def ticket_count(self) -> int:
        """Return how many equally likely tickets this picker uses.

        It is a positive integer, and every index i owns exactly
        ticket_count * weights[i] / sum(weights) of the tickets.
        """
        return self._capacity * len(self._keep)

    def index_for_ticket(self, ticket: int) -> int:
        """Return the index that owns ticket.

        The tickets of one index need not be next to each other. Raise
        ValueError unless ticket is an integer with 0 <= ticket < ticket_count.
        """
        _check_ticket(ticket, self.ticket_count)
        bucket, offset = divmod(ticket, self._capacity)
        return bucket if offset < self._keep[bucket] else self._alias[bucket]

    def pick_index(self) -> int:
        """Return one random index. Draws are independent of each other."""
        return self.index_for_ticket(self._rng.randrange(self.ticket_count))


class CityPicker:
    """Draws a city with probability proportional to its population.

    Raise ValueError if the two sequences differ in length, are empty, or if a
    population is not a positive integer. A repeated name is a separate entry.
    """

    def __init__(
        self,
        cities: Sequence[str],
        populations: Sequence[int],
        rng: Optional[random.Random] = None,
    ) -> None:
        """Store the cities. Use rng for randomness, or a new generator."""
        self._cities = list(cities)
        if len(self._cities) != len(populations):
            raise ValueError("cities and populations must have equal length")
        self._picker = WeightedPicker(populations, rng)

    @property
    def total(self) -> int:
        """Return the sum of the populations."""
        return self._picker.total

    def city_for_ticket(self, ticket: int) -> str:
        """Return the city whose interval contains ticket.

        Intervals follow the input order and start at 0. Raise ValueError
        unless ticket is an integer with 0 <= ticket < total.
        """
        return self._cities[self._picker.index_for_ticket(ticket)]

    def pick_city(self) -> str:
        """Return one random city. Draws are independent of each other."""
        return self._cities[self._picker.pick_index()]


def run_city_draws(text: str) -> str:
    """Answer a whole text input and return the text output.

    The input holds n, then n lines "city population", then q, then one line
    with q tickets. Return one city per ticket, each followed by a newline.
    When q is 0 the ticket line may be missing, and the result is "". Raise
    ValueError when the input does not follow this format.
    """
    rows = [_FIELD.findall(line) for line in text.split("\n")]
    while rows and not rows[-1]:
        rows.pop()
    if not rows or len(rows[0]) != 1:
        raise ValueError("the first line must hold n")
    n = _parse_count(rows[0][0])
    if len(rows) < n + 2:
        raise ValueError("the input ends too early")

    cities: list[str] = []
    populations: list[int] = []
    for row in rows[1 : n + 1]:
        if len(row) != 2:
            raise ValueError("each city line must hold a name and a population")
        cities.append(row[0])
        populations.append(_parse_count(row[1]))
    picker = CityPicker(cities, populations)

    if len(rows[n + 1]) != 1:
        raise ValueError("the line after the cities must hold q")
    q = _parse_count(rows[n + 1][0])
    if len(rows) > n + 3:
        raise ValueError("unexpected lines after the tickets")
    tickets = rows[n + 2] if len(rows) == n + 3 else []
    if len(tickets) != q:
        raise ValueError(f"expected {q} tickets, found {len(tickets)}")
    return "".join(
        picker.city_for_ticket(_parse_count(token)) + "\n" for token in tickets
    )
