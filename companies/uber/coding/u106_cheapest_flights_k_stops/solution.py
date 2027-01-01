"""u106: cheapest trips under a stop limit, with four variants."""

from __future__ import annotations

import heapq
from typing import Iterable, Optional

Flight = tuple[int, int, int]  # (origin, destination, price)

# This marks a city that is not reached. Code never adds a price to it, because
# Python cannot add a very large integer to a float.
_INF = float("inf")


def _require_int(value: object, name: str, low: int) -> None:
    """Raise ValueError unless value is an integer (not a bool) of at least low."""
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise ValueError(f"{name} must be an integer of at least {low}")


def _require_city(value: object, name: str, n: int) -> None:
    """Raise ValueError unless value is a city label from 0 to n - 1."""
    _require_int(value, name, 0)
    if value >= n:  # type: ignore[operator]
        raise ValueError(f"{name} must be below {n}")


def _check_trip(n: int, src: int, dst: int, k: int) -> None:
    _require_int(n, "n", 1)
    _require_city(src, "src", n)
    _require_city(dst, "dst", n)
    _require_int(k, "stop limit", 0)


def _check_flight(n: int, flight: object) -> Flight:
    if not isinstance(flight, (tuple, list)) or len(flight) != 3:
        raise ValueError("a flight must be (origin, destination, price)")
    origin, destination, price = flight
    _require_city(origin, "origin", n)
    _require_city(destination, "destination", n)
    _require_int(price, "price", 0)
    return origin, destination, price


def _check_flights(n: int, flights: Iterable[Flight]) -> list[Flight]:
    return [_check_flight(n, flight) for flight in flights]


def find_cheapest_price(
    n: int, flights: Iterable[Flight], src: int, dst: int, k: int
) -> int:
    """Return the lowest price from src to dst with at most k stops.

    A stop is a touchdown between src and dst. Return -1 when no trip fits,
    and 0 when src equals dst. Raise ValueError for invalid input.
    """
    _check_trip(n, src, dst, k)
    checked = _check_flights(n, flights)

    # best[c] is the lowest price to reach c with at most r flights,
    # where r is the number of finished rounds.
    best = [_INF] * n
    best[src] = 0
    # Prices are not negative, so a cheapest trip never needs a repeated city.
    # It therefore uses at most n - 1 flights.
    for _ in range(min(k + 1, n - 1)):
        # Read the old row and write a new one, so that a round adds
        # at most one flight to any trip.
        updated = best[:]
        for origin, destination, price in checked:
            if best[origin] == _INF:
                continue
            candidate = best[origin] + price
            if candidate < updated[destination]:
                updated[destination] = candidate
        if updated == best:
            break  # no city improved, so later rounds cannot improve one
        best = updated
    return -1 if best[dst] == _INF else int(best[dst])


def find_cheapest_price_repaired(
    n: int, flights: Iterable[Flight], src: int, dst: int, k: int
) -> int:
    """Return the same answer as find_cheapest_price for every valid input.

    Return -1 when no trip fits, and 0 when src equals dst. Raise ValueError for
    invalid input.
    """
    _check_trip(n, src, dst, k)
    outgoing: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for origin, destination, price in _check_flights(n, flights):
        outgoing[origin].append((destination, price))

    limit = min(k + 1, n - 1)  # a cheapest trip needs no repeated city
    # fewest[c] is the smallest number of flights among the arrivals at c that
    # were already handled. Those arrivals were not more expensive, so a new one
    # can help only if it used fewer flights. The first value also enforces the limit.
    fewest = [limit + 1] * n
    heap = [(0, 0, src)]  # (price, flights used, city)
    while heap:
        price, used, city = heapq.heappop(heap)
        if city == dst:
            return price
        if used >= fewest[city]:
            continue
        fewest[city] = used
        for next_city, fare in outgoing[city]:
            if used + 1 < fewest[next_city]:
                heapq.heappush(heap, (price + fare, used + 1, next_city))
    return -1


def find_cheapest_route(
    n: int, flights: Iterable[Flight], src: int, dst: int, k: int
) -> Optional[tuple[int, list[int]]]:
    """Return (price, cities) for a lowest-price trip with at most k stops.

    cities starts with src and ends with dst. Among the lowest-price trips, use the
    fewest flights, and then the smallest list of cities in dictionary order.
    Return None when no trip fits, and (0, [src]) when src equals dst.
    Raise ValueError for invalid input.
    """
    _check_trip(n, src, dst, k)
    checked = _check_flights(n, flights)

    # to_dst[r][c] is the lowest price from c to dst with exactly r flights.
    # Working back from dst lets the walk below pick the smallest next city.
    first_row = [_INF] * n
    first_row[dst] = 0
    to_dst = [first_row]
    for _ in range(min(k + 1, n - 1)):
        previous = to_dst[-1]
        row = [_INF] * n
        for origin, destination, price in checked:
            if previous[destination] != _INF:
                row[origin] = min(row[origin], price + previous[destination])
        to_dst.append(row)

    price_left = min(row[src] for row in to_dst)
    if price_left == _INF:
        return None
    total = int(price_left)
    flights_left = next(r for r, row in enumerate(to_dst) if row[src] == price_left)

    outgoing: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for origin, destination, price in checked:
        outgoing[origin].append((destination, price))

    cities = [src]
    while flights_left:
        here = cities[-1]
        flights_left -= 1
        # Keep only the next cities that still lead to the best total.
        next_city = min(
            destination
            for destination, price in outgoing[here]
            if to_dst[flights_left][destination] == price_left - price
        )
        price_left = to_dst[flights_left][next_city]
        cities.append(next_city)
    return total, cities


def cheapest_prices_by_stop_limit(
    n: int, flights: Iterable[Flight], src: int, dst: int, max_stops: int
) -> list[int]:
    """Return the lowest prices for the stop limits 0, 1, ..., max_stops.

    Entry i equals the lowest price with at most i stops, or -1 when no trip
    fits. Raise ValueError for invalid input.
    """
    _check_trip(n, src, dst, max_stops)
    checked = _check_flights(n, flights)
    best = [_INF] * n
    best[src] = 0
    answers: list[int] = []
    settled = False
    for _ in range(max_stops + 1):
        if not settled:
            updated = best[:]
            for origin, destination, price in checked:
                if best[origin] == _INF:
                    continue
                candidate = best[origin] + price
                if candidate < updated[destination]:
                    updated[destination] = candidate
            settled = updated == best
            best = updated
        answers.append(-1 if best[dst] == _INF else int(best[dst]))
    return answers


def find_cheapest_price_exact_stops(
    n: int, flights: Iterable[Flight], src: int, dst: int, k: int
) -> int:
    """Return the lowest price from src to dst with exactly k stops.

    The trip uses exactly k + 1 flights and may visit any city more than once,
    including src and dst. Return -1 when no such trip exists.
    Raise ValueError for invalid input.
    """
    _check_trip(n, src, dst, k)
    checked = _check_flights(n, flights)
    exact = [_INF] * n
    exact[src] = 0
    # The n - 1 cap does not hold here, because a loop can be required.
    for _ in range(k + 1):
        updated = [_INF] * n  # a shorter trip must not carry over
        for origin, destination, price in checked:
            if exact[origin] == _INF:
                continue
            candidate = exact[origin] + price
            if candidate < updated[destination]:
                updated[destination] = candidate
        exact = updated
    return -1 if exact[dst] == _INF else int(exact[dst])


class CheapestFareTracker:
    """Report the lowest price from src to dst while flights are being added.

    A trip may have at most k stops. The constructor and add_flight raise
    ValueError for invalid input, and a rejected flight changes nothing.
    """

    def __init__(self, n: int, src: int, dst: int, k: int) -> None:
        _check_trip(n, src, dst, k)
        self._n = n
        self._dst = dst
        self._outgoing: list[list[tuple[int, int]]] = [[] for _ in range(n)]
        # _best[r][c] is the lowest price to reach c with at most r flights.
        self._best = [[_INF] * n for _ in range(min(k + 1, n - 1) + 1)]
        for row in self._best:
            row[src] = 0

    def add_flight(self, origin: int, destination: int, price: int) -> int:
        """Return the lowest price, or -1, after one more flight is recorded."""
        _check_flight(self._n, (origin, destination, price))
        self._outgoing[origin].append((destination, price))
        improved: set[int] = set()  # cities that improved in the previous row
        for r in range(1, len(self._best)):
            previous, row = self._best[r - 1], self._best[r]
            # Only the new flight, or a flight out of an improved city, can
            # lower a price in this row.
            offers = []
            if previous[origin] != _INF:
                offers.append((destination, previous[origin] + price))
            for city in improved:
                for next_city, fare in self._outgoing[city]:
                    offers.append((next_city, previous[city] + fare))
            improved = set()
            for city, offer in offers:
                if offer < row[city]:
                    row[city] = offer
                    improved.add(city)
        return self.current_price()

    def current_price(self) -> int:
        """Return the lowest price for the flights so far, or -1."""
        price = self._best[-1][self._dst]
        return -1 if price == _INF else int(price)
