"""u109: answer x / y queries from known division equations."""

from __future__ import annotations

import math
import sys
from collections import OrderedDict, deque
from collections.abc import Sequence

UNKNOWN = -1.0
RELATIVE_TOLERANCE = 1e-9

_Graph = dict[str, list[tuple[str, float]]]


# ---------- shared checks ----------

def _check_name(name: object) -> str:
    if not isinstance(name, str) or not name:
        raise ValueError(f"a name must be a non-empty string, got {name!r}")
    return name


def _check_pair(pair: object) -> tuple[str, str]:
    # A plain string such as "ab" would unpack into two names, so check the type.
    if not isinstance(pair, (list, tuple)) or len(pair) != 2:
        raise ValueError(f"expected a list or tuple of two names, got {pair!r}")
    return _check_name(pair[0]), _check_name(pair[1])


def _in_range(ratio: float) -> float:
    """Return ratio unchanged, or raise when it left the normal double range."""
    if not sys.float_info.min <= ratio <= sys.float_info.max:
        raise OverflowError("a ratio is outside the normal floating-point range")
    return ratio


def _check_value(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"a value must be a number, got {value!r}")
    if not value > 0 or value == math.inf:  # "not >" also catches NaN
        raise ValueError(f"a value must be finite and positive, got {value!r}")
    ratio = _in_range(float(value))
    _in_range(1.0 / ratio)
    return ratio


def _check_facts(
    equations: Sequence[Sequence[str]], values: Sequence[float]
) -> list[tuple[str, str, float]]:
    if len(equations) != len(values):
        raise ValueError("equations and values must have the same length")
    return [
        (*_check_pair(pair), _check_value(value))
        for pair, value in zip(equations, values)
    ]


# ---------- base problem ----------

def _build_graph(
    equations: Sequence[Sequence[str]], values: Sequence[float]
) -> _Graph:
    """An edge a -> b with weight w means a / b = w."""
    graph: _Graph = {}
    for a, b, value in _check_facts(equations, values):
        graph.setdefault(a, []).append((b, value))
        graph.setdefault(b, []).append((a, 1.0 / value))
    return graph


def _search(graph: _Graph, x: str, y: str) -> float:
    """BFS from x, carrying x / node. Both names must be in the graph."""
    if x == y:
        return 1.0
    seen = {x}
    queue = deque([(x, 1.0)])
    while queue:
        node, x_over_node = queue.popleft()
        for neighbor, node_over_neighbor in graph[node]:
            if neighbor in seen:
                continue
            # (x / node) * (node / neighbor) = x / neighbor
            ratio = _in_range(x_over_node * node_over_neighbor)
            if neighbor == y:
                return ratio
            seen.add(neighbor)
            queue.append((neighbor, ratio))
    return UNKNOWN


def evaluate_queries(
    equations: Sequence[Sequence[str]],
    values: Sequence[float],
    queries: Sequence[Sequence[str]],
) -> list[float]:
    """Return x / y for each query [x, y], in query order.

    equations[i] = [a, b] and values[i] = v mean a / b = v. The answer is -1.0
    when a name is unknown or the equations do not determine the ratio.
    Raise ValueError for malformed input.
    """
    graph = _build_graph(equations, values)
    answers = []
    for pair in queries:
        x, y = _check_pair(pair)
        known = x in graph and y in graph
        answers.append(_search(graph, x, y) if known else UNKNOWN)
    return answers


# ---------- variant 1: equations keep arriving ----------

class GrowingEquationService:
    """Accept new equations and answer queries in any order."""

    def __init__(self) -> None:
        self._parent: dict[str, str] = {}
        self._over_parent: dict[str, float] = {}  # name / parent
        self._size: dict[str, int] = {}

    def _find(self, name: str) -> tuple[str, float]:
        """Return (root, name / root). An unknown name is its own root."""
        if name not in self._parent:
            return name, 1.0
        path = []
        node = name
        while self._parent[node] != node:
            path.append(node)
            node = self._parent[node]
        root = node
        # Go from the root side back to name, so each ratio is final when used.
        over_root = 1.0
        for node in reversed(path):
            over_root = _in_range(self._over_parent[node] * over_root)
            self._parent[node] = root
            self._over_parent[node] = over_root
        return root, over_root

    def add_equation(self, a: str, b: str, value: float) -> bool:
        """Record a / b = value.

        Return True when the equation adds information, and False when the
        earlier equations already implied it. Raise ValueError when it conflicts
        with them. An equation that raises an error changes nothing.
        """
        _check_name(a)
        _check_name(b)
        ratio = _check_value(value)
        a_root, a_over_root = self._find(a)
        b_root, b_over_root = self._find(b)

        if a_root == b_root:
            implied = _in_range(a_over_root / b_over_root)
            if not math.isclose(implied, ratio, rel_tol=RELATIVE_TOLERANCE):
                raise ValueError(f"{a} / {b} = {value} conflicts with {implied}")
            is_new = a not in self._parent  # Only a first "a / a = 1" gets here.
            self._register(a)
            return is_new

        # a / b_root, then (a / b_root) / (a / a_root) = a_root / b_root
        a_over_b_root = _in_range(ratio * b_over_root)
        roots_ratio = _in_range(a_over_b_root / a_over_root)
        inverse = _in_range(a_over_root / a_over_b_root)
        # Nothing was changed above, so an error leaves the service intact.
        self._register(a)
        self._register(b)
        if self._size[a_root] <= self._size[b_root]:
            self._attach(a_root, b_root, roots_ratio)
        else:
            self._attach(b_root, a_root, inverse)
        return True

    def query(self, x: str, y: str) -> float:
        """Return x / y, or -1.0 when it cannot be determined so far."""
        _check_name(x)
        _check_name(y)
        if x not in self._parent or y not in self._parent:
            return UNKNOWN
        x_root, x_over_root = self._find(x)
        y_root, y_over_root = self._find(y)
        if x_root != y_root:
            return UNKNOWN
        return _in_range(x_over_root / y_over_root)

    def _register(self, name: str) -> None:
        if name not in self._parent:
            self._parent[name] = name
            self._over_parent[name] = 1.0
            self._size[name] = 1

    def _attach(self, child: str, root: str, child_over_root: float) -> None:
        self._parent[child] = root
        self._over_parent[child] = child_over_root
        self._size[root] += self._size.pop(child)


# ---------- variant 2: fixed equations, constant-time queries ----------

class FixedEquationService:
    """Answer single queries about a set of equations that never changes."""

    def __init__(
        self, equations: Sequence[Sequence[str]], values: Sequence[float]
    ) -> None:
        graph = _build_graph(equations, values)
        # name -> (component id, name / root of that component)
        self._place: dict[str, tuple[int, float]] = {}
        component = 0
        for root in graph:
            if root in self._place:
                continue
            self._place[root] = (component, 1.0)
            queue = deque([root])
            while queue:
                node = queue.popleft()
                node_over_root = self._place[node][1]
                for neighbor, node_over_neighbor in graph[node]:
                    if neighbor not in self._place:
                        # (node / root) / (node / neighbor) = neighbor / root
                        ratio = _in_range(node_over_root / node_over_neighbor)
                        self._place[neighbor] = (component, ratio)
                        queue.append(neighbor)
            component += 1

    def query(self, x: str, y: str) -> float:
        """Return x / y, or -1.0 when it cannot be determined."""
        x_place = self._place.get(_check_name(x))
        y_place = self._place.get(_check_name(y))
        if x_place is None or y_place is None or x_place[0] != y_place[0]:
            return UNKNOWN
        return _in_range(x_place[1] / y_place[1])


# ---------- variant 3: repeated queries ----------

class RepeatQueryService:
    """Answer single queries without working out a recent pair twice.

    Keep at most max_saved answers and drop the least recently asked pair.
    Raise ValueError when max_saved is not an integer of at least 1.
    """

    def __init__(
        self,
        equations: Sequence[Sequence[str]],
        values: Sequence[float],
        max_saved: int = 100_000,
    ) -> None:
        if isinstance(max_saved, bool) or not isinstance(max_saved, int) or max_saved < 1:
            raise ValueError("max_saved must be an integer of at least 1")
        self._graph = _build_graph(equations, values)
        self._max_saved = max_saved
        self._saved: OrderedDict[tuple[str, str], float] = OrderedDict()
        self._computed = 0

    @property
    def computed_count(self) -> int:
        """Return how many queries were worked out from the equations.

        Queries that reused a saved answer, had an unknown name or asked for
        x / x do not count.
        """
        return self._computed

    def query(self, x: str, y: str) -> float:
        """Return x / y, or -1.0 when it cannot be determined."""
        _check_name(x)
        _check_name(y)
        # Unknown names never enter the cache, so junk queries cannot fill it.
        if x not in self._graph or y not in self._graph:
            return UNKNOWN
        if x == y:
            return 1.0
        key = (x, y)
        if key in self._saved:
            self._saved.move_to_end(key)
            return self._saved[key]
        self._computed += 1
        answer = _search(self._graph, x, y)
        self._saved[key] = answer  # A -1.0 between known names is worth saving.
        if len(self._saved) > self._max_saved:
            self._saved.popitem(last=False)
        return answer


# ---------- variant 4: conflicting equations ----------

def first_contradiction(
    equations: Sequence[Sequence[str]], values: Sequence[float]
) -> int | None:
    """Return the index of the first equation that conflicts with earlier ones.

    Return None when all of them agree. Raise ValueError for malformed input.
    """
    service = GrowingEquationService()
    # All input is checked first, so a ValueError below can only mean a conflict.
    for index, (a, b, value) in enumerate(_check_facts(equations, values)):
        try:
            service.add_equation(a, b, value)
        except ValueError:
            return index
    return None
