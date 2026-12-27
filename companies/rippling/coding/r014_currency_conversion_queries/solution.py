"""r014: currency conversion queries, live rates, conflicts and the maximum amount."""

from __future__ import annotations

import math
import re
from collections import deque
from collections.abc import Iterable, Sequence

NO_PATH = -1.0  # the answer when the target cannot be obtained

_AGREE = 1e-9  # relative difference below which two rates agree
# A relative gain below this is a tie in the one-way maximum. It is far above the
# rounding error of a 10,000-step product, which is about 1e-12.
_TIE = 1e-11

_COUNT = re.compile(r"[0-9]+")
_NUMBER = re.compile(r"[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?")

Rate = tuple[str, str, float]

# A positive number stored as (m, e), meaning m * 2**e. A double alone would
# overflow after about 35 exchanges at a rate of 1e9.
_Scaled = tuple[float, int]
_ONE: _Scaled = math.frexp(1.0)


# ---------- scaled numbers ----------

def _times(a: _Scaled, b: _Scaled) -> _Scaled:
    m, e = math.frexp(a[0] * b[0])
    return m, e + a[1] + b[1]


def _over(a: _Scaled, b: _Scaled) -> _Scaled:
    m, e = math.frexp(a[0] / b[0])
    return m, e + a[1] - b[1]


def _to_float(a: _Scaled) -> float:
    """Raise OverflowError when the value is too large for a double."""
    return math.ldexp(a[0], a[1])


def _more(a: _Scaled, b: _Scaled, margin: float = 0.0) -> bool:
    """Tell whether a > b * (1 + margin), for a small margin."""
    gap = a[1] - b[1]
    if gap not in (0, 1):  # both m values lie in [0.5, 1), so the exponents decide
        return gap > 1
    return math.ldexp(a[0], gap) > b[0] * (1 + margin)


def _agree(a: _Scaled, b: _Scaled) -> bool:
    m, e = _over(a, b)
    return abs(e) <= 2 and math.isclose(math.ldexp(m, e), 1.0, rel_tol=_AGREE)


# ---------- input checks ----------

def _check_code(code: object) -> str:
    if not isinstance(code, str) or not code or any(ch.isspace() for ch in code):
        raise ValueError(f"bad currency code: {code!r}")
    return code


def _check_number(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"expected a number, got {value!r}")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError("the number is too large") from exc
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"expected a finite positive number, got {value!r}")
    return number


def _check_triple(item: object) -> Sequence:
    if not isinstance(item, (list, tuple)) or len(item) != 3:
        raise ValueError(f"expected three items, got {item!r}")
    return item


def _check_rates(rates: Iterable[Sequence]) -> list[Rate]:
    clean = []
    for item in rates:
        a, b, rate = _check_triple(item)
        clean.append((_check_code(a), _check_code(b), _check_number(rate)))
    return clean


# ---------- base problem ----------

def _price_table(rates: list[Rate]) -> dict[str, tuple[int, _Scaled]]:
    """Map each currency to (group id, units of the group's root it buys)."""
    graph: dict[str, list[tuple[str, _Scaled]]] = {}
    for a, b, rate in rates:
        forward = math.frexp(rate)
        graph.setdefault(a, []).append((b, forward))
        graph.setdefault(b, []).append((a, _over(_ONE, forward)))

    table: dict[str, tuple[int, _Scaled]] = {}
    for group, root in enumerate(graph):
        if root in table:
            continue
        table[root] = (group, _ONE)
        queue = deque([root])
        while queue:
            node = queue.popleft()
            price = table[node][1]
            for neighbor, rate in graph[node]:
                if neighbor not in table:
                    # 1 node = `price` roots = `rate` neighbors.
                    table[neighbor] = (group, _over(price, rate))
                    queue.append(neighbor)
    return table


def convert_queries(
    rates: Iterable[Sequence], queries: Iterable[Sequence]
) -> list[float]:
    """Return the target amount for each query (amount, source, target).

    A rate (A, B, r) means that 1 A buys r B and 1 B buys 1 / r A. The answer is
    -1.0 when a currency is unknown or the target cannot be reached.
    Raise ValueError for malformed input.
    """
    table = _price_table(_check_rates(rates))
    answers = []
    for item in queries:
        amount, source, target = _check_triple(item)
        money = math.frexp(_check_number(amount))
        start = table.get(_check_code(source))
        end = table.get(_check_code(target))
        if start is None or end is None or start[0] != end[0]:
            answers.append(NO_PATH)
        else:
            answers.append(_to_float(_times(money, _over(start[1], end[1]))))
    return answers


def _format(answer: float) -> str:
    if answer == NO_PATH:
        return "-1"
    whole, _, decimals = f"{answer:.10f}".partition(".")
    return f"{whole}.{decimals.rstrip('0') or '0'}"


def solve(text: str) -> str:
    """Read the text format and return the output lines joined by newlines."""
    lines = [line.split() for line in text.splitlines() if line.strip()]

    def read_block(start: int) -> tuple[list[list[str]], int]:
        """Read a count line and that many lines of three words."""
        if start >= len(lines) or len(lines[start]) != 1:
            raise ValueError("expected a line with one count")
        if not _COUNT.fullmatch(lines[start][0]):
            raise ValueError("a count must use the digits 0 to 9")
        count = int(lines[start][0])
        block = lines[start + 1 : start + 1 + count]
        if count < 1 or len(block) != count or any(len(row) != 3 for row in block):
            raise ValueError("the lines do not match the count")
        return block, start + 1 + count

    def number(word: str) -> float:
        if not _NUMBER.fullmatch(word):
            raise ValueError(f"bad number: {word!r}")
        return float(word)

    rate_rows, position = read_block(0)
    query_rows, position = read_block(position)
    if position != len(lines):
        raise ValueError("there are extra lines after the queries")
    rates = [(a, b, number(rate)) for a, b, rate in rate_rows]
    queries = [(number(amount), a, b) for amount, a, b in query_rows]
    return "\n".join(_format(answer) for answer in convert_queries(rates, queries))


# ---------- variant 1: rates keep arriving ----------

class RateBook:
    """Accept new two-way rates and answer conversions in any order."""

    def __init__(self) -> None:
        self._parent: dict[str, str] = {}
        self._price: dict[str, _Scaled] = {}  # units of the parent that 1 unit buys
        self._size: dict[str, int] = {}

    def _find(self, code: str) -> tuple[str, _Scaled]:
        """Return (root, units of the root that 1 unit of code buys)."""
        if code not in self._parent:
            return code, _ONE
        path = []
        node = code
        while self._parent[node] != node:
            path.append(node)
            node = self._parent[node]
        root, price = node, _ONE
        # Go from the root side back, so each price is final when it is used.
        for node in reversed(path):
            price = _times(self._price[node], price)
            self._parent[node] = root
            self._price[node] = price
        return root, price

    def add_rate(self, source: str, target: str, rate: float) -> bool:
        """Record that 1 source buys `rate` target, and the reverse.

        Return True when the rate adds information and False when earlier rates
        already implied it. Raise ValueError when the rate is malformed or
        conflicts with earlier rates. A rate that raises changes nothing.
        """
        _check_code(source)
        _check_code(target)
        stated = math.frexp(_check_number(rate))
        a_root, a_price = self._find(source)
        b_root, b_price = self._find(target)
        if a_root == b_root:
            if not _agree(_over(a_price, b_price), stated):
                raise ValueError(f"{source} to {target} at {rate} conflicts with earlier rates")
            is_new = source not in self._parent  # only a first "A A 1" gets here
            self._register(source)
            return is_new
        self._register(source)
        self._register(target)
        # 1 source = stated targets = stated * b_price of b_root, and
        # 1 source = a_price of a_root. Divide to price a_root in b_root.
        root_price = _over(_times(stated, b_price), a_price)
        if self._size[a_root] <= self._size[b_root]:
            self._attach(a_root, b_root, root_price)
        else:
            self._attach(b_root, a_root, _over(_ONE, root_price))
        return True

    def convert(self, amount: float, source: str, target: str) -> float:
        """Return the target amount, or -1.0 when it cannot be obtained so far."""
        money = math.frexp(_check_number(amount))
        _check_code(source)
        _check_code(target)
        if source not in self._parent or target not in self._parent:
            return NO_PATH
        a_root, a_price = self._find(source)
        b_root, b_price = self._find(target)
        if a_root != b_root:
            return NO_PATH
        return _to_float(_times(money, _over(a_price, b_price)))

    def _register(self, code: str) -> None:
        if code not in self._parent:
            self._parent[code] = code
            self._price[code] = _ONE
            self._size[code] = 1

    def _attach(self, child: str, root: str, price: _Scaled) -> None:
        self._parent[child] = root
        self._price[child] = price
        self._size[root] += self._size.pop(child)


# ---------- variant 2: conflicting rates ----------

def find_conflict(rates: Iterable[Sequence]) -> int | None:
    """Return the index of the first rate that disagrees with earlier ones.

    Return None when all of them agree. Raise ValueError for malformed input.
    """
    book = RateBook()
    # All input is checked first, so an error below can only mean a conflict.
    for index, (a, b, rate) in enumerate(_check_rates(rates)):
        try:
            book.add_rate(a, b, rate)
        except ValueError:
            return index
    return None


# ---------- follow-up 1: the largest amount ----------

def _reach(pairs: Iterable[tuple[str, str]], start: str) -> dict[str, int]:
    """Map each currency reachable from start to its place in BFS order."""
    graph: dict[str, list[str]] = {}
    for a, b in pairs:
        graph.setdefault(a, []).append(b)
    order = {start: 0}
    queue = deque([start])
    while queue:
        for neighbor in graph.get(queue.popleft(), ()):
            if neighbor not in order:
                order[neighbor] = len(order)
                queue.append(neighbor)
    return order


def _useful_rates(
    rates: list[Rate], source: str, target: str, two_way: bool
) -> tuple[list[Rate], dict[str, int]] | None:
    """Keep the rates that lie on some source-to-target chain.

    Return them with the BFS order from source, or None when there is no chain.
    """
    if not any(source in (a, b) for a, b, _ in rates):
        return None  # an unknown source gives -1, even when it equals the target
    forward = [(a, b) for a, b, _ in rates]
    backward = [(b, a) for a, b in forward]
    from_source = _reach(forward + backward if two_way else forward, source)
    if target not in from_source:
        return None
    to_target = _reach(forward + backward if two_way else backward, target)
    kept = [row for row in rates if row[0] in from_source and row[1] in to_target]
    return kept, from_source


def max_amount(
    rates: Iterable[Sequence],
    amount: float,
    source: str,
    target: str,
    two_way: bool = True,
) -> float:
    """Return the most target obtainable when each currency is held at most once.

    Return -1.0 when a currency is unknown or the target cannot be reached.
    Rates also work backward at 1 / rate only when two_way is True.
    """
    clean = _check_rates(rates)
    money = _check_number(amount)
    _check_code(source)
    _check_code(target)
    useful = _useful_rates(clean, source, target, two_way)
    if useful is None:
        return NO_PATH
    if source == target:
        return money
    kept, _ = useful
    if two_way and find_conflict(kept) is None:
        return convert_queries(kept, [(money, source, target)])[0]

    # best[a][b] is the best single exchange from a to b.
    best: dict[str, dict[str, _Scaled]] = {}

    def offer(a: str, b: str, rate: _Scaled) -> None:
        row = best.setdefault(a, {})
        if b not in row or _more(rate, row[b]):
            row[b] = rate

    for a, b, rate in kept:
        scaled = math.frexp(rate)
        offer(a, b, scaled)
        if two_way:
            offer(b, a, _over(_ONE, scaled))

    # Backtracking with an explicit stack, so a long chain cannot hit the
    # recursion limit. held is the current chain, and totals its running amounts.
    result: _Scaled | None = None
    held = [source]
    on_chain = {source}
    totals = [math.frexp(money)]
    choices = [iter(best[source].items())]
    while choices:
        step = next(choices[-1], None)
        if step is None:  # every choice here was tried, so undo this currency
            choices.pop()
            totals.pop()
            on_chain.remove(held.pop())
            continue
        code, rate = step
        if code in on_chain:
            continue
        total = _times(totals[-1], rate)
        if code == target:
            if result is None or _more(total, result):
                result = total
            continue
        held.append(code)
        on_chain.add(code)
        totals.append(total)
        choices.append(iter(best.get(code, {}).items()))
    assert result is not None  # the target is reachable, so some chain ends there
    return _to_float(result)


def _has_loop(parent: list[int]) -> bool:
    """Tell whether following parent indices ever returns to the same place."""
    stamp = [-1] * len(parent)
    for start in range(len(parent)):
        node = start
        while node != -1 and stamp[node] == -1:
            stamp[node] = start
            node = parent[node]
        if node != -1 and stamp[node] == start:
            return True
    return False


def max_amount_with_reuse(
    rates: Iterable[Sequence],
    amount: float,
    source: str,
    target: str,
    two_way: bool = True,
) -> float:
    """Return the most target obtainable when currencies may be held repeatedly.

    Return math.inf when there is no upper limit, and -1.0 when a currency is
    unknown or the target cannot be reached. Rates also work backward at
    1 / rate only when two_way is True.
    """
    clean = _check_rates(rates)
    money = _check_number(amount)
    _check_code(source)
    _check_code(target)
    useful = _useful_rates(clean, source, target, two_way)
    if useful is None:
        return NO_PATH
    kept, order = useful
    if two_way:
        # A conflict closes a loop whose product is not 1. One of its two
        # directions gains, and everything in the group is connected both ways.
        if find_conflict(kept) is not None:
            return math.inf
        return convert_queries(kept, [(money, source, target)])[0]

    # Bellman-Ford that maximizes a product. Scanning in BFS order lets one round
    # carry a value along many edges. Summing logarithms would also work on paper,
    # but its rounding error grows with the size of the running total.
    kept.sort(key=lambda row: order[row[0]])
    edges = [(order[a], order[b], math.frexp(rate)) for a, b, rate in kept]
    most: list[_Scaled | None] = [None] * len(order)
    most[order[source]] = math.frexp(money)
    parent = [-1] * len(order)
    used_rate = [_ONE] * len(order)
    changed = True
    while changed:
        changed = False
        for u, v, rate in edges:
            have, old = most[u], most[v]
            if have is None:
                continue
            new = _times(have, rate)
            if old is None or _more(new, old, _TIE):
                most[v], parent[v], used_rate[v] = new, u, rate
                changed = True
        # A loop of parents can form only from exchanges that gain in total.
        if changed and _has_loop(parent):
            return math.inf

    # Multiply along the parents, because an entry may lag behind its parent by a tie.
    result = math.frexp(money)
    node = order[target]
    while node != order[source]:
        result = _times(result, used_rate[node])
        node = parent[node]
    return _to_float(result)


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
