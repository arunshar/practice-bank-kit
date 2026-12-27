"""Orders for tasks that depend on each other. An edge (u, v) means u finishes before v starts."""

from __future__ import annotations

import heapq
from collections import deque
from itertools import islice
from typing import Iterable, Iterator, Optional, Sequence

Edge = Sequence[int]

MAX_TEXT_SIZE = 200_000  # the source's limit on both n and m


def _is_label(value: object, n: int) -> bool:
    """bool is a subclass of int, so it is rejected by name."""
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value < n


def _build(n: int, edges: Iterable[Edge]) -> tuple[list[list[int]], list[int]]:
    """Validate the input and return (successor lists, waiting counts).

    waiting[v] is the number of edges into v whose first task is not placed yet.
    Repeated edges stay in both structures. Each copy adds one to a count and
    later removes one, so the copies cancel out and need no hash set.
    """
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("n must be a non-negative integer")
    successors: list[list[int]] = [[] for _ in range(n)]
    waiting = [0] * n
    for edge in edges:
        if not isinstance(edge, (list, tuple)) or len(edge) != 2:
            raise ValueError(f"edge must be a pair of labels: {edge!r}")
        u, v = edge
        # Without this check, label -1 would silently mean the last task.
        if not _is_label(u, n) or not _is_label(v, n):
            raise ValueError(f"edge has a label outside 0..{n - 1}: {edge!r}")
        successors[u].append(v)
        waiting[v] += 1
    return successors, waiting


def _peel(successors: list[list[int]], waiting: list[int]) -> list[int]:
    """Place tasks first in, first out. The result is short when there is a cycle.

    This lowers the counts in `waiting`. A task that was never placed keeps a
    positive count.
    """
    ready = deque(v for v, count in enumerate(waiting) if count == 0)
    order: list[int] = []
    while ready:
        u = ready.popleft()
        order.append(u)
        for v in successors[u]:
            waiting[v] -= 1
            if waiting[v] == 0:  # the last edge into v is satisfied
                ready.append(v)
    return order


# ---------------------------------------------------------------- base problem


def task_order(n: int, edges: Iterable[Edge]) -> Optional[list[int]]:
    """Return any valid order of the tasks 0..n-1, or None if no order exists.

    An edge (u, v) means task u must finish before task v starts. Raise
    ValueError if n or an edge is invalid.
    """
    successors, waiting = _build(n, edges)
    order = _peel(successors, waiting)
    return order if len(order) == n else None


def solve(text: str) -> str:
    """Read "n m" and then m pairs "u v", and return the line to print.

    The line holds the n tasks of any valid order with single spaces between
    them, or the word IMPOSSIBLE if no order exists. Raise ValueError if the
    text does not follow the format, if n is 0, or if n or m is above 200,000.
    """
    tokens = text.split()
    for token in tokens:
        # int() alone would also accept "+1", "1_0" and non-ASCII digits.
        if not (token.isascii() and token.isdigit()):
            raise ValueError(f"expected a non-negative integer, got {token!r}")
    numbers = [int(token) for token in tokens]
    if len(numbers) < 2:
        raise ValueError("the first line must hold n and m")
    n, m = numbers[:2]
    if n == 0:
        raise ValueError("n must be at least 1")
    # Without this check, a short text with a huge n would fill the memory.
    if n > MAX_TEXT_SIZE or m > MAX_TEXT_SIZE:
        raise ValueError(f"n and m must be at most {MAX_TEXT_SIZE}")
    if len(numbers) != 2 + 2 * m:
        raise ValueError(f"expected {m} pairs after the first line")
    order = task_order(n, list(zip(numbers[2::2], numbers[3::2])))
    return "IMPOSSIBLE" if order is None else " ".join(map(str, order))


def is_valid_order(n: int, edges: Iterable[Edge], order: Sequence[int]) -> bool:
    """Return True if order lists each of 0..n-1 once and obeys every edge.

    Return False for any other order. Raise ValueError if n or an edge is
    invalid.
    """
    successors, _ = _build(n, edges)
    if len(order) != n:
        return False
    position = [-1] * n
    for index, v in enumerate(order):
        if not _is_label(v, n) or position[v] != -1:
            return False
        position[v] = index
    return all(position[u] < position[v] for u in range(n) for v in successors[u])


# ------------------------------------------- variants: several orders, all orders


def iter_orders(n: int, edges: Iterable[Edge]) -> Iterator[list[int]]:
    """Return an iterator over every valid order. Each order appears once.

    The orders may come in any sequence, and each one is a new list. The
    iterator is empty if no order exists. Raise ValueError at the call if n or
    an edge is invalid.
    """
    successors, waiting = _build(n, edges)
    # Test for a cycle first. Otherwise the search could explore a huge number
    # of partial orders that can never be completed.
    if len(_peel(successors, waiting[:])) != n:
        return iter(())
    return _generate(n, successors, waiting)


def _generate(n: int, successors: list[list[int]], waiting: list[int]) -> Iterator[list[int]]:
    """Backtrack over the choice at each position, without recursion."""
    ready = deque(v for v in range(n) if waiting[v] == 0)
    order: list[int] = []
    untried = [len(ready)]  # untried[i] = choices still to try for position i
    while untried:
        if untried[-1] > 0:
            untried[-1] -= 1
            u = ready.popleft()
            order.append(u)
            for v in successors[u]:
                waiting[v] -= 1
                if waiting[v] == 0:
                    ready.append(v)
            untried.append(len(ready))
            continue
        if len(order) == n:
            yield order[:]
        untried.pop()
        if order:
            # Undo the last choice. The tasks it released are at the right end.
            u = order.pop()
            for v in successors[u]:
                if waiting[v] == 0:
                    ready.pop()
                waiting[v] += 1
            # u goes to the back, so the next popleft gives an untried task.
            # After every choice has had its turn, the queue is as it was.
            ready.append(u)


def several_orders(n: int, edges: Iterable[Edge], limit: int) -> list[list[int]]:
    """Return `limit` different valid orders, or all of them if fewer exist.

    Any choice of orders is accepted. Return [] if no order exists. Raise
    ValueError if n or an edge is invalid, or if limit is not a non-negative
    integer.
    """
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 0:
        raise ValueError("limit must be a non-negative integer")
    orders = iter_orders(n, edges)
    # islice rejects huge limits, and no list can be that long anyway.
    return list(islice(orders, min(limit, 2**31)))


def count_orders(n: int, edges: Iterable[Edge]) -> int:
    """Return the number of valid orders, which is 0 if no order exists.

    Meant for small n. Raise ValueError if n or an edge is invalid.
    """
    successors, _ = _build(n, edges)
    needs = [0] * n  # needs[v] = bit set of the tasks that must precede v
    for u in range(n):
        for v in successors[u]:
            needs[v] |= 1 << u
    ways = {0: 1}  # set of placed tasks -> number of orders of that set
    for _ in range(n):
        longer: dict[int, int] = {}
        for placed, count in ways.items():
            for v in range(n):
                if not placed >> v & 1 and needs[v] & ~placed == 0:
                    grown = placed | 1 << v
                    longer[grown] = longer.get(grown, 0) + count
        ways = longer
    return sum(ways.values())  # one entry for the full set, or none for a cycle


# --------------------------------------------------------------- other variants


def smallest_order(n: int, edges: Iterable[Edge]) -> Optional[list[int]]:
    """Return the lexicographically smallest valid order, or None.

    None means that no order exists. Raise ValueError if n or an edge is
    invalid.
    """
    successors, waiting = _build(n, edges)
    ready = [v for v in range(n) if waiting[v] == 0]  # sorted, so a valid heap
    order: list[int] = []
    while ready:
        u = heapq.heappop(ready)
        order.append(u)
        for v in successors[u]:
            waiting[v] -= 1
            if waiting[v] == 0:
                heapq.heappush(ready, v)
    return order if len(order) == n else None


def parallel_rounds(n: int, edges: Iterable[Edge]) -> Optional[list[list[int]]]:
    """Return the tasks finished in each round, with unlimited workers.

    A task runs in the earliest round that comes after the rounds of all the
    tasks it depends on. Labels increase inside a round. Return None if no
    order exists. Raise ValueError if n or an edge is invalid.
    """
    successors, waiting = _build(n, edges)
    current = [v for v in range(n) if waiting[v] == 0]
    rounds: list[list[int]] = []
    placed = 0
    while current:
        rounds.append(current)
        placed += len(current)
        following: list[int] = []
        for u in current:
            for v in successors[u]:
                waiting[v] -= 1
                if waiting[v] == 0:
                    following.append(v)
        following.sort()
        current = following
    return rounds if placed == n else None


def find_cycle(n: int, edges: Iterable[Edge]) -> list[int]:
    """Return the tasks of one dependency cycle, or [] if there is none.

    Each task has an edge to the next one, and the last has an edge to the
    first. The first task is not repeated at the end. Any cycle and any
    starting task are accepted. Raise ValueError if n or an edge is invalid.
    """
    successors, waiting = _build(n, edges)
    _peel(successors, waiting)
    # A task with a positive count was never placed, and it still depends on
    # another task that was never placed. Remember one such task for each.
    blocker = [-1] * n
    for u in range(n):
        if waiting[u] > 0:
            for v in successors[u]:
                blocker[v] = u
    v = next((v for v in range(n) if waiting[v] > 0), -1)
    if v == -1:
        return []
    # Walking backwards never gets stuck, so some task must repeat.
    step_of: dict[int, int] = {}
    path: list[int] = []
    while v not in step_of:
        step_of[v] = len(path)
        path.append(v)
        v = blocker[v]
    return path[step_of[v]:][::-1]  # reverse it to follow the edge direction


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
