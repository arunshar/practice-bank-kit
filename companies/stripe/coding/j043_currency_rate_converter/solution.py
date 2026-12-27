"""j043: currency exchange rate converter in four phases.

A record (from, to, rate) says that 1 unit of `from` buys `rate` units of `to`.
"""

from __future__ import annotations

import math
import re
from collections import deque
from decimal import Decimal
from fractions import Fraction
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

Record = Tuple[str, str, float]

# best_rate supports at least this many currencies when some loop gains.
MAX_CURRENCIES_WITH_GAIN = 15

# An improvement in log space must exceed _EPS + _REL_EPS * |cost|, so rounding
# noise is ignored. The second part matters only when a cost is very large,
# because the gap between neighboring floats grows with the number.
_EPS = 1e-12
_REL_EPS = 1e-15

_NUMBER = re.compile(r"\+?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?")

_Edge = Tuple[int, int, float]  # (from id, to id, cost), where cost = -log(rate)


# ---------------------------------------------------------------- validation
def _check_code(code: object) -> str:
    if (
        not isinstance(code, str)
        or not code
        or any(ch.isspace() or ch in ":," for ch in code)
    ):
        raise ValueError(f"bad currency code: {code!r}")
    return code


def _check_rate(rate: object) -> float:
    if isinstance(rate, bool) or not isinstance(rate, (int, float)):
        raise ValueError(f"rate must be a number: {rate!r}")
    try:
        value = float(rate)
    except OverflowError as exc:
        raise ValueError("rate is too large") from exc
    if not math.isfinite(value) or value <= 0 or math.isinf(1.0 / value):
        raise ValueError(f"rate and 1 / rate must be finite and positive: {rate!r}")
    return value


def _check_digits(digits: object) -> int:
    if isinstance(digits, bool) or not isinstance(digits, int) or digits < 0:
        raise ValueError("the digit count must be an integer of at least 0")
    return digits


# ---------------------------------------------------------------- path helpers
def _product(rates: Iterable[float]) -> float:
    """Multiply rates without overflow or underflow in the middle of the chain.

    Raises OverflowError only when the final result does not fit in a float.
    """
    mantissa, exponent = 1.0, 0
    for rate in rates:
        part, shift = math.frexp(rate)
        mantissa, carry = math.frexp(mantissa * part)
        exponent += shift + carry
    return math.ldexp(mantissa, exponent)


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


def _cheapest_simple_path(edges: List[_Edge], s: int, t: int) -> List[int]:
    """Return the cheapest path from s to t that repeats no vertex.

    Dynamic programming over (set of visited vertices, last vertex). Two
    partial paths with the same set and the same end have the same future, so
    only the cheaper one is kept. The caller guarantees that a path exists and
    that no edge enters s or leaves t.
    """
    adj: Dict[int, List[Tuple[int, float]]] = {}
    for u, v, cost in edges:
        adj.setdefault(u, []).append((v, cost))
    # layer maps (visited bit mask, last vertex) to (cost, path so far)
    layer: Dict[Tuple[int, int], Tuple[float, Tuple[int, ...]]] = {(1 << s, s): (0.0, (s,))}
    best_cost, best_path = math.inf, ()
    while layer:
        following: Dict[Tuple[int, int], Tuple[float, Tuple[int, ...]]] = {}
        for (mask, u), (cost, path) in layer.items():
            for v, step in adj.get(u, ()):
                if mask >> v & 1:
                    continue
                total = cost + step
                if v == t:
                    if total < best_cost:
                        best_cost, best_path = total, path + (t,)
                    continue
                key = (mask | 1 << v, v)
                if key not in following or total < following[key][0]:
                    following[key] = (total, path + (v,))
        layer = following
    return list(best_path)


# ---------------------------------------------------------------- the converter
class CurrencyConverter:
    """Answers conversion questions about a set of exchange records.

    Every rate method returns None when no allowed exchange exists, and 1.0
    when source equals target unless its docstring says otherwise.
    allow_inverse says whether one_stop_rate, best_rate and the variants may
    use a record backward at 1 / rate.
    """

    def __init__(self, records: Iterable[Sequence] = (), allow_inverse: bool = True) -> None:
        self._allow_inverse = bool(allow_inverse)
        self._recorded: Dict[str, Dict[str, float]] = {}  # from -> to -> rate
        # from -> currencies one exchange away. The inner dict is an ordered set,
        # so the results do not depend on string hashing.
        self._linked: Dict[str, Dict[str, None]] = {}
        for record in records:
            if not isinstance(record, (tuple, list)) or len(record) != 3:
                raise ValueError(f"a record needs (from, to, rate): {record!r}")
            self.set_rate(*record)

    def set_rate(self, source: str, target: str, rate: float) -> None:
        """Store the rate from source to target, replacing an earlier one."""
        _check_code(source)
        _check_code(target)
        value = _check_rate(rate)
        if source == target:
            raise ValueError("a record needs two different currencies")
        self._recorded.setdefault(source, {})[target] = value
        self._recorded.setdefault(target, {})
        self._linked.setdefault(source, {})[target] = None
        self._linked.setdefault(target, {})
        if self._allow_inverse:
            self._linked[target][source] = None

    # ---- phase 1
    def direct_rate(self, source: str, target: str) -> Optional[float]:
        """Return the recorded rate from source to target, in that direction only."""
        _check_code(source)
        _check_code(target)
        if source == target:
            return 1.0
        return self._recorded.get(source, {}).get(target)

    # ---- phase 2
    def two_way_rate(self, source: str, target: str) -> Optional[float]:
        """Return the recorded rate, or 1 / rate of the opposite record if only that exists."""
        rate = self.direct_rate(source, target)
        if rate is None:
            opposite = self.direct_rate(target, source)
            if opposite is not None:
                rate = 1.0 / opposite
        return rate

    def _quote(self, source: str, target: str) -> Optional[float]:
        """The rate of one exchange under the allow_inverse setting."""
        if self._allow_inverse:
            return self.two_way_rate(source, target)
        return self.direct_rate(source, target)

    # ---- phase 3
    def one_stop_rate(self, source: str, target: str) -> Optional[float]:
        """Return the best rate that passes through at most one other currency."""
        best = self._quote(source, target)
        if source == target:
            return best
        for middle in self._linked.get(source, ()):
            if middle == target:
                continue
            second = self._quote(middle, target)
            if second is not None:
                rate = _product((self._quote(source, middle), second))
                if best is None or rate > best:
                    best = rate
        return best

    # ---- phase 4
    def best_rate(self, source: str, target: str) -> Optional[float]:
        """Return the best rate over chains of any length that repeat no currency."""
        return self.best_route(source, target)[0]

    def best_route(self, source: str, target: str) -> Tuple[Optional[float], List[str]]:
        """Return (best_rate, currencies visited in order), or (None, []).

        Raises ValueError when some loop gains and more than
        MAX_CURRENCIES_WITH_GAIN currencies can lie between source and target.
        """
        route = self._best_chain(source, target)
        if not route:
            return None, []
        return _product(self._quote(a, b) for a, b in zip(route, route[1:])), route

    def _best_chain(self, source: str, target: str) -> List[str]:
        """Return the currencies of the best chain in order, or [] when there is none."""
        _check_code(source)
        _check_code(target)
        if source == target:
            return [source]
        # A chain without repeats never returns to source and never leaves target.
        names, edges, s, t = self._edges_between(source, target, simple=True)
        if not edges:
            return []
        dist = [math.inf] * len(names)
        dist[s] = 0.0
        parent, loop = _relax_all(edges, dist)
        if loop is None:
            path = [t]
            while path[-1] != s:
                path.append(parent[path[-1]])
            path.reverse()
        else:
            if len(names) > MAX_CURRENCIES_WITH_GAIN:
                raise ValueError("a loop gains and too many currencies are involved")
            path = _cheapest_simple_path(edges, s, t)
        return [names[i] for i in path]

    def convert(self, amount: float, source: str, target: str) -> Optional[float]:
        """Return amount units of source in units of target at the best rate, or None."""
        if isinstance(amount, bool) or not isinstance(amount, (int, float)):
            raise ValueError("amount must be a number")
        try:
            value = float(amount)
        except OverflowError as exc:
            raise ValueError("amount is too large") from exc
        if not math.isfinite(value) or value < 0:
            raise ValueError("amount must be finite and at least 0")
        route = self._best_chain(source, target)
        if not route:
            return None
        # The amount joins the product, so only the final answer has to fit in a float.
        rates = [self._quote(a, b) for a, b in zip(route, route[1:])]
        return _product(rates + [value])

    # ---- variants
    def best_rate_limited(self, source: str, target: str, max_exchanges: int) -> Optional[float]:
        """Return the best rate that uses at most max_exchanges exchanges.

        A currency may repeat, so the result can be above 1.0 when source
        equals target.
        """
        _check_code(source)
        _check_code(target)
        if (
            isinstance(max_exchanges, bool)
            or not isinstance(max_exchanges, int)
            or max_exchanges < 0
        ):
            raise ValueError("max_exchanges must be an integer of at least 0")
        cost = {source: 0.0}  # cheapest log cost with at most `round` exchanges
        for _ in range(max_exchanges):
            # Read only the previous round, or one round could use two exchanges.
            updated = dict(cost)
            for a, so_far in cost.items():
                for b in self._linked.get(a, ()):
                    total = so_far - math.log(self._quote(a, b))
                    if total < updated.get(b, math.inf):
                        updated[b] = total
            if updated == cost:
                break
            cost = updated
        return math.exp(-cost[target]) if target in cost else None

    def best_rate_with_repeats(self, source: str, target: str) -> Optional[float]:
        """Return the best rate when a chain may repeat currencies freely.

        Returns math.inf when the rate has no upper limit. This also holds
        when source equals target.
        """
        _check_code(source)
        _check_code(target)
        names, edges, s, t = self._edges_between(source, target, simple=False)
        if not edges:
            return 1.0 if source == target else None
        dist = [math.inf] * len(names)
        dist[s] = 0.0
        # Every edge kept lies on a walk from s to t, so any gaining loop counts.
        _, loop = _relax_all(edges, dist)
        return math.inf if loop is not None else math.exp(-dist[t])

    def find_gain_loop(self) -> Optional[List[str]]:
        """Return one loop such as ["A", "B", "A"] whose rates multiply to more than 1, or None."""
        names = list(self._linked)
        ids = {name: i for i, name in enumerate(names)}
        edges = [(ids[a], ids[b], cost) for a, b, cost in self._all_edges()]
        # Starting every currency at cost 0 acts as a free edge from an extra start.
        _, loop = _relax_all(edges, [0.0] * len(names))
        return None if loop is None else [names[i] for i in loop]

    # ---- graph building
    def _all_edges(self) -> List[Tuple[str, str, float]]:
        return [
            (a, b, -math.log(self._quote(a, b))) for a in self._linked for b in self._linked[a]
        ]

    def _edges_between(
        self, source: str, target: str, simple: bool
    ) -> Tuple[List[str], List[_Edge], int, int]:
        """Keep only the exchanges that lie on some walk from source to target.

        Returns (names, edges, source id, target id). There are no edges when
        the target cannot be reached.
        """
        if source not in self._linked or target not in self._linked:
            return [], [], 0, 0
        everything = list(self._linked)
        ids = {name: i for i, name in enumerate(everything)}
        s, t = ids[source], ids[target]
        edges = [(ids[a], ids[b], cost) for a, b, cost in self._all_edges()]
        if simple:
            edges = [edge for edge in edges if edge[1] != s and edge[0] != t]
        from_s = _bfs_order(len(ids), ((u, v) for u, v, _ in edges), s)
        if from_s[t] < 0:
            return [], [], 0, 0
        to_t = _bfs_order(len(ids), ((v, u) for u, v, _ in edges), t)
        # Numbering in BFS order lets one round carry a value along many edges.
        kept = [i for i in range(len(ids)) if from_s[i] >= 0 and to_t[i] >= 0]
        kept.sort(key=lambda i: from_s[i])
        new_id = {old: i for i, old in enumerate(kept)}
        short = [
            (new_id[u], new_id[v], cost) for u, v, cost in edges if u in new_id and v in new_id
        ]
        short.sort(key=lambda edge: edge[0])
        return [everything[i] for i in kept], short, new_id[s], new_id[t]


# ---------------------------------------------------------------- text and money
def parse_rates(text: str) -> List[Record]:
    """Read "USD:EUR:0.9,EUR:GBP:0.8" into [("USD", "EUR", 0.9), ("EUR", "GBP", 0.8)]."""
    if not text.strip():
        return []
    records: List[Record] = []
    for item in text.split(","):
        fields = [field.strip() for field in item.split(":")]
        if len(fields) != 3 or not _NUMBER.fullmatch(fields[2]):
            raise ValueError(f"bad record: {item!r}")
        records.append((_check_code(fields[0]), _check_code(fields[1]), _check_rate(float(fields[2]))))
    return records


def convert_minor_units(amount: int, rate: Decimal, source_digits: int, target_digits: int) -> int:
    """Convert an amount in the smallest source unit to the smallest target unit.

    The digit counts say how many decimal places each currency has, such as 2
    for USD and 0 for JPY. The exact result is rounded once, and a half rounds up.
    """
    if isinstance(amount, bool) or not isinstance(amount, int) or amount < 0:
        raise ValueError("amount must be an integer of at least 0")
    if not isinstance(rate, Decimal) or not rate.is_finite() or rate <= 0:
        raise ValueError("rate must be a finite positive Decimal")
    _check_digits(source_digits)
    _check_digits(target_digits)
    exact = amount * Fraction(rate) * Fraction(10**target_digits, 10**source_digits)
    return math.floor(exact + Fraction(1, 2))


if __name__ == "__main__":
    demo = CurrencyConverter(parse_rates("USD:EUR:0.9,EUR:GBP:0.8,GBP:CHF:1.1"))
    print(demo.best_route("USD", "CHF"), demo.convert(100, "USD", "CHF"))
