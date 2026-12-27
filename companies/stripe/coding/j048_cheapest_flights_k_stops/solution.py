"""j048: cheapest flights within K stops.

A flight is a triple (origin, destination, price) in one direction. A route
with k stops uses k + 1 flights.
"""

from __future__ import annotations

import heapq
from typing import Dict, List, Optional, Sequence, Tuple

Flight = Tuple[int, int, int]
CodedFlight = Tuple[str, str, int]

NO_ROUTE = -1

_INF = float("inf")


def _check_count(name: str, value: object, low: int) -> None:
    """Raise ValueError unless value is a real integer of at least low."""
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise ValueError(f"{name} must be an integer of at least {low}, got {value!r}")


def _check_triples(flights: Sequence[Sequence]) -> None:
    for flight in flights:
        if not isinstance(flight, (tuple, list)) or len(flight) != 3:
            raise ValueError(f"a flight needs (origin, destination, price), got {flight!r}")
        _check_count("price", flight[2], 0)


def _check_network(
    n: int, flights: Sequence[Flight], src: int, dst: int, stops: int
) -> None:
    _check_count("n", n, 1)
    _check_count("stop limit", stops, 0)
    _check_triples(flights)
    labels = [src, dst]
    for origin, destination, _ in flights:
        labels += (origin, destination)
    for label in labels:
        # A negative label would silently index from the end of a list.
        _check_count("airport", label, 0)
        if label >= n:
            raise ValueError(f"airport {label} is outside 0..{n - 1}")


def _add_one_flight(flights: Sequence[Flight], before: List[float]) -> List[float]:
    """Return the lowest prices when one more flight is allowed.

    All reads come from `before` and all writes go to a copy. This stops one
    round from chaining two flights.
    """
    after = before[:]
    for origin, destination, price in flights:
        if before[origin] == _INF:
            continue  # not reached yet, and inf plus a huge integer would overflow
        candidate = before[origin] + price
        if candidate < after[destination]:
            after[destination] = candidate
    return after


def _as_price(value: float) -> int:
    return NO_ROUTE if value == _INF else int(value)


def find_cheapest_price(
    n: int, flights: Sequence[Flight], src: int, dst: int, k: int
) -> int:
    """Return the lowest price from src to dst with at most k stops, or -1.

    Returns 0 when src equals dst. Raises ValueError on bad input.
    """
    _check_network(n, flights, src, dst, k)
    best: List[float] = [_INF] * n
    best[src] = 0
    # Prices are not negative, so some cheapest route never repeats an airport.
    # Such a route has at most n - 1 flights, which caps a huge k.
    for _ in range(min(k + 1, n - 1)):
        after = _add_one_flight(flights, best)
        if after == best:
            break  # one more flight helped nobody, so no later round will
        best = after
    return _as_price(best[dst])


def cheapest_route(
    n: int, flights: Sequence[Flight], src: int, dst: int, k: int
) -> Tuple[int, List[int]]:
    """Return (lowest price, airports on the route), or (-1, []) without a route.

    Among the cheapest routes, return one with the fewest flights. If several
    remain, return the lexicographically smallest airport list.
    """
    _check_network(n, flights, src, dst, k)
    # Work backward: to_goal[r][a] is the lowest price from a to dst with at
    # most r flights. Reversing every flight reuses the same round function.
    reverse = [(destination, origin, price) for origin, destination, price in flights]
    start: List[float] = [_INF] * n
    start[dst] = 0
    to_goal = [start]
    for _ in range(min(k + 1, n - 1)):
        after = _add_one_flight(reverse, to_goal[-1])
        if after == to_goal[-1]:
            break
        to_goal.append(after)

    total = to_goal[-1][src]
    if total == _INF:
        return NO_ROUTE, []

    leaving: List[List[Tuple[int, int]]] = [[] for _ in range(n)]
    for origin, destination, price in flights:
        leaving[origin].append((destination, price))

    # The first row that reaches the total gives the fewest flights.
    left = next(r for r, row in enumerate(to_goal) if row[src] == total)
    route = [src]
    while left > 0:
        here = route[-1]
        need = to_goal[left][here]
        left -= 1
        route.append(
            min(a for a, price in leaving[here] if to_goal[left][a] == need - price)
        )
    return int(total), route


def prices_by_stop_limit(
    n: int, flights: Sequence[Flight], src: int, dst: int, max_stops: int
) -> List[int]:
    """Return a list whose entry k is the lowest price with at most k stops.

    The list covers k = 0 to max_stops, and -1 marks a limit without a route.
    """
    _check_network(n, flights, src, dst, max_stops)
    best: List[float] = [_INF] * n
    best[src] = 0
    prices: List[int] = []
    while len(prices) <= max_stops:
        after = _add_one_flight(flights, best)
        if after == best:
            # Nothing changes from here on, so the last answer repeats.
            prices += [_as_price(best[dst])] * (max_stops + 1 - len(prices))
            break
        best = after
        prices.append(_as_price(best[dst]))
    return prices


def price_with_exact_stops(
    n: int, flights: Sequence[Flight], src: int, dst: int, stops: int
) -> int:
    """Return the lowest price from src to dst with exactly `stops` stops, or -1.

    The route takes exactly stops + 1 flights and may visit an airport again.
    This also holds when src equals dst.
    """
    _check_network(n, flights, src, dst, stops)
    best: List[float] = [_INF] * n
    best[src] = 0
    for _ in range(stops + 1):
        # Start from a blank row, because staying put is not a flight.
        after: List[float] = [_INF] * n
        for origin, destination, price in flights:
            if best[origin] == _INF:
                continue
            candidate = best[origin] + price
            if candidate < after[destination]:
                after[destination] = candidate
        best = after
    return _as_price(best[dst])


def cheapest_price_by_code(
    flights: Sequence[CodedFlight], src: str, dst: str, k: int
) -> int:
    """Return the lowest price from src to dst with at most k stops, or -1.

    Airports are non-empty strings that are compared exactly. Returns 0 when
    src equals dst, even if no flight mentions that airport.
    """
    _check_count("stop limit", k, 0)
    _check_triples(flights)
    leaving: Dict[str, List[Tuple[str, int]]] = {}
    for code in [src, dst] + [c for flight in flights for c in flight[:2]]:
        if not isinstance(code, str) or not code:
            raise ValueError(f"an airport code must be a non-empty string, got {code!r}")
        leaving.setdefault(code, [])
    for origin, destination, price in flights:
        leaving[origin].append((destination, price))

    # Dijkstra over (price, flights used, airport). An airport may be expanded
    # again, but only when it is reached with fewer flights than before.
    max_flights = min(k + 1, len(leaving) - 1)
    fewest_used: Dict[str, int] = {}
    heap: List[Tuple[int, int, str]] = [(0, 0, src)]
    while heap:
        paid, used, here = heapq.heappop(heap)
        if here == dst:
            return paid
        earlier: Optional[int] = fewest_used.get(here)
        if earlier is not None and earlier <= used:
            continue  # an earlier visit was no dearer and used no more flights
        fewest_used[here] = used
        if used < max_flights:
            for destination, price in leaving[here]:
                heapq.heappush(heap, (paid + price, used + 1, destination))
    return NO_ROUTE
