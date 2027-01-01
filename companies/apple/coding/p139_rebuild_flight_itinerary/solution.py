"""Rebuild a trip from an unordered pile of one-way airline tickets."""

from __future__ import annotations

from collections import defaultdict
from typing import Sequence

Ticket = Sequence[str]


def _check_city(city: object) -> None:
    if not isinstance(city, str) or not city:
        raise ValueError(f"an airport must be a non-empty string, got {city!r}")


def _check_tickets(tickets: Sequence[Ticket]) -> None:
    for ticket in tickets:
        # A plain string such as "AB" would unpack into two airports, so check the type.
        if not isinstance(ticket, (list, tuple)) or len(ticket) != 2:
            raise ValueError(f"a ticket must be a [from, to] pair, got {ticket!r}")
        _check_city(ticket[0])
        _check_city(ticket[1])


def _net_departures(tickets: Sequence[Ticket]) -> dict[str, int]:
    """Return departures minus arrivals for every airport on a ticket."""
    net: dict[str, int] = defaultdict(int)
    for origin, destination in tickets:
        net[origin] += 1
        net[destination] -= 1
    return net


def find_itinerary(tickets: Sequence[Ticket], start: str = "JFK") -> list[str]:
    """Return the airports of the trip that begins at start and uses every ticket once.

    When several trips are valid, return the first one in dictionary order, airport by airport.
    With no tickets, return [start]. Raise ValueError for a malformed ticket or airport,
    and when no trip from start uses every ticket.
    """
    _check_city(start)
    _check_tickets(tickets)

    # Degree test: the trip is closed (every net is 0), or it is open, and then
    # start has one extra departure and exactly one other airport has one extra arrival.
    net = _net_departures(tickets)
    unbalanced = {city: value for city, value in net.items() if value != 0}
    if unbalanced and (
        unbalanced.get(start) != 1 or sorted(unbalanced.values()) != [-1, 1]
    ):
        raise ValueError("no trip from the start airport uses every ticket")

    # Reverse order lets list.pop() hand out the smallest unused destination in O(1).
    unused: dict[str, list[str]] = defaultdict(list)
    for origin, destination in sorted(tickets, key=tuple, reverse=True):
        unused[origin].append(destination)

    # The stack is the current walk. An airport joins the route only when it has no
    # unused ticket left, so the route is built from its last airport to its first.
    walk = [start]
    reversed_route: list[str] = []
    while walk:
        city = walk[-1]
        if unused.get(city):
            walk.append(unused[city].pop())
        else:
            reversed_route.append(walk.pop())

    # Tickets that the walk could not reach are missing from the route.
    if len(reversed_route) != len(tickets) + 1:
        raise ValueError("some tickets cannot be reached from the start airport")
    return reversed_route[::-1]


def find_itinerary_any_start(tickets: Sequence[Ticket]) -> list[str]:
    """Return the trip that uses every ticket once when the start airport is unknown.

    When several trips are valid, from one origin or from many, return the first one in
    dictionary order, airport by airport. With no tickets, return []. Raise ValueError for a
    malformed ticket and when no trip uses every ticket.
    """
    _check_tickets(tickets)
    if not tickets:
        return []
    net = _net_departures(tickets)
    # An open trip must begin at the airport with an extra departure. A closed trip can
    # begin at any of its airports, so the smallest one gives the smallest trip.
    # find_itinerary rejects the input if this candidate does not work.
    extra_departure = [city for city, value in net.items() if value > 0]
    return find_itinerary(tickets, min(extra_departure or net))
