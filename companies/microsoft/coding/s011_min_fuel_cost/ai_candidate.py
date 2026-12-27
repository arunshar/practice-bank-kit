"""Cheapest fuel purchases for a drive across a two-way road network.

The main search is Dijkstra's algorithm over the money paid, the cheapest price
seen so far and the current city. The variants cover text input, the full trip
plan, a low-memory search and a tank with limited capacity.
"""

from __future__ import annotations

from heapq import heappop, heappush
from typing import NamedTuple, Sequence

UNREACHABLE = -1

Adjacency = list[list[tuple[int, int]]]


class TripPlan(NamedTuple):
    """One cheapest trip.

    cost is the total money paid. route lists the cities in driving order, with
    both ends included. purchases lists (city, units) in driving order, with
    units above zero and with no two neighboring entries for the same city.
    """

    cost: int
    route: list[int]
    purchases: list[tuple[int, int]]


def _build_graph(
    g_nodes: int,
    g_from: Sequence[int],
    g_to: Sequence[int],
    g_weight: Sequence[int],
    arr: Sequence[int],
    a: int,
    b: int,
) -> tuple[Adjacency, list[int]]:
    """Check the input, then return neighbor lists and prices, both 1-indexed."""
    if g_nodes < 1:
        raise ValueError("there must be at least one city")
    if not len(g_from) == len(g_to) == len(g_weight):
        raise ValueError("the three road lists must have the same length")
    if len(arr) != g_nodes:
        raise ValueError("there must be exactly one price per city")
    if any(price < 0 for price in arr):
        raise ValueError("a price must not be negative")
    if not (1 <= a <= g_nodes and 1 <= b <= g_nodes):
        raise ValueError("the start and the goal must be city labels")

    neighbors: Adjacency = [[] for _ in range(g_nodes + 1)]
    for u, v, fuel in zip(g_from, g_to, g_weight):
        if not (1 <= u <= g_nodes and 1 <= v <= g_nodes):
            raise ValueError("a road end must be a city label")
        if fuel < 0:
            raise ValueError("a road must not use negative fuel")
        neighbors[u].append((v, fuel))
        neighbors[v].append((u, fuel))
    return neighbors, [0, *arr]


def get_min_cost(
    g_nodes: int,
    g_from: Sequence[int],
    g_to: Sequence[int],
    g_weight: Sequence[int],
    arr: Sequence[int],
    a: int,
    b: int,
) -> int:
    """Return the least money needed to drive from city a to city b.

    Return UNREACHABLE when no route exists. Raise ValueError on bad input.
    """
    neighbors, price = _build_graph(g_nodes, g_from, g_to, g_weight, arr, a, b)

    # A state is (money paid, cheapest price seen, city). With no limit on the
    # tank, every unit of fuel can come from the cheapest city seen so far.
    heap = [(0, price[a], a)]
    visited: set[int] = set()

    while heap:
        cost, cheapest, city = heappop(heap)
        if city == b:
            return cost
        if city in visited:
            continue
        visited.add(city)
        for nxt, fuel in neighbors[city]:
            if nxt not in visited:
                next_cheapest = min(cheapest, price[nxt])
                heappush(heap, (cost + fuel * cheapest, next_cheapest, nxt))
    return UNREACHABLE


def get_min_cost_lean(
    g_nodes: int,
    g_from: Sequence[int],
    g_to: Sequence[int],
    g_weight: Sequence[int],
    arr: Sequence[int],
    a: int,
    b: int,
) -> int:
    """Return the same value as get_min_cost, but use little extra memory.

    Raise ValueError on bad input.
    """
    neighbors, price = _build_graph(g_nodes, g_from, g_to, g_weight, arr, a, b)
    infinity = float("inf")

    # paid[c] is the least money that brings us to c with an empty tank, when
    # c is the start, the goal, or cheaper than the previous purchase city.
    paid = [infinity] * (g_nodes + 1)
    paid[a] = 0
    # Cities with a label that have not been used yet, each held once.
    pending = {a}
    while pending:
        shop = min(pending, key=paid.__getitem__)
        pending.remove(shop)
        cost = paid[shop]
        if shop == b:
            return cost

        # Buy at `shop` until a cheaper city or the goal is reached.
        fuel_to = {shop: 0}
        inner = [(0, shop)]
        while inner:
            used, city = heappop(inner)
            if used > fuel_to[city]:
                continue
            total = cost + used * price[shop]
            if total >= paid[b]:
                break  # Every later city of this search costs at least this much.
            if city == b or price[city] < price[shop]:
                if total < paid[city]:
                    paid[city] = total
                    pending.add(city)
                continue  # Never carry the expensive fuel past this city.
            for nxt, fuel in neighbors[city]:
                candidate = used + fuel
                if candidate < fuel_to.get(nxt, infinity):
                    fuel_to[nxt] = candidate
                    heappush(inner, (candidate, nxt))
    return UNREACHABLE


def get_trip_plan(
    g_nodes: int,
    g_from: Sequence[int],
    g_to: Sequence[int],
    g_weight: Sequence[int],
    arr: Sequence[int],
    a: int,
    b: int,
) -> TripPlan | None:
    """Return one cheapest TripPlan from city a to city b.

    Any cheapest plan is valid. Return None when no route exists. Raise
    ValueError on bad input.
    """
    neighbors, price = _build_graph(g_nodes, g_from, g_to, g_weight, arr, a, b)
    # Each expanded state is stored as (city, fuel of the road in, parent index).
    expanded: list[tuple[int, int, int]] = []
    lowest = [float("inf")] * (g_nodes + 1)
    heap = [(0, price[a], a, 0, -1)]
    while heap:
        cost, cheapest, city, road, parent = heappop(heap)
        if cheapest >= lowest[city]:
            continue
        lowest[city] = cheapest
        expanded.append((city, road, parent))
        if city == b:
            return _rebuild(cost, expanded, price)
        me = len(expanded) - 1
        for nxt, fuel in neighbors[city]:
            next_cheapest = min(cheapest, price[nxt])
            if next_cheapest < lowest[nxt]:
                entry = (cost + fuel * cheapest, next_cheapest, nxt, fuel, me)
                heappush(heap, entry)
    return None


def _rebuild(
    cost: int, expanded: list[tuple[int, int, int]], price: list[int]
) -> TripPlan:
    """Walk the parent links back from the last state, then assign the fuel."""
    steps: list[tuple[int, int]] = []
    index = len(expanded) - 1
    while index != -1:
        city, road, index = expanded[index]
        steps.append((city, road))
    steps.reverse()

    purchases: list[tuple[int, int]] = []
    shop, units = steps[0][0], 0
    for city, road in steps[1:]:
        units += road
        if price[city] < price[shop]:
            if units:
                purchases.append((shop, units))
            shop, units = city, 0
    if units:
        purchases.append((shop, units))
    return TripPlan(cost, [city for city, _ in steps], purchases)


def _parse_int(token: str) -> int:
    """Read a whole number that uses only the ten ASCII digits."""
    if not token or any(ch not in "0123456789" for ch in token):
        raise ValueError(f"not a non-negative whole number: {token!r}")
    return int(token)


def _parse_row(line: str, count: int) -> list[int]:
    """Read exactly count whole numbers from one line."""
    numbers = [_parse_int(token) for token in line.split()]
    if len(numbers) != count:
        raise ValueError(f"expected {count} numbers, got {len(numbers)}")
    return numbers


def solve_text(text: str) -> int:
    """Return the least cost for a problem given as text.

    The text holds "n m", then m lines "u v w", then the n prices, then "A B".
    Raise ValueError when a number is malformed, missing or extra.
    """
    lines = text.strip().splitlines()
    if not lines:
        raise ValueError("the text is empty")
    n, m = _parse_row(lines[0], 2)
    if len(lines) != m + 3:
        raise ValueError(f"expected {m + 3} lines, got {len(lines)}")
    roads = [_parse_row(line, 3) for line in lines[1 : m + 1]]
    prices = _parse_row(lines[m + 1], n)
    a, b = _parse_row(lines[m + 2], 2)
    g_from = [u for u, _, _ in roads]
    g_to = [v for _, v, _ in roads]
    g_weight = [w for _, _, w in roads]
    return get_min_cost(n, g_from, g_to, g_weight, prices, a, b)


def get_min_cost_limited_tank(
    g_nodes: int,
    g_from: Sequence[int],
    g_to: Sequence[int],
    g_weight: Sequence[int],
    arr: Sequence[int],
    a: int,
    b: int,
    capacity: int,
) -> int:
    """Return the least cost when the tank holds at most capacity units.

    The tank starts empty. Return UNREACHABLE when no trip fits the tank. Raise
    ValueError on bad input, including a negative capacity.
    """
    if capacity < 0:
        raise ValueError("the capacity must not be negative")
    neighbors, price = _build_graph(g_nodes, g_from, g_to, g_weight, arr, a, b)

    # A state is (money paid, city, fuel in the tank). Buying one unit is a move.
    best = {(a, 0): 0}
    heap = [(0, a, 0)]
    while heap:
        cost, city, tank = heappop(heap)
        if city == b:
            return cost
        if cost > best[city, tank]:
            continue
        moves = [
            (cost, nxt, tank - fuel) for nxt, fuel in neighbors[city] if fuel < tank
        ]
        if tank < capacity:
            moves.append((cost + price[city], city, tank + 1))
        for new_cost, nxt, left in moves:
            if new_cost < best.get((nxt, left), float("inf")):
                best[nxt, left] = new_cost
                heappush(heap, (new_cost, nxt, left))
    return UNREACHABLE
