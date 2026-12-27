"""Cost extraction for a toy straight-line compiler, with cost inference.

Each sample program gives one linear equation in the five operator costs.
The equations are solved exactly with fractions.
"""
import re
from fractions import Fraction
from typing import Dict, List, Mapping, Optional, Sequence, Tuple, Union

Number = Union[int, Fraction]
Instruction = Tuple[str, Optional[str], List[str]]

OPERATORS = ("+", "-", "*", "/", "=")
DEFAULT_COSTS: Dict[str, Number] = {"+": 1, "-": 1, "*": 5, "/": 5, "=": 1}

_WORD = r"([^-+*/=\s]+)"
_LINE = re.compile(rf"\s*{_WORD}\s*=\s*{_WORD}\s*(?:([-+*/])\s*{_WORD}\s*)?")
_LITERAL = re.compile(r"[0-9]+")


def _is_operand(word: str) -> bool:
    return word.isidentifier() or _LITERAL.fullmatch(word) is not None


def _parse(text: str) -> List[Instruction]:
    program: List[Instruction] = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        match = _LINE.fullmatch(line.replace("\u2212", "-"))
        if match is None:
            raise ValueError(f"line {number}: cannot parse {line!r}")
        target, left, op, right = match.groups()
        operands = [left] if op is None else [left, right]
        if not (target.isidentifier() and all(map(_is_operand, operands))):
            raise ValueError(f"line {number}: bad name or literal in {line!r}")
        program.append((target, op, operands))
    return program


def _variables(operands: List[str]) -> List[str]:
    return [item for item in operands if not item[0].isdigit()]


def _instruction_cost(op: Optional[str], costs: Mapping[str, Number]) -> Number:
    total: Number = 0
    for symbol in ("=",) if op is None else ("=", op):
        if symbol not in costs or costs[symbol] < 0:
            raise ValueError(f"missing or negative cost for {symbol!r}")
        total += costs[symbol]
    return total


def program_cost(text: str, costs: Optional[Mapping[str, Number]] = None) -> Tuple[Number, int]:
    """Return (total time, memory units) for the program text."""
    table = DEFAULT_COSTS if costs is None else costs
    time: Number = 0
    names = set()
    for target, op, operands in _parse(text):
        time += _instruction_cost(op, table)
        names.add(target)
        names.update(_variables(operands))
    return time, len(names)


def extract_time_and_mem_cost(instruction_file: str) -> Tuple[Number, int]:
    """Return (total time, memory units) for the program in the file."""
    with open(instruction_file, encoding="utf-8-sig") as handle:
        return program_cost(handle.read())


def operator_counts(text: str) -> Dict[str, int]:
    """Count each operator, including the assignment on every line."""
    counts = {symbol: 0 for symbol in OPERATORS}
    for _, op, _ in _parse(text):
        counts["="] += 1
        if op:
            counts[op] += 1
    return counts


def _as_number(value: Fraction) -> Number:
    return value.numerator if value.denominator == 1 else value


def _row_reduce(matrix: List[List[Fraction]], width: int) -> List[int]:
    """Reduce the augmented matrix in place and return the pivot columns."""
    pivot_columns: List[int] = []
    rank = 0
    for col in range(width):
        pivot = next((r for r in range(rank, len(matrix)) if matrix[r][col]), None)
        if pivot is None:
            continue
        matrix[rank], matrix[pivot] = matrix[pivot], matrix[rank]
        lead = matrix[rank][col]
        matrix[rank] = [value / lead for value in matrix[rank]]
        for r in range(len(matrix)):
            factor = matrix[r][col]
            if r != rank and factor:
                matrix[r] = [a - factor * b for a, b in zip(matrix[r], matrix[rank])]
        pivot_columns.append(col)
        rank += 1
    return pivot_columns


def infer_costs(samples: Sequence[Tuple[str, Number]]) -> Dict[str, Number]:
    """Return every operator cost that the samples determine uniquely."""
    width = len(OPERATORS)
    matrix = []
    for text, total in samples:
        counts = operator_counts(text)
        matrix.append([Fraction(counts[s]) for s in OPERATORS] + [Fraction(total)])
    pivot_columns = _row_reduce(matrix, width)

    if any(row[width] for row in matrix[len(pivot_columns):]):
        raise ValueError("inconsistent samples")

    free = [c for c in range(width) if c not in pivot_columns]
    costs: Dict[str, Number] = {}
    for row, col in zip(matrix, pivot_columns):
        if any(row[c] for c in free):
            continue
        if row[width] < 0:
            raise ValueError("samples imply a negative cost")
        costs[OPERATORS[col]] = _as_number(row[width])
    return costs


def predict_time(samples: Sequence[Tuple[str, Number]], text: str) -> Optional[Number]:
    """Return the time of the program, or None if it cannot be determined."""
    costs = infer_costs(samples)
    total = Fraction(0)
    for symbol, count in operator_counts(text).items():
        if count == 0:
            continue
        if symbol not in costs:
            return None
        total += count * costs[symbol]
    return _as_number(total)


def earliest_finish_time(text: str, costs: Mapping[str, Number]) -> Number:
    """Return the critical path length with unlimited parallel units."""
    finish: Dict[str, Number] = {}
    longest: Number = 0
    for target, op, operands in _parse(text):
        start = max((finish.get(name, 0) for name in _variables(operands)), default=0)
        done = start + costs.get("=", 0) + costs.get(op, 0)
        finish[target] = done
        longest = max(longest, done)
    return longest


def peak_values_held(text: str) -> int:
    """Return the fewest storage slots needed to run the lines in order."""
    program = _parse(text)
    if not program:
        return 0
    live = {program[-1][0]}
    peak = len(live)
    for target, _, operands in reversed(program):
        live.discard(target)
        live.update(_variables(operands))
        peak = max(peak, len(live))
    return peak
