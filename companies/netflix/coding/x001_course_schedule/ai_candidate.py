"""Topological ordering of dependent tasks, with the common variants.

An edge (u, v) means that task u must finish before task v can start. The base
problem uses Kahn's algorithm, and the variants share the same graph builder.
"""

from __future__ import annotations

from collections import deque
from itertools import islice
from typing import Iterable, Iterator, Optional, Sequence

Edge = Sequence[int]

MAX_TEXT_SIZE = 200_000


def _is_label(value: object, n: int) -> bool:
    """Return True if value is a real integer label in 0..n-1."""
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value < n


def _build_graph(n: int, edges: Iterable[Edge]) -> tuple[list[list[int]], list[int]]:
    """Validate the input and return (adjacency lists, indegrees)."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("n must be a non-negative integer")
    graph: list[list[int]] = [[] for _ in range(n)]
    indegree = [0] * n
    for edge in edges:
        if not isinstance(edge, (list, tuple)) or len(edge) != 2:
            raise ValueError(f"an edge must be a pair of labels, got {edge!r}")
        u, v = edge
        if not _is_label(u, n) or not _is_label(v, n):
            raise ValueError(f"edge {edge!r} has an invalid label")
        graph[u].append(v)
        indegree[v] += 1
    return graph, indegree


def _kahn(graph: list[list[int]], indegree: list[int]) -> list[int]:
    """Run Kahn's algorithm, consuming indegree, and return the tasks placed."""
    queue = deque(v for v, degree in enumerate(indegree) if degree == 0)
    order: list[int] = []
    while queue:
        u = queue.popleft()
        order.append(u)
        for v in graph[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                queue.append(v)
    return order


def task_order(n: int, edges: Iterable[Edge]) -> Optional[list[int]]:
    """Return any valid order of the tasks, or None if there is a cycle."""
    graph, indegree = _build_graph(n, edges)
    order = _kahn(graph, indegree)
    return order if len(order) == n else None


def solve(text: str) -> str:
    """Parse the text input and return the line to print."""
    tokens = text.split()
    if not all(token.isascii() and token.isdigit() for token in tokens):
        raise ValueError("every token must be a non-negative integer")
    if len(tokens) < 2:
        raise ValueError("the first line must hold n and m")
    values = [int(token) for token in tokens]
    n, m = values[0], values[1]
    if not 1 <= n <= MAX_TEXT_SIZE:
        raise ValueError(f"n must be between 1 and {MAX_TEXT_SIZE}")
    if m > MAX_TEXT_SIZE:
        raise ValueError(f"m must be at most {MAX_TEXT_SIZE}")
    if len(values) != 2 + 2 * m:
        raise ValueError(f"expected exactly {m} dependencies")
    order = task_order(n, zip(values[2::2], values[3::2]))
    return "IMPOSSIBLE" if order is None else " ".join(map(str, order))


def is_valid_order(n: int, edges: Iterable[Edge], order: Sequence[int]) -> bool:
    """Return True if order is a permutation of 0..n-1 that obeys every edge."""
    graph, _ = _build_graph(n, edges)
    if len(order) != n:
        return False
    position: dict[int, int] = {}
    for index, task in enumerate(order):
        if not _is_label(task, n) or task in position:
            return False
        position[task] = index
    return all(position[u] < position[v] for u in range(n) for v in graph[u])


def iter_orders(n: int, edges: Iterable[Edge]) -> Iterator[list[int]]:
    """Return an iterator over every valid order, each exactly once.

    Input errors are raised at the call. The iterator is empty for a cycle.
    """
    graph, indegree = _build_graph(n, edges)
    if len(_kahn(graph, indegree.copy())) < n:
        return iter(())
    return _backtrack(n, graph, indegree)


def _backtrack(n: int, graph: list[list[int]], indegree: list[int]) -> Iterator[list[int]]:
    """Yield all orders by iterative backtracking over a rotating ready queue."""
    ready = deque(v for v in range(n) if indegree[v] == 0)
    order: list[int] = []
    remaining = [len(ready)]
    while remaining:
        if remaining[-1]:
            remaining[-1] -= 1
            u = ready.popleft()
            order.append(u)
            for v in graph[u]:
                indegree[v] -= 1
                if indegree[v] == 0:
                    ready.append(v)
            remaining.append(len(ready))
            continue
        if len(order) == n:
            yield order.copy()
        remaining.pop()
        if order:
            u = order.pop()
            for v in graph[u]:
                if indegree[v] == 0:
                    ready.pop()
                indegree[v] += 1
            ready.append(u)


def several_orders(n: int, edges: Iterable[Edge], limit: int) -> list[list[int]]:
    """Return up to limit different valid orders."""
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 0:
        raise ValueError("limit must be a non-negative integer")
    return list(islice(iter_orders(n, edges), min(limit, 2**31)))


def count_orders(n: int, edges: Iterable[Edge]) -> int:
    """Count the valid orders with dynamic programming over sets of placed tasks."""
    graph, _ = _build_graph(n, edges)
    required = [0] * n
    for u in range(n):
        for v in graph[u]:
            required[v] |= 1 << u
    ways = {0: 1}
    for _ in range(n):
        next_ways: dict[int, int] = {}
        for placed, count in ways.items():
            for v in range(n):
                bit = 1 << v
                if not placed & bit and required[v] & placed == required[v]:
                    next_ways[placed | bit] = next_ways.get(placed | bit, 0) + count
        ways = next_ways
    return sum(ways.values())


def smallest_order(n: int, edges: Iterable[Edge]) -> Optional[list[int]]:
    """Return the lexicographically smallest valid order, or None for a cycle.

    Ready tasks are kept in increasing label order, so the smallest goes first.
    """
    graph, indegree = _build_graph(n, edges)
    ready = deque(v for v in range(n) if indegree[v] == 0)
    order: list[int] = []
    while ready:
        u = ready.popleft()
        order.append(u)
        released: list[int] = []
        for v in graph[u]:
            indegree[v] -= 1
            if indegree[v] == 0:
                released.append(v)
        ready.extend(sorted(released))
    return order if len(order) == n else None


def parallel_rounds(n: int, edges: Iterable[Edge]) -> Optional[list[list[int]]]:
    """Return the tasks of each round with unlimited workers, or None for a cycle.

    Every task runs in its earliest possible round, in increasing label order.
    """
    graph, indegree = _build_graph(n, edges)
    done = [False] * n
    rounds: list[list[int]] = []
    placed = 0
    while placed < n:
        current = [v for v in range(n) if indegree[v] == 0 and not done[v]]
        if not current:
            return None
        for u in current:
            done[u] = True
            for v in graph[u]:
                indegree[v] -= 1
        rounds.append(current)
        placed += len(current)
    return rounds


def find_cycle(n: int, edges: Iterable[Edge]) -> list[int]:
    """Return the tasks of one cycle in edge direction, or [] if there is none.

    Tasks left over after Kahn's algorithm each have a left-over predecessor, so
    following predecessors from any of them must eventually repeat a task.
    """
    graph, indegree = _build_graph(n, edges)
    _kahn(graph, indegree)
    predecessor = [-1] * n
    for u in range(n):
        if indegree[u] > 0:
            for v in graph[u]:
                predecessor[v] = u
    start = next((v for v in range(n) if indegree[v] > 0), None)
    if start is None:
        return []
    visited: set[int] = set()
    path: list[int] = []
    task = start
    while task not in visited:
        visited.add(task)
        path.append(task)
        task = predecessor[task]
    path.reverse()
    return path


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
