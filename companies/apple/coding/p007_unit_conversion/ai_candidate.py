"""Unit conversion.

The module covers three ways to use facts of the shape "1 A = factor B":
integer tables measured from a base unit, batch queries over named units, and
an online converter that accepts facts and queries in any order.
"""

from __future__ import annotations

import math
import re
from collections import deque
from decimal import Decimal
from typing import Iterable, Sequence

MOD = 1_000_000_007
MAX_FACTOR = 1_000_000_000
NOT_CONVERTIBLE = -1.0


def _check_label(label: int, n: int) -> None:
    if type(label) is not int or not 0 <= label < n:
        raise ValueError(f"unit label out of range: {label!r}")


def base_unit_amounts(n: int, conversions: Sequence[Sequence[int]]) -> list[int]:
    """Return a list whose entry i is how many units i equal one unit 0, mod MOD.

    Each conversion (source, target, factor) says 1 source = factor target.
    Raise ValueError when the conversions are not a tree rooted at unit 0 or
    when a label or factor is out of range.
    """
    if type(n) is not int or n < 1:
        raise ValueError("n must be a positive integer")
    if len(conversions) != n - 1:
        raise ValueError("expected exactly n - 1 conversions")

    children: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for source, target, factor in conversions:
        _check_label(source, n)
        _check_label(target, n)
        if type(factor) is not int or not 1 <= factor <= MAX_FACTOR:
            raise ValueError(f"factor out of range: {factor!r}")
        children[source].append((target, factor))

    amounts = [1] * n
    visited = [False] * n
    visited[0] = True
    queue = deque([0])
    while queue:
        unit = queue.popleft()
        for child, factor in children[unit]:
            if visited[child]:
                raise ValueError("the conversions do not form a tree")
            visited[child] = True
            amounts[child] = amounts[unit] * factor % MOD
            queue.append(child)
    if not all(visited):
        raise ValueError("some unit is not reachable from unit 0")
    return amounts


def modular_ratio_queries(
    n: int,
    conversions: Sequence[Sequence[int]],
    queries: Iterable[Sequence[int]],
) -> list[int]:
    """Return the modular value of each ratio "1 source = p/q target".

    The result for a query is p times the modular inverse of q, mod MOD.
    """
    amounts = base_unit_amounts(n, conversions)
    answers: list[int] = []
    for source, target in queries:
        _check_label(source, n)
        _check_label(target, n)
        answers.append(amounts[target] * pow(amounts[source], MOD - 2, MOD) % MOD)
    return answers


# A positive real number stored as (mantissa, exponent), so that products along
# a long chain never overflow or underflow.
_Scaled = tuple[float, int]
_ONE: _Scaled = math.frexp(1.0)


def _multiply(x: _Scaled, y: _Scaled) -> _Scaled:
    mantissa, shift = math.frexp(x[0] * y[0])
    return mantissa, x[1] + y[1] + shift


def _divide(x: _Scaled, y: _Scaled) -> _Scaled:
    mantissa, shift = math.frexp(x[0] / y[0])
    return mantissa, x[1] - y[1] + shift


def _to_float(x: _Scaled) -> float:
    try:
        return math.ldexp(x[0], x[1])
    except OverflowError:
        return math.inf


def _check_name(name: str) -> None:
    if not (isinstance(name, str) and name.isascii() and name.isalpha()):
        raise ValueError(f"unit names use only English letters: {name!r}")


def _parse_factor(factor: float) -> _Scaled:
    try:
        value = float(factor)
    except OverflowError:
        value = math.inf
    if not (math.isfinite(value) and value > 0):
        raise ValueError(f"factor must be positive and finite: {factor!r}")
    return math.frexp(value)


def convert_queries(
    relations: Iterable[tuple[str, str, float]],
    queries: Iterable[tuple[str, str]],
) -> list[float]:
    """Return, for each query (source, target), the x in 1 source = x target.

    Every connected system of units is labeled once by a breadth-first search,
    so each query afterwards takes constant time. NOT_CONVERTIBLE is returned
    when the two units cannot be converted into each other.
    """
    graph: dict[str, list[tuple[str, _Scaled]]] = {}
    for a, b, factor in relations:
        _check_name(a)
        _check_name(b)
        scaled = _parse_factor(factor)
        graph.setdefault(a, []).append((b, scaled))
        graph.setdefault(b, []).append((a, _divide(_ONE, scaled)))

    system_of: dict[str, int] = {}
    amount_of: dict[str, _Scaled] = {}
    for system, root in enumerate(graph):
        if root in system_of:
            continue
        system_of[root] = system
        amount_of[root] = _ONE
        queue = deque([root])
        while queue:
            unit = queue.popleft()
            for neighbor, factor_to in graph[unit]:
                if neighbor not in system_of:
                    system_of[neighbor] = system
                    amount_of[neighbor] = _multiply(amount_of[unit], factor_to)
                    queue.append(neighbor)

    answers: list[float] = []
    for source, target in queries:
        _check_name(source)
        _check_name(target)
        if source == target:
            answers.append(1.0)
        elif source not in system_of or target not in system_of:
            answers.append(NOT_CONVERTIBLE)
        elif system_of[source] != system_of[target]:
            answers.append(NOT_CONVERTIBLE)
        else:
            answers.append(_to_float(_divide(amount_of[target], amount_of[source])))
    return answers


def format_multiplier(value: float) -> str:
    """Return value as plain decimal text with at most 10 significant digits.

    The text has no exponent and no trailing zeros after the decimal point, so
    1e-05 becomes "0.00001" and -1.0 becomes "-1". Infinity becomes "inf".
    """
    if math.isinf(value):
        return "inf" if value > 0 else "-inf"
    return format(Decimal(f"{value:.10g}"), "f")


_COUNT = re.compile(r"[0-9]+")
_NUMBER = re.compile(r"[0-9]+(\.[0-9]*)?([eE][+-]?[0-9]+)?|\.[0-9]+([eE][+-]?[0-9]+)?")


def solve_conversion_text(text: str) -> str:
    """Return the answer lines for a whole input, joined by newlines.

    The input is N, then N lines "unitA unitB factor", then Q, then Q lines
    "source target". Fields may be separated by any whitespace. Each answer is
    written by format_multiplier. Raise ValueError for malformed input, which
    includes missing or extra fields.
    """
    tokens = text.split()
    position = 0

    def take(count: int) -> list[str]:
        nonlocal position
        if position + count > len(tokens):
            raise ValueError("the input ends too early")
        position += count
        return tokens[position - count:position]

    def take_count() -> int:
        token = take(1)[0]
        if not _COUNT.fullmatch(token):
            raise ValueError(f"expected a count, got {token!r}")
        return int(token)

    relations = []
    for _ in range(take_count()):
        a, b, factor = take(3)
        if not _NUMBER.fullmatch(factor):
            raise ValueError(f"expected a positive number, got {factor!r}")
        relations.append((a, b, float(factor)))
    queries = []
    for _ in range(take_count()):
        source, target = take(2)
        queries.append((source, target))
    if position != len(tokens):
        raise ValueError("the input has extra fields")
    return "\n".join(map(format_multiplier, convert_queries(relations, queries)))


class UnitConverter:
    """Accept relations and answer conversions in any order.

    The class is a weighted union-find with path compression and union by size,
    so every operation takes nearly constant amortized time.
    """

    RELATIVE_TOLERANCE = 1e-9

    def __init__(self) -> None:
        """Start with no known units."""
        self._parent: dict[str, str] = {}
        # _amount[u] is how many u equal one _parent[u].
        self._amount: dict[str, _Scaled] = {}
        self._size: dict[str, int] = {}

    def add_relation(self, a: str, b: str, factor: float) -> bool:
        """Record 1 a = factor b and return True.

        Return False and leave the converter unchanged when the relation
        contradicts what is already known.
        """
        _check_name(a)
        _check_name(b)
        scaled = _parse_factor(factor)
        if a == b:
            if not self._agrees(scaled, _ONE):
                return False
            self._register(a)
            return True

        self._register(a)
        self._register(b)
        root_a, amount_a = self._find(a)
        root_b, amount_b = self._find(b)
        if root_a == root_b:
            return self._agrees(scaled, _divide(amount_b, amount_a))

        link = _divide(_multiply(amount_a, scaled), amount_b)
        if self._size[root_a] < self._size[root_b]:
            root_a, root_b = root_b, root_a
        self._parent[root_b] = root_a
        self._amount[root_b] = link
        self._size[root_a] += self._size[root_b]
        return True

    def convert(self, source: str, target: str) -> float:
        """Return x in 1 source = x target, or NOT_CONVERTIBLE."""
        _check_name(source)
        _check_name(target)
        if source not in self._parent or target not in self._parent:
            return NOT_CONVERTIBLE
        source_root, source_amount = self._find(source)
        target_root, target_amount = self._find(target)
        if source_root != target_root:
            return NOT_CONVERTIBLE
        return _to_float(_divide(target_amount, source_amount))

    def _register(self, unit: str) -> None:
        if unit not in self._parent:
            self._parent[unit] = unit
            self._amount[unit] = _ONE
            self._size[unit] = 1

    def _agrees(self, x: _Scaled, y: _Scaled) -> bool:
        return math.isclose(
            _to_float(x),
            _to_float(y),
            rel_tol=self.RELATIVE_TOLERANCE,
            abs_tol=1e-9,
        )

    def _find(self, unit: str) -> tuple[str, _Scaled]:
        """Return the root of unit and how many unit equal one root."""
        path: list[str] = []
        while self._parent[unit] != unit:
            path.append(unit)
            unit = self._parent[unit]
        root = unit
        amount = _ONE
        for node in reversed(path):
            amount = _multiply(amount, self._amount[node])
            self._parent[node] = root
            self._amount[node] = amount
        return root, amount


if __name__ == "__main__":
    import sys

    print(solve_conversion_text(sys.stdin.read()))
