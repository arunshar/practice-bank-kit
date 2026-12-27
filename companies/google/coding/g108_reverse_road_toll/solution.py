"""Smallest total toll between two junctions on a map of one-way roads.

Following a road from u to v is free. Driving it from v to u costs its toll.
Junctions are numbered 0 to n - 1. Bad labels and tolls raise ValueError.
"""

from collections import deque
from collections.abc import Sequence
from heapq import heappop, heappush

Road = tuple[int, int, int]

_DIGITS = frozenset("0123456789")


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_junction(n: int, label: int) -> None:
    # A negative label would silently index from the end of a list.
    if not _is_int(label) or not 0 <= label < n:
        raise ValueError(f"junction {label!r} is not in 0..{n - 1}")


def _build_moves(n: int, roads: Sequence[Road], s: int, t: int) -> list[list[tuple[int, int]]]:
    """Validate the input and list every move as (next junction, price)."""
    if not _is_int(n) or n < 1:
        raise ValueError("n must be a positive integer")
    _check_junction(n, s)
    _check_junction(n, t)
    moves: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for u, v, c in roads:
        _check_junction(n, u)
        _check_junction(n, v)
        if not _is_int(c) or c < 0:
            raise ValueError(f"toll {c!r} must be a non-negative integer")
        moves[u].append((v, 0))  # with the road
        moves[v].append((u, c))  # against the road
    return moves


def min_toll_route(n: int, roads: Sequence[Road], s: int, t: int) -> tuple[int, list[int]] | None:
    """Return (smallest total toll, junctions from s to t), or None if t cannot be reached.

    Any one cheapest trip may be returned.
    """
    moves = _build_moves(n, roads, s, t)
    best: list[int | None] = [None] * n
    parent = [-1] * n
    best[s] = 0
    queue = [(0, s)]
    while queue:
        cost, node = heappop(queue)
        if cost > best[node]:
            continue  # an out-of-date entry
        if node == t:
            route = [t]
            while route[-1] != s:
                route.append(parent[route[-1]])
            return cost, route[::-1]
        for nxt, price in moves[node]:
            total = cost + price
            if best[nxt] is None or total < best[nxt]:
                best[nxt] = total
                parent[nxt] = node
                heappush(queue, (total, nxt))
    return None


def min_total_toll(n: int, roads: Sequence[Road], s: int, t: int) -> int:
    """Return the smallest total toll from s to t, or -1 if t cannot be reached."""
    found = min_toll_route(n, roads, s, t)
    return -1 if found is None else found[0]


def min_wrong_way_moves(n: int, roads: Sequence[tuple[int, int]], s: int, t: int) -> int:
    """Return the fewest moves against a road on a trip from s to t, or -1.

    Each road is a pair (u, v) that points from u to v.
    """
    moves = _build_moves(n, [(u, v, 1) for u, v in roads], s, t)
    best = [n] * n  # n is larger than any real count
    best[s] = 0
    queue = deque([s])
    while queue:
        node = queue.popleft()
        for nxt, price in moves[node]:
            total = best[node] + price
            if total < best[nxt]:
                best[nxt] = total
                # Free moves go to the front so that counts leave in order.
                if price:
                    queue.append(nxt)
                else:
                    queue.appendleft(nxt)
    return best[t] if best[t] < n else -1


def solve_text(text: str) -> int:
    """Read 'n m', then m lines 'u v c', then 's t', and return the smallest total toll."""
    tokens = text.split()
    if any(not set(token) <= _DIGITS for token in tokens):
        raise ValueError("every value must be written with the digits 0-9")
    values = [int(token) for token in tokens]
    if len(values) < 2 or len(values) != 4 + 3 * values[1]:
        raise ValueError("the number of values does not match m")
    n, m = values[0], values[1]
    roads = [(values[i], values[i + 1], values[i + 2]) for i in range(2, 2 + 3 * m, 3)]
    return min_total_toll(n, roads, values[-2], values[-1])
