"""Reconstruct a trip from an unordered pile of one-way airline tickets.

Cities are nodes and tickets are directed edges, so the trip is an Eulerian path.
The path is built with an iterative version of Hierholzer's algorithm in
O(E log E) time and O(E) space, where E is the number of tickets.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Sequence

Ticket = Sequence[str]


def _validate_city(city: object) -> None:
    if not isinstance(city, str) or not city:
        raise ValueError(f"invalid city: {city!r}")


def _validate_tickets(tickets: Sequence[Ticket]) -> None:
    for ticket in tickets:
        if not isinstance(ticket, (list, tuple)) or len(ticket) != 2:
            raise ValueError(f"invalid ticket: {ticket!r}")
        for city in ticket:
            _validate_city(city)


def _degree_balance(tickets: Sequence[Ticket]) -> dict[str, int]:
    """Return departures minus arrivals for each city."""
    balance: dict[str, int] = defaultdict(int)
    for origin, destination in tickets:
        balance[origin] += 1
        balance[destination] -= 1
    return balance


def _has_eulerian_path(tickets: Sequence[Ticket], start: str) -> bool:
    """Return True if a path from start can use every ticket exactly once."""
    uneven = {city: diff for city, diff in _degree_balance(tickets).items() if diff}
    if not uneven:
        return True
    return uneven.get(start) == 1 and sorted(uneven.values()) == [-1, 1]


def find_itinerary(tickets: Sequence[Ticket], start: str = "JFK") -> list[str]:
    """Return the smallest trip in dictionary order that uses every ticket once.

    The trip begins at start. With no tickets the result is [start]. Raise ValueError
    for malformed input or when no valid trip exists.
    """
    _validate_city(start)
    _validate_tickets(tickets)
    if not _has_eulerian_path(tickets, start):
        raise ValueError("no trip uses every ticket")

    # Sorting once up front keeps each city's destinations in dictionary order.
    destinations: dict[str, list[str]] = defaultdict(list)
    for origin, destination in sorted(tuple(ticket) for ticket in tickets):
        destinations[origin].append(destination)

    # A city joins the route once all of its outgoing tickets have been used.
    stack = [start]
    route: list[str] = []
    while stack:
        remaining = destinations[stack[-1]]
        if remaining:
            stack.append(remaining.pop(0))
        else:
            route.append(stack.pop())

    route.reverse()
    return route


def find_itinerary_any_start(tickets: Sequence[Ticket]) -> list[str]:
    """Return the trip that uses every ticket once when the origin is unknown.

    With no tickets the result is []. Raise ValueError for malformed input or when no
    valid trip exists.
    """
    _validate_tickets(tickets)
    if not tickets:
        return []

    # An open trip starts at the city with one more departure than arrivals.
    # A round trip has no such city and can start at any city on a ticket.
    balance = _degree_balance(tickets)
    origin = next((city for city, diff in balance.items() if diff > 0), tickets[0][0])
    return find_itinerary(tickets, origin)
