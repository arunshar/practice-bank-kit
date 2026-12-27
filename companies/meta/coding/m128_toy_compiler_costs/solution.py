"""Practice solution for m128. Standard library only."""
import re
from fractions import Fraction
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, Union

_OPERATORS = ("+", "-", "*", "/", "=")
# Claimed by the source. The tests in the real round are the authority.
_CLAIMED_COSTS = {"+": 1, "-": 1, "*": 5, "/": 5, "=": 1}
_DIGITS = "0123456789"

Number = Union[int, Fraction]
_Line = Tuple[str, Optional[str], List[str]]  # target, operator, operands


def _is_literal(token: str) -> bool:
    return token != "" and all(ch in _DIGITS for ch in token)


def _parse(text: str) -> List[_Line]:
    lines: List[_Line] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip():
            continue
        sides = raw.replace("\u2212", "-").split("=")
        if len(sides) != 2:
            raise ValueError(f"line {number}: expected exactly one '='")
        target = sides[0].strip()
        # Splitting on a captured group keeps the operator in the result.
        parts = [p.strip() for p in re.split(r"([-+*/])", sides[1])]
        if len(parts) not in (1, 3):
            raise ValueError(f"line {number}: expected at most one operator")
        operands = parts[0::2]
        if not target.isidentifier():
            raise ValueError(f"line {number}: bad target {target!r}")
        for item in operands:
            if not (item.isidentifier() or _is_literal(item)):
                raise ValueError(f"line {number}: bad operand {item!r}")
        lines.append((target, parts[1] if len(parts) == 3 else None, operands))
    return lines


def _names(operands: Iterable[str]) -> List[str]:
    return [item for item in operands if not _is_literal(item)]


def _line_cost(op: Optional[str], costs: Mapping[str, Number]) -> Number:
    needed = ["="] if op is None else ["=", op]
    for symbol in needed:
        if symbol not in costs or costs[symbol] < 0:
            raise ValueError(f"missing or negative cost for {symbol!r}")
    return sum(costs[symbol] for symbol in needed)


def program_cost(text: str, costs: Optional[Mapping[str, Number]] = None) -> Tuple[Number, int]:
    """Return (total time, memory units) for the program text."""
    table = _CLAIMED_COSTS if costs is None else costs
    time: Number = 0
    seen = set()
    for target, op, operands in _parse(text):
        time += _line_cost(op, table)
        seen.add(target)
        seen.update(_names(operands))
    return time, len(seen)


def extract_time_and_mem_cost(instruction_file: str) -> Tuple[Number, int]:
    """Return (total time, memory units) for the program stored at the path."""
    with open(instruction_file, encoding="utf-8-sig") as handle:  # drops a byte order mark
        return program_cost(handle.read())


def operator_counts(text: str) -> Dict[str, int]:
    """Return how often each of + - * / = appears in the program."""
    counts = dict.fromkeys(_OPERATORS, 0)
    for _, op, _ in _parse(text):
        counts["="] += 1
        if op is not None:
            counts[op] += 1
    return counts


def _reduce(samples: Sequence[Tuple[str, Number]]) -> List[Tuple[int, List[Fraction]]]:
    """Bring the equations (counts . costs = total) to reduced row echelon form."""
    width = len(_OPERATORS)
    rows = []
    for text, total in samples:
        counts = operator_counts(text)
        rows.append([Fraction(counts[s]) for s in _OPERATORS] + [Fraction(total)])
    pivots: List[Tuple[int, List[Fraction]]] = []
    for column in range(width):
        found = next((r for r in rows if r[column] != 0), None)
        if found is None:
            continue
        rows.remove(found)
        pivot = [v / found[column] for v in found]
        rows = [[a - r[column] * b for a, b in zip(r, pivot)] for r in rows]
        pivots = [(c, [a - r[column] * b for a, b in zip(r, pivot)]) for c, r in pivots]
        pivots.append((column, pivot))
    # A leftover row reads 0 = right-hand side, so that side must be 0.
    if any(r[width] != 0 for r in rows):
        raise ValueError("the samples contradict each other")
    return pivots


def _plain(value: Fraction) -> Number:
    return int(value) if value.denominator == 1 else value


def infer_costs(samples: Sequence[Tuple[str, Number]]) -> Dict[str, Number]:
    """Return {operator: cost} for every cost that the samples fix to one value."""
    fixed = {}
    for column, row in _reduce(samples):
        # The cost is fixed only if its row involves no other unknown.
        if all(v == 0 for i, v in enumerate(row[:-1]) if i != column):
            if row[-1] < 0:
                raise ValueError("the samples force a negative cost")
            fixed[_OPERATORS[column]] = _plain(row[-1])
    return fixed


def predict_time(samples: Sequence[Tuple[str, Number]], text: str) -> Optional[Number]:
    """Return the time of the program if the samples fix it, else None."""
    infer_costs(samples)  # rejects contradictions and negative fixed costs
    counts = operator_counts(text)
    rest = [Fraction(counts[s]) for s in _OPERATORS]
    total = Fraction(0)
    for column, row in _reduce(samples):
        factor = rest[column]
        rest = [a - factor * b for a, b in zip(rest, row[:-1])]
        total += factor * row[-1]
    if any(rest):
        return None
    if total < 0:
        raise ValueError("the samples force a negative time")
    return _plain(total)


def earliest_finish_time(text: str, costs: Mapping[str, Number]) -> Number:
    """Return the earliest time all lines can be done with unlimited units."""
    ready: Dict[str, Number] = {}  # name -> finish time of its latest definition
    latest: Number = 0
    for target, op, operands in _parse(text):
        start = max((ready.get(n, 0) for n in _names(operands)), default=0)
        ready[target] = start + _line_cost(op, costs)
        latest = max(latest, ready[target])
    return latest


def peak_values_held(text: str) -> int:
    """Return the largest number of values that must be held at once."""
    needed: set = set()  # names still to be read below the current point
    peak = 0
    for target, _, operands in reversed(_parse(text)):
        # The added one also counts the result of the last line, which nothing reads.
        peak = max(peak, len(needed) + (target not in needed))
        needed.discard(target)
        needed.update(_names(operands))
        peak = max(peak, len(needed))
    return peak
