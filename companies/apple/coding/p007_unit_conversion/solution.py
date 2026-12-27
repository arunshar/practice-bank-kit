"""Unit conversion: base-unit tables, modular ratios and real-valued queries."""

from __future__ import annotations

import math
import re
from collections import deque
from decimal import Decimal
from typing import Iterable, Sequence

MOD = 1_000_000_007
"""Every answer of the integer forms is reported modulo this prime."""

MAX_FACTOR = 1_000_000_000
"""Largest factor that the integer forms accept."""

NOT_CONVERTIBLE = -1.0
"""Answer to a real-valued query whose two units cannot be converted."""


# ---------------------------------------------------------------------------
# Form 1 and its query variant: integer factors, a tree rooted at unit 0.
# ---------------------------------------------------------------------------

def base_unit_amounts(n: int, conversions: Sequence[Sequence[int]]) -> list[int]:
    """Return ans, where ans[i] is how many units i equal one unit 0, mod MOD.

    Each conversion (source, target, factor) says 1 source = factor target.
    Raise ValueError when n < 1, when there are not exactly n - 1 conversions,
    when a label is not an integer in 0..n-1, when a factor is not an integer
    in 1..MAX_FACTOR, or when some unit cannot be reached from unit 0 by
    following conversions from source to target.
    """
    if type(n) is not int or n < 1:
        raise ValueError("n must be a positive integer")
    if len(conversions) != n - 1:
        raise ValueError("a tree on n units needs exactly n - 1 conversions")

    children: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for source, target, factor in conversions:
        _check_label(source, n)
        _check_label(target, n)
        if type(factor) is not int or not 1 <= factor <= MAX_FACTOR:
            raise ValueError(f"factor out of range: {factor!r}")
        children[source].append((target, factor))

    # No amount is ever 0 mod MOD, because every factor is below the prime.
    # That makes 0 a safe "not visited" marker.
    amounts = [0] * n
    amounts[0] = 1
    stack = [0]
    reached = 1
    while stack:
        unit = stack.pop()
        for child, factor in children[unit]:
            if amounts[child]:
                raise ValueError("the conversions do not form a tree")
            amounts[child] = amounts[unit] * factor % MOD
            reached += 1
            stack.append(child)
    if reached != n:
        raise ValueError("some unit is not reachable from unit 0")
    return amounts


def modular_ratio_queries(
    n: int,
    conversions: Sequence[Sequence[int]],
    queries: Iterable[Sequence[int]],
) -> list[int]:
    """Return one integer per query (source, target).

    The exact answer is the fraction p/q such that 1 source = p/q target. The
    returned value is the integer r in 0..MOD-1 with r * q = p (mod MOD).
    The input rules and errors of base_unit_amounts apply, and a query label
    outside 0..n-1 also raises ValueError.
    """
    amounts = base_unit_amounts(n, conversions)
    answers = []
    for source, target in queries:
        _check_label(source, n)
        _check_label(target, n)
        # 1 base = amounts[source] source = amounts[target] target.
        inverse = pow(amounts[source], MOD - 2, MOD)  # Fermat, MOD is prime
        answers.append(amounts[target] * inverse % MOD)
    return answers


def _check_label(label: int, n: int) -> None:
    # Without this check, label -1 would silently mean the last unit.
    if type(label) is not int or not 0 <= label < n:
        raise ValueError(f"unit label out of range: {label!r}")


# ---------------------------------------------------------------------------
# Form 2: named units, real factors, several disconnected systems.
# ---------------------------------------------------------------------------

# A long chain of factors can leave the float range even when the ratio that a
# query asks for is small. So a running product is kept as (mantissa, exponent),
# which means mantissa * 2**exponent with mantissa in [0.5, 1).
_Scaled = tuple[float, int]
_ONE: _Scaled = math.frexp(1.0)


def _times(x: _Scaled, y: _Scaled) -> _Scaled:
    mantissa, shift = math.frexp(x[0] * y[0])
    return mantissa, shift + x[1] + y[1]


def _over(x: _Scaled, y: _Scaled) -> _Scaled:
    mantissa, shift = math.frexp(x[0] / y[0])
    return mantissa, shift + x[1] - y[1]


def _to_float(x: _Scaled) -> float:
    try:
        return math.ldexp(x[0], x[1])  # gives 0.0 when the value is too small
    except OverflowError:
        return math.inf


def _check_name(name: str) -> None:
    if not (isinstance(name, str) and name.isascii() and name.isalpha()):
        raise ValueError(f"unit names use only English letters: {name!r}")


def _checked_factor(factor: float) -> _Scaled:
    try:
        value = float(factor)
    except OverflowError:  # an int such as 10**400 has no float value
        value = math.inf
    if not (math.isfinite(value) and value > 0):
        raise ValueError(f"factor must be positive and finite: {factor!r}")
    return math.frexp(value)


def convert_queries(
    relations: Iterable[tuple[str, str, float]],
    queries: Iterable[tuple[str, str]],
) -> list[float]:
    """Return one float per query (source, target): the x in 1 source = x target.

    Each relation (a, b, factor) says 1 a = factor b, and the relations are
    assumed to agree with each other. The answer is NOT_CONVERTIBLE when no
    relations link the two units or when either unit is in no relation. A known
    unit converts to itself with 1.0. An answer above the float range is
    math.inf and one below it is 0.0, whatever happens between the two units.
    Raise ValueError for a name that is not made of English letters and for a
    factor that is not positive and finite as a float.
    """
    graph: dict[str, list[tuple[str, _Scaled]]] = {}
    for a, b, factor in relations:
        _check_name(a)
        _check_name(b)
        scaled = _checked_factor(factor)
        graph.setdefault(a, []).append((b, scaled))
        graph.setdefault(b, []).append((a, _over(_ONE, scaled)))

    # place[u] = (system number, how many u equal one root of that system).
    place: dict[str, tuple[int, _Scaled]] = {}
    for system, root in enumerate(graph):
        if root in place:
            continue
        place[root] = (system, _ONE)
        queue = deque([root])
        while queue:
            unit = queue.popleft()
            amount = place[unit][1]
            for neighbor, factor_to in graph[unit]:
                if neighbor not in place:
                    place[neighbor] = (system, _times(amount, factor_to))
                    queue.append(neighbor)

    answers = []
    for source, target in queries:
        _check_name(source)
        _check_name(target)
        if source not in place or target not in place:
            answers.append(NOT_CONVERTIBLE)
            continue
        source_system, source_amount = place[source]
        target_system, target_amount = place[target]
        if source_system != target_system:
            answers.append(NOT_CONVERTIBLE)
        else:
            answers.append(_to_float(_over(target_amount, source_amount)))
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


# ---------------------------------------------------------------------------
# Practice follow-up: relations and queries arrive in any order.
# ---------------------------------------------------------------------------

class UnitConverter:
    """Accept relations and answer conversions in any order.

    Names, factors and answers follow the rules of convert_queries.
    """

    RELATIVE_TOLERANCE = 1e-9
    """Largest relative gap at which a repeated fact still counts as agreeing."""

    def __init__(self) -> None:
        """Start with no known units."""
        self._parent: dict[str, str] = {}
        # _amount[u] = how many u equal one _parent[u].
        self._amount: dict[str, _Scaled] = {}
        self._size: dict[str, int] = {}

    def add_relation(self, a: str, b: str, factor: float) -> bool:
        """Record 1 a = factor b and return True.

        Return False and change nothing when the relation contradicts what is
        already known. A unit related to itself agrees only with factor 1.
        Raise ValueError for a bad name or factor.
        """
        _check_name(a)
        _check_name(b)
        scaled = _checked_factor(factor)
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
            return self._agrees(scaled, _over(amount_b, amount_a))
        # 1 root_a = amount_a a = amount_a * factor b
        #          = amount_a * factor / amount_b root_b.
        link = _over(_times(amount_a, scaled), amount_b)
        if self._size[root_a] < self._size[root_b]:
            root_a, root_b, link = root_b, root_a, _over(_ONE, link)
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
        return _to_float(_over(target_amount, source_amount))

    def _register(self, unit: str) -> None:
        if unit not in self._parent:
            self._parent[unit] = unit
            self._amount[unit] = _ONE
            self._size[unit] = 1

    def _agrees(self, x: _Scaled, y: _Scaled) -> bool:
        ratio = _to_float(_over(x, y))
        return math.isclose(ratio, 1.0, rel_tol=self.RELATIVE_TOLERANCE)

    def _find(self, unit: str) -> tuple[str, _Scaled]:
        """Return (root, how many unit equal one root) and shorten the path."""
        path = []
        while self._parent[unit] != unit:
            path.append(unit)
            unit = self._parent[unit]
        root = unit
        amount = _ONE
        for node in reversed(path):  # from just below the root downward
            amount = _times(amount, self._amount[node])
            self._parent[node] = root
            self._amount[node] = amount
        return root, amount


if __name__ == "__main__":
    import sys

    print(solve_conversion_text(sys.stdin.read()))
