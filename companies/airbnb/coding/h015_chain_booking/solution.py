"""h015: book one listing and let the chain book as many others as possible."""
from __future__ import annotations

from collections import deque
from collections.abc import Sequence

# One listing: x, y and the chain radius.
Listing = Sequence[int]


def _is_int(value: object) -> bool:
    """True for a real int. bool is a subclass of int, so rule it out."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check(listings: Sequence[Listing]) -> None:
    for position, listing in enumerate(listings):
        try:
            valid = len(listing) == 3 and all(_is_int(value) for value in listing)
        except TypeError:  # an entry such as 5 or None has no length
            valid = False
        if not valid:
            raise ValueError(f"listing {position} must be three ints: {listing!r}")
        # Squaring would hide the sign, so -3 would act like 3.
        if listing[2] < 0:
            raise ValueError(f"listing {position} has a negative radius")


def _build_edges(listings: Sequence[Listing]) -> list[list[int]]:
    """edges[a] holds every b != a that a books directly."""
    edges: list[list[int]] = []
    for a, (ax, ay, radius) in enumerate(listings):
        limit = radius * radius  # squared distances stay exact integers
        edges.append(
            [
                b
                for b, (bx, by, _) in enumerate(listings)
                if b != a and (ax - bx) ** 2 + (ay - by) ** 2 <= limit
            ]
        )
    return edges


def _reach(edges: list[list[int]], start: int) -> set[int]:
    """All nodes reachable from start, found with an iterative BFS."""
    booked = {start}
    queue = deque([start])
    while queue:
        for neighbor in edges[queue.popleft()]:
            if neighbor not in booked:  # mark on entry, so nothing is queued twice
                booked.add(neighbor)
                queue.append(neighbor)
    return booked


def chain_size(listings: Sequence[Listing], start: int) -> int:
    """Return how many listings end up booked when you book listings[start].

    The starting listing counts. Raise ValueError for a bad listing or when start
    is not an int from 0 to len(listings) - 1.
    """
    _check(listings)
    if not _is_int(start) or not 0 <= start < len(listings):
        raise ValueError(f"start is out of range: {start!r}")
    return len(_reach(_build_edges(listings), start))


def max_chain_bookings(listings: Sequence[Listing]) -> int:
    """Return the largest number of listings that one booking can lead to.

    Return 0 when there are no listings. Raise ValueError for a bad listing.
    """
    _check(listings)
    edges = _build_edges(listings)
    return max((len(_reach(edges, start)) for start in range(len(edges))), default=0)


def best_first_booking(listings: Sequence[Listing]) -> tuple[int, list[int]] | None:
    """Return (start, booked) for the best single booking.

    booked is the ascending list of all positions that end up booked. Ties go to
    the smallest start. Return None when there are no listings. Raise ValueError
    for a bad listing.
    """
    _check(listings)
    edges = _build_edges(listings)
    best_start = -1
    best: set[int] = set()
    covered: set[int] = set()  # everything that some earlier start books
    for start in range(len(edges)):
        # An earlier start books this one, so it books all that this one can.
        if start in covered:
            continue
        booked = _reach(edges, start)
        covered |= booked
        if len(booked) > len(best):  # strict, so the smallest start wins a tie
            best_start, best = start, booked
    return (best_start, sorted(best)) if best else None


def _components(edges: list[list[int]]) -> list[list[int]]:
    """Strongly connected components, sources first (Kosaraju, no recursion)."""
    n = len(edges)
    reverse: list[list[int]] = [[] for _ in range(n)]
    for a, targets in enumerate(edges):
        for b in targets:
            reverse[b].append(a)

    # Pass 1: list the nodes in the order in which their DFS finishes.
    finished: list[int] = []
    seen = [False] * n
    for root in range(n):
        if seen[root]:
            continue
        seen[root] = True
        stack = [(root, iter(edges[root]))]
        while stack:
            node, targets_left = stack[-1]
            for target in targets_left:
                if not seen[target]:
                    seen[target] = True
                    stack.append((target, iter(edges[target])))
                    break
            else:  # no unseen target is left
                finished.append(node)
                stack.pop()

    # Pass 2: on reversed edges, each search from the latest finisher is one component.
    components: list[list[int]] = []
    placed = [False] * n
    for root in reversed(finished):
        if placed[root]:
            continue
        placed[root] = True
        members = [root]
        for node in members:  # the list grows while we walk it
            for source in reverse[node]:
                if not placed[source]:
                    placed[source] = True
                    members.append(source)
        components.append(members)
    return components


def max_chain_bookings_fast(listings: Sequence[Listing]) -> int:
    """Return the same number as max_chain_bookings, for larger inputs.

    Return 0 when there are no listings. Raise ValueError for a bad listing.
    """
    _check(listings)
    edges = _build_edges(listings)
    components = _components(edges)
    component_of = [0] * len(edges)
    for c, members in enumerate(components):
        for node in members:
            component_of[node] = c

    # reach[c] has bit v set when component c can book listing v. A set union
    # counts a shared listing once. A sum of child counts would not.
    reach = [0] * len(components)
    best = 0
    # Edges between components go from a lower number to a higher one, so going
    # backward finishes every child before its parent.
    for c in range(len(components) - 1, -1, -1):
        mask = 0
        children: set[int] = set()
        for node in components[c]:
            mask |= 1 << node
            children.update(component_of[target] for target in edges[node])
        children.discard(c)
        for child in children:
            mask |= reach[child]
        reach[c] = mask
        best = max(best, bin(mask).count("1"))
    return best
