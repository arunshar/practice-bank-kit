"""u041: best currency conversion rate.

A record (from, to, rate) turns 1 unit of `from` into `rate` units of `to`.
"""

from __future__ import annotations

import heapq
import math
import re
from collections import deque
from typing import Iterable, List, Optional, Sequence, Tuple

Record = Tuple[str, str, float]

UNREACHABLE = -1.0  # no chain of exchanges reaches the target
UNBOUNDED = math.inf  # the result has no upper limit

# An improvement in log space must exceed _EPS + _REL_EPS * |cost|, so rounding
# noise is ignored. The second part matters only when a cost is very large,
# because the gap between neighboring floats grows with the number.
_EPS = 1e-12
_REL_EPS = 1e-15

_COUNT = re.compile(r"[0-9]+")
_NUMBER = re.compile(r"[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?")

_Edge = Tuple[int, int, float]  # (from id, to id, cost), where cost = -log(rate)


# ---------------------------------------------------------------- validation
def _check_code(code: object) -> str:
    if not isinstance(code, str) or not code or any(ch.isspace() for ch in code):
        raise ValueError(f"bad currency code: {code!r}")
    return code


def _check_rate(rate: object) -> float:
    if isinstance(rate, bool) or not isinstance(rate, (int, float)):
        raise ValueError(f"rate must be a number: {rate!r}")
    try:
        value = float(rate)
    except OverflowError as exc:
        raise ValueError("rate is too large") from exc
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"rate must be finite and positive: {rate!r}")
    return value


def _check_records(records: Iterable[Sequence]) -> List[Record]:
    clean: List[Record] = []
    for record in records:
        if not isinstance(record, (tuple, list)) or len(record) != 3:
            raise ValueError(f"a record needs (from, to, rate): {record!r}")
        a, b, rate = record
        clean.append((_check_code(a), _check_code(b), _check_rate(rate)))
    return clean


# ---------------------------------------------------------------- graph core
def _index(records: List[Record], extra: Sequence[str] = ()) -> Tuple[List[str], dict]:
    """Give every currency a small integer id."""
    ids: dict = {}
    for a, b, _ in records:
        ids.setdefault(a, len(ids))
        ids.setdefault(b, len(ids))
    for code in extra:
        ids.setdefault(code, len(ids))
    return list(ids), ids


def _bfs_order(n: int, pairs: Iterable[Tuple[int, int]], start: int) -> List[int]:
    """Return rank[v] = position in BFS order from start, or -1 if unreachable."""
    adj: List[List[int]] = [[] for _ in range(n)]
    for u, v in pairs:
        adj[u].append(v)
    rank = [-1] * n
    rank[start] = 0
    seen = 1
    queue = deque([start])
    while queue:
        u = queue.popleft()
        for v in adj[u]:
            if rank[v] < 0:
                rank[v] = seen
                seen += 1
                queue.append(v)
    return rank


def _parent_loop(parent: List[int]) -> Optional[List[int]]:
    """Return a loop in the parent pointers in forward order, or None. O(V)."""
    stamp = [-1] * len(parent)
    for start in range(len(parent)):
        node = start
        while node != -1 and stamp[node] == -1:
            stamp[node] = start
            node = parent[node]
        if node != -1 and stamp[node] == start:  # met our own trail
            loop = [node]
            step = parent[node]
            while step != node:
                loop.append(step)
                step = parent[step]
            loop.append(node)
            loop.reverse()  # parents point backward, trades go forward
            return loop
    return None


def _relax_all(edges: List[_Edge], dist: List[float]) -> Tuple[List[int], Optional[List[int]]]:
    """Bellman-Ford. Updates dist in place and returns (parent, negative loop or None).

    A vertex that changes in round k has at least k edges on its parent chain.
    A chain without a loop has at most V - 1 edges, so a change in round V
    forces a loop. The function therefore stops within V rounds. Checking the
    pointers after every round usually finds the loop much earlier.
    """
    parent = [-1] * len(dist)
    while True:
        changed = False
        for u, v, cost in edges:
            candidate = dist[u] + cost
            old = dist[v]
            if candidate < old and candidate < old - _EPS - _REL_EPS * abs(candidate):
                dist[v] = candidate
                parent[v] = u
                changed = True
        if not changed:
            return parent, None
        loop = _parent_loop(parent)
        if loop is not None:
            return parent, loop


def _to_rate(cost: float) -> float:
    """Turn a log-space cost back into a rate. Raises OverflowError if too large."""
    return math.exp(-cost)


# ---------------------------------------------------------------- base problem
def best_conversion(records: Iterable[Sequence], source: str, target: str) -> float:
    """Return the largest amount of target that one unit of source can become.

    Returns UNREACHABLE (-1.0) or UNBOUNDED (math.inf) for the special results.
    """
    return best_route(records, source, target)[0]


def best_route(
    records: Iterable[Sequence], source: str, target: str
) -> Tuple[float, List[str]]:
    """Return (best rate, currencies visited from source to target).

    The route is empty when the rate is UNREACHABLE or UNBOUNDED.
    """
    clean = _check_records(records)
    _check_code(source)
    _check_code(target)
    names, ids = _index(clean, (source, target))
    n, s, t = len(names), ids[source], ids[target]

    from_s = _bfs_order(n, ((ids[a], ids[b]) for a, b, _ in clean), s)
    if from_s[t] < 0:
        return UNREACHABLE, []
    to_t = _bfs_order(n, ((ids[b], ids[a]) for a, b, _ in clean), t)

    # Keep only edges that lie on some source-to-target walk. After this step
    # every loop that is left matters, so any negative loop means UNBOUNDED.
    edges = [
        (ids[a], ids[b], -math.log(rate))
        for a, b, rate in clean
        if from_s[ids[a]] >= 0 and to_t[ids[b]] >= 0
    ]
    # Scanning in BFS order lets one round carry a value along many edges.
    edges.sort(key=lambda edge: from_s[edge[0]])

    dist = [math.inf] * n
    dist[s] = 0.0
    parent, loop = _relax_all(edges, dist)
    if loop is not None:
        return UNBOUNDED, []

    route = [t]
    while route[-1] != s:
        route.append(parent[route[-1]])
    route.reverse()
    return _to_rate(dist[t]), [names[i] for i in route]


def solve(text: str) -> str:
    """Read the text format and return "-1", "INF" or the rate with 6 decimals."""
    lines = [line.split() for line in text.splitlines() if line.strip()]
    if not lines or len(lines[0]) != 1 or not _COUNT.fullmatch(lines[0][0]):
        raise ValueError("the first line must hold the number of records")
    m = int(lines[0][0])
    if m < 1 or len(lines) != m + 2:
        raise ValueError("the number of lines does not match the record count")
    records: List[Record] = []
    for parts in lines[1:-1]:
        if len(parts) != 3 or not _NUMBER.fullmatch(parts[2]):
            raise ValueError(f"bad record line: {' '.join(parts)!r}")
        records.append((parts[0], parts[1], float(parts[2])))
    if len(lines[-1]) != 2:
        raise ValueError("the last line must hold source and target")
    best = best_conversion(records, lines[-1][0], lines[-1][1])
    if best == UNREACHABLE:
        return "-1"
    if best == UNBOUNDED:
        return "INF"
    return f"{best:.6f}"


# ---------------------------------------------------------------- variants
def best_rate_all_losses(records: Iterable[Sequence], source: str, target: str) -> float:
    """Return the best rate when every rate is at most 1, or -1.0.

    Raises ValueError if any rate is above 1.
    """
    clean = _check_records(records)
    _check_code(source)
    _check_code(target)
    names, ids = _index(clean, (source, target))
    adj: List[List[Tuple[int, float]]] = [[] for _ in names]
    for a, b, rate in clean:
        if rate > 1:
            raise ValueError("every rate must be at most 1")
        adj[ids[a]].append((ids[b], -math.log(rate)))
    s, t = ids[source], ids[target]
    dist = [math.inf] * len(names)
    dist[s] = 0.0
    heap = [(0.0, s)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue  # stale entry
        if u == t:
            return _to_rate(d)  # costs are nonnegative, so this is final
        for v, cost in adj[u]:
            if d + cost < dist[v]:
                dist[v] = d + cost
                heapq.heappush(heap, (dist[v], v))
    return UNREACHABLE


def best_rate_limited(
    records: Iterable[Sequence], source: str, target: str, max_exchanges: int
) -> float:
    """Return the best rate that uses at most max_exchanges exchanges, or -1.0."""
    clean = _check_records(records)
    _check_code(source)
    _check_code(target)
    if isinstance(max_exchanges, bool) or not isinstance(max_exchanges, int) or max_exchanges < 0:
        raise ValueError("max_exchanges must be an integer of at least 0")
    edges = [(a, b, -math.log(rate)) for a, b, rate in clean]
    cost = {source: 0.0}  # cheapest log cost with at most `round` exchanges
    for _ in range(max_exchanges):
        # Read only the previous round, or one round could use two exchanges.
        updated = dict(cost)
        for a, b, step in edges:
            if a in cost and cost[a] + step < updated.get(b, math.inf):
                updated[b] = cost[a] + step
        if updated == cost:
            break
        cost = updated
    return _to_rate(cost[target]) if target in cost else UNREACHABLE


def best_rate_two_way(records: Iterable[Sequence], source: str, target: str) -> float:
    """Return the best rate when each record also works backward at 1 / rate."""
    clean = _check_records(records)
    both: List[Record] = list(clean)
    for a, b, rate in clean:
        both.append((b, a, _check_rate(1.0 / rate)))
    return best_conversion(both, source, target)


def find_gain_loop(records: Iterable[Sequence]) -> Optional[List[str]]:
    """Return one loop such as ["A", "B", "A"] whose rates multiply to more than 1, or None."""
    clean = _check_records(records)
    names, ids = _index(clean)
    edges = [(ids[a], ids[b], -math.log(rate)) for a, b, rate in clean]
    # Starting every currency at cost 0 acts as a free edge from an extra start.
    _, loop = _relax_all(edges, [0.0] * len(names))
    return None if loop is None else [names[i] for i in loop]


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
