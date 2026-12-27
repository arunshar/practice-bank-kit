"""b053: does every walk from a source end at the destination?

An edge (u, v) means that a walk may step from u to v. A walk stops only at a vertex with no
outgoing edge. Every function is iterative, so a long chain cannot hit Python's recursion limit.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence

Edges = Iterable[Sequence[int]]

UNSEEN, ON_PATH, DONE = 0, 1, 2
ASCII_DIGITS = frozenset("0123456789")


def _check_label(n: int, label: int) -> None:
    """Reject a bad label. A label of -1 would silently index the last vertex."""
    if type(label) is not int or not 0 <= label < n:
        raise ValueError(f"label {label!r} is outside 0..{n - 1}")


def _build(n: int, edges: Edges, *endpoints: int) -> list[list[int]]:
    """Validate the whole input and return the list of next vertices for each vertex."""
    if type(n) is not int or n < 1:
        raise ValueError(f"n must be a positive integer, got {n!r}")
    for label in endpoints:
        _check_label(n, label)
    following: list[list[int]] = [[] for _ in range(n)]
    for edge in edges:
        if len(edge) != 2:
            raise ValueError(f"each edge needs exactly two labels, got {edge!r}")
        u, v = edge
        _check_label(n, u)
        _check_label(n, v)
        following[u].append(v)
    return following


# ---------------------------------------------------------------- base problem


def leads_to_destination(n: int, edges: Edges, source: int, destination: int) -> bool:
    """Return True when every walk from source stops, and stops at destination."""
    following = _build(n, edges, source, destination)
    if following[destination]:
        return False  # a shortcut: a walk that arrives here cannot stop here

    state = [UNSEEN] * n
    next_edge = [0] * n  # how many outgoing edges of each vertex are already explored
    state[source] = ON_PATH
    path = [source]  # the explicit DFS stack, which is also the current walk
    while path:
        u = path[-1]
        if not following[u] and u != destination:
            return False  # dead end at the wrong vertex
        if next_edge[u] == len(following[u]):
            state[u] = DONE  # every walk from u ends at the destination
            path.pop()
            continue
        v = following[u][next_edge[u]]
        next_edge[u] += 1
        if state[v] == ON_PATH:
            return False  # the edge returns to the current walk, so it closes a cycle
        if state[v] == UNSEEN:
            state[v] = ON_PATH
            path.append(v)
    return True


def _two_numbers(line: str) -> tuple[int, int]:
    """Read exactly two non-negative integers written with ASCII digits."""
    tokens = line.split()
    if len(tokens) != 2 or not all(set(token) <= ASCII_DIGITS for token in tokens):
        raise ValueError(f"expected two non-negative integers, got {line!r}")
    return int(tokens[0]), int(tokens[1])


def solve(text: str) -> str:
    """Read the reported text format and return "true" or "false"."""
    rows = [_two_numbers(line) for line in text.splitlines() if line.strip()]
    if not rows:
        raise ValueError("the input is empty")
    n, m = rows[0]
    if len(rows) != m + 2:
        raise ValueError(f"expected {m + 2} non-blank lines, got {len(rows)}")
    source, destination = rows[-1]
    return "true" if leads_to_destination(n, rows[1:-1], source, destination) else "false"


# ---------------------------------------------------------------- variants


def every_walk_visits(n: int, edges: Edges, source: int, destination: int) -> bool:
    """Variant 1: the walk ends at its first visit to destination.

    Edges that leave destination can never be used, so the base problem without them is equal.
    """
    following = _build(n, edges, source, destination)
    following[destination] = []
    kept = [(u, v) for u in range(n) for v in following[u]]
    return leads_to_destination(n, kept, source, destination)


def sources_that_lead(n: int, edges: Edges, destination: int) -> list[int]:
    """Variant 2: every vertex whose walks all end at destination, in increasing order.

    Work backward from the destination. A vertex is good once all its outgoing edges lead to
    good vertices. Another dead end never qualifies, and neither does a vertex that
    can reach a cycle or another dead end.
    """
    following = _build(n, edges, destination)
    if following[destination]:
        return []
    before: list[list[int]] = [[] for _ in range(n)]
    for u in range(n):
        for v in following[u]:
            before[v].append(u)
    unproven = [len(targets) for targets in following]  # edges not yet known to be good
    good = [False] * n
    good[destination] = True
    ready = [destination]
    while ready:
        v = ready.pop()
        for u in before[v]:
            unproven[u] -= 1  # a repeated edge was counted twice and is removed twice
            if unproven[u] == 0:
                good[u] = True
                ready.append(u)
    return [v for v in range(n) if good[v]]


# ---------------------------------------------------------------- follow-up 1


def find_bad_walk(n: int, edges: Edges, source: int, destination: int) -> list[int] | None:
    """Return a walk that proves the answer False, or None when the answer is True.

    The walk ends at a wrong dead end, or its last vertex repeats an earlier one.
    """
    following = _build(n, edges, source, destination)
    state = [UNSEEN] * n
    next_edge = [0] * n
    state[source] = ON_PATH
    path = [source]
    while path:
        u = path[-1]
        if not following[u] and u != destination:
            return path
        if next_edge[u] == len(following[u]):
            state[u] = DONE
            path.pop()
            continue
        v = following[u][next_edge[u]]
        next_edge[u] += 1
        if state[v] == ON_PATH:
            return path + [v]
        if state[v] == UNSEEN:
            state[v] = ON_PATH
            path.append(v)
    return None


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
