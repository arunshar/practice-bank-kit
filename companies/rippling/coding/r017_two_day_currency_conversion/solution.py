"""r017: Largest amount after two days of currency conversions.

A pair (a, b) with rate r means that 1 unit of a buys r units of b.
"""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Sequence

Pair = Sequence[str]
Day = tuple[Sequence[Pair], Sequence[float]]

# A round trip that gains no more than about this share counts as break-even.
_BREAK_EVEN_TOLERANCE = 1e-9


# ---------------------------------------------------------------- validation

def _check_name(name: object) -> None:
    if not isinstance(name, str) or not name:
        raise ValueError(f"a currency must be a non-empty string, got {name!r}")


def _check_day(pairs: Sequence[Pair], rates: Sequence[float]) -> None:
    if len(pairs) != len(rates):
        raise ValueError("pairs and rates must have the same length")
    for pair, rate in zip(pairs, rates):
        # A set has no order and a string is not a pair, so only lists and tuples pass.
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError(f"a pair needs exactly two currencies, got {pair!r}")
        source, target = pair
        _check_name(source)
        _check_name(target)
        if isinstance(rate, bool) or not isinstance(rate, (int, float)):
            raise ValueError(f"a rate must be a number, got {rate!r}")
        try:
            usable = 0 < float(rate) < math.inf
        except OverflowError:  # an int such as 10**400 does not fit in a float
            usable = False
        if not usable:
            raise ValueError(f"a rate must be a float-sized number above zero")
        if source == target and rate != 1:
            raise ValueError(f"{source!r} to itself must have rate 1.0")


# ------------------------------------------------------- two-way day helpers

def _two_way_graph(
    pairs: Sequence[Pair], rates: Sequence[float]
) -> dict[str, list[tuple[str, float]]]:
    """Adjacency lists with every pair stored in both directions."""
    graph: dict[str, list[tuple[str, float]]] = {}
    for (source, target), rate in zip(pairs, rates):
        graph.setdefault(source, []).append((target, rate))
        graph.setdefault(target, []).append((source, 1.0 / rate))
    return graph


def _explore(
    graph: dict[str, list[tuple[str, float]]], start: str
) -> tuple[dict[str, float], dict[str, str]]:
    """Breadth-first search from start.

    The first result maps each reachable currency to its units per 1.0 start.
    The second maps each reached currency to the one before it on the path.
    """
    amount = {start: 1.0}
    previous: dict[str, str] = {}
    queue = deque([start])
    while queue:
        currency = queue.popleft()
        for neighbor, rate in graph.get(currency, ()):
            if neighbor not in amount:  # a consistent day needs one visit
                amount[neighbor] = amount[currency] * rate
                previous[neighbor] = currency
                queue.append(neighbor)
    return amount, previous


# -------------------------------------------------------------- base problem

def max_amount(
    initial: str,
    pairs1: Sequence[Pair],
    rates1: Sequence[float],
    pairs2: Sequence[Pair],
    rates2: Sequence[float],
) -> float:
    """Return the largest amount of `initial` you can hold after day 2.

    You start with 1.0 unit of `initial`. Every pair also works in reverse at
    1 / rate, and the rates within one day agree with each other.
    Raise ValueError for bad input.
    """
    _check_name(initial)
    _check_day(pairs1, rates1)
    _check_day(pairs2, rates2)
    day1, _ = _explore(_two_way_graph(pairs1, rates1), initial)
    day2, _ = _explore(_two_way_graph(pairs2, rates2), initial)
    # day2[c] is units of c per 1.0 initial, so dividing by it converts back.
    # `initial` is in both maps with 1.0, so doing nothing is included.
    return max(day1[c] / day2[c] for c in day1 if c in day2)


# ------------------------------------------------------------------ variants

def _amounts_after_one_way_day(
    logs: dict[str, float],
    unbounded: set[str],
    pairs: Sequence[Pair],
    rates: Sequence[float],
) -> tuple[dict[str, float], set[str]]:
    """Carry the best log-amounts and the unbounded currencies over one day."""
    edges = [(a, b, math.log(rate)) for (a, b), rate in zip(pairs, rates)]
    best = dict(logs)
    currencies = set(best) | {name for pair in pairs for name in pair}

    # Bellman-Ford for the largest sum of logs. Without a gaining loop, a best
    # path visits each currency at most once, so n - 1 rounds are enough.
    for _ in range(len(currencies) - 1):
        changed = False
        for source, target, gain in edges:
            if source in best:
                candidate = best[source] + gain
                if candidate > best.get(target, -math.inf):
                    best[target] = candidate
                    changed = True
        if not changed:
            break

    # A pair that still gives a real improvement is fed by a gaining loop.
    endless = set(unbounded)
    for source, target, gain in edges:
        if source in best and best[source] + gain > best[target] + _BREAK_EVEN_TOLERANCE:
            endless.add(target)

    # Everything that an endless currency can reach is endless too.
    graph: dict[str, list[str]] = {}
    for source, target, _ in edges:
        graph.setdefault(source, []).append(target)
    stack = list(endless)
    while stack:
        for target in graph.get(stack.pop(), ()):
            if target not in endless:
                endless.add(target)
                stack.append(target)
    return {c: v for c, v in best.items() if c not in endless}, endless


def max_amount_one_way(
    initial: str,
    pairs1: Sequence[Pair],
    rates1: Sequence[float],
    pairs2: Sequence[Pair],
    rates2: Sequence[float],
) -> float:
    """Return the largest final amount of `initial` when no pair is reversible.

    A pair works only in its listed direction, and the rates within a day may
    disagree. Return math.inf when the amount can grow without limit.
    Raise ValueError for bad input.
    """
    _check_name(initial)
    _check_day(pairs1, rates1)
    _check_day(pairs2, rates2)
    logs, unbounded = _amounts_after_one_way_day({initial: 0.0}, set(), pairs1, rates1)
    logs, unbounded = _amounts_after_one_way_day(logs, unbounded, pairs2, rates2)
    return math.inf if initial in unbounded else math.exp(logs[initial])


def max_amount_many_days(
    initial: str, days: Sequence[Day], target: str | None = None
) -> float:
    """Return the largest amount of `target` you can hold after the last day.

    Each day is a (pairs, rates) tuple with the rules of the base problem, and
    the days happen in order. `target` defaults to `initial`. Return 0.0 when
    `target` cannot be reached. Raise ValueError for bad input.
    """
    _check_name(initial)
    if target is None:
        target = initial
    _check_name(target)
    for pairs, rates in days:
        _check_day(pairs, rates)

    # best[c] is the most c you could hold now. The entries are alternatives.
    best = {initial: 1.0}
    for pairs, rates in days:
        graph = _two_way_graph(pairs, rates)
        after: dict[str, float] = {}
        for anchor in best:
            if anchor in after:
                continue  # its group was already handled
            units, _ = _explore(graph, anchor)
            # Compare all holdings of the group in units of the anchor.
            worth = max(best[c] / units[c] for c in units if c in best)
            for currency, per_anchor in units.items():
                after[currency] = worth * per_anchor
        best = after
    return best.get(target, 0.0)


def best_plan(
    initial: str,
    pairs1: Sequence[Pair],
    rates1: Sequence[float],
    pairs2: Sequence[Pair],
    rates2: Sequence[float],
) -> tuple[float, list[tuple[int, str, str]]]:
    """Return the base problem's best amount and conversions that reach it.

    Each conversion is (day, from_currency, to_currency) with day 1 or 2, in
    the order you make them. Any best plan is fine. Return (1.0, []) when no
    plan gains more than _BREAK_EVEN_TOLERANCE. Raise ValueError for bad input.
    """
    _check_name(initial)
    _check_day(pairs1, rates1)
    _check_day(pairs2, rates2)
    day1, previous1 = _explore(_two_way_graph(pairs1, rates1), initial)
    day2, previous2 = _explore(_two_way_graph(pairs2, rates2), initial)
    overnight = max((c for c in day1 if c in day2), key=lambda c: day1[c] / day2[c])
    amount = day1[overnight] / day2[overnight]
    if amount <= 1.0 + _BREAK_EVEN_TOLERANCE:
        return 1.0, []

    plan: list[tuple[int, str, str]] = []
    current = overnight
    while current != initial:  # walk back to the start, then reverse
        plan.append((1, previous1[current], current))
        current = previous1[current]
    plan.reverse()
    current = overnight
    while current != initial:  # the day 2 search already points home
        plan.append((2, current, previous2[current]))
        current = previous2[current]
    return amount, plan


def rates_agree(
    pairs: Sequence[Pair], rates: Sequence[float], tolerance: float = 1e-9
) -> bool:
    """Return True when one day's two-way rates agree with each other.

    They agree when any two ways to convert between the same two currencies
    give the same amount, up to the relative `tolerance`.
    Raise ValueError for bad input.
    """
    _check_day(pairs, rates)
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance must be finite and not negative")
    graph = _two_way_graph(pairs, rates)
    units: dict[str, float] = {}
    for currency in graph:
        if currency not in units:
            units.update(_explore(graph, currency)[0])
    return all(
        math.isclose(units[a] * rate, units[b], rel_tol=tolerance)
        for (a, b), rate in zip(pairs, rates)
    )


def max_amount_every_start(
    pairs1: Sequence[Pair],
    rates1: Sequence[float],
    pairs2: Sequence[Pair],
    rates2: Sequence[float],
) -> dict[str, float]:
    """Return the base problem's answer for every currency listed on any day.

    The key is the starting currency. Raise ValueError for bad input.
    """
    _check_day(pairs1, rates1)
    _check_day(pairs2, rates2)
    names = {name for pair in (*pairs1, *pairs2) for name in pair}

    def label(graph: dict[str, list[tuple[str, float]]]) -> dict[str, tuple[str, float]]:
        """Give each currency its group's anchor and its units per anchor."""
        labels: dict[str, tuple[str, float]] = {}
        for name in names:
            if name not in labels:
                for member, units in _explore(graph, name)[0].items():
                    labels[member] = (name, units)
        return labels

    label1 = label(_two_way_graph(pairs1, rates1))
    label2 = label(_two_way_graph(pairs2, rates2))
    # A useful overnight currency shares both groups with the start, so one
    # maximum per (day 1 group, day 2 group) serves every start in it.
    ratio = {c: label1[c][1] / label2[c][1] for c in names}
    best: dict[tuple[str, str], float] = {}
    for c in names:
        key = (label1[c][0], label2[c][0])
        best[key] = max(best.get(key, 0.0), ratio[c])
    return {c: best[label1[c][0], label2[c][0]] / ratio[c] for c in names}
