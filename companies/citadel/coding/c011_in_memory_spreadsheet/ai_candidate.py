"""In-memory spreadsheet with values, formulas and circular reference detection.

Formulas are parsed once into postfix form, and every traversal uses an explicit stack
or queue, so long chains and deep nesting are safe.

- Spreadsheet: computes on every read.
- ReadHeavySpreadsheet: computes on every write, so a read is a lookup.
- WriteHeavySpreadsheet: invalidates on write and computes lazily on read.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from typing import Union


class CycleError(Exception):
    """A formula depends on its own cell, directly or through other cells."""


# ------------------------------------------------------------------ parsing

_DIGITS = frozenset("0123456789")
_NEGATE = "neg"
_IDENTITY = "pos"
_PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, _NEGATE: 3, _IDENTITY: 3}

Token = tuple[str, object]


@dataclass(frozen=True)
class _Formula:
    """A parsed formula: postfix steps and the distinct cells that it reads."""

    steps: tuple[Token, ...]
    refs: tuple[str, ...]


_Content = Union[float, _Formula]
_Result = Union[float, ArithmeticError]


def _starts_name(char: str) -> bool:
    return char == "_" or char.isalpha()


def _continues_name(char: str) -> bool:
    return _starts_name(char) or char in _DIGITS


def _validate_name(name: str) -> None:
    if not isinstance(name, str) or not name:
        raise ValueError(f"invalid cell name: {name!r}")
    if not _starts_name(name[0]) or not all(map(_continues_name, name)):
        raise ValueError(f"invalid cell name: {name!r}")


def _validate_value(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"expected a number, got {value!r}")
    try:
        number = float(value)
    except OverflowError:
        raise ValueError("number is too large for a float") from None
    if not math.isfinite(number):
        raise ValueError("number must be finite")
    return number


def _tokenize(text: str) -> list[Token]:
    """Split a formula into number, cell and symbol tokens."""
    tokens: list[Token] = []
    pos = 0
    while pos < len(text):
        char = text[pos]
        start = pos
        if char.isspace():
            pos += 1
        elif char in _DIGITS or char == ".":
            while pos < len(text) and (text[pos] in _DIGITS or text[pos] == "."):
                pos += 1
            literal = text[start:pos]
            if literal == "." or literal.count(".") > 1:
                raise ValueError(f"invalid number: {literal!r}")
            tokens.append(("num", _validate_value(float(literal))))
        elif _starts_name(char):
            while pos < len(text) and _continues_name(text[pos]):
                pos += 1
            tokens.append(("cell", text[start:pos]))
        elif char in "+-*/()":
            pos += 1
            tokens.append(("sym", char))
        else:
            raise ValueError(f"unexpected character: {char!r}")
    return tokens


def _parse(text: str) -> _Formula:
    """Parse infix text with the shunting-yard algorithm."""
    if not isinstance(text, str):
        raise ValueError("formula must be a string")
    steps: list[Token] = []
    operators: list[str] = []
    expect_operand = True
    for kind, payload in _tokenize(text.strip().removeprefix("=")):
        if kind != "sym":
            if not expect_operand:
                raise ValueError("missing operator between operands")
            steps.append((kind, payload))
            expect_operand = False
        elif payload == "(":
            if not expect_operand:
                raise ValueError("missing operator before '('")
            operators.append("(")
        elif payload == ")":
            if expect_operand:
                raise ValueError("missing operand before ')'")
            while operators and operators[-1] != "(":
                steps.append(("op", operators.pop()))
            if not operators:
                raise ValueError("unbalanced ')'")
            operators.pop()
        elif expect_operand:
            if payload not in ("+", "-"):
                raise ValueError(f"missing operand before {payload!r}")
            operators.append(_NEGATE if payload == "-" else _IDENTITY)
        else:
            symbol = str(payload)
            while (operators and operators[-1] != "("
                   and _PRECEDENCE[operators[-1]] >= _PRECEDENCE[symbol]):
                steps.append(("op", operators.pop()))
            operators.append(symbol)
            expect_operand = True
    if expect_operand:
        raise ValueError("formula is empty or incomplete")
    while operators:
        symbol = operators.pop()
        if symbol == "(":
            raise ValueError("unbalanced '('")
        steps.append(("op", symbol))
    refs = dict.fromkeys(str(payload) for kind, payload in steps if kind == "cell")
    return _Formula(tuple(steps), tuple(refs))


# --------------------------------------------------------------- evaluation

def _lookup(name: str, cells: dict[str, _Content], results: dict[str, _Result]) -> _Result:
    """Return the result of a cell. An unset cell counts as zero."""
    content = cells.get(name, 0.0)
    return results[name] if isinstance(content, _Formula) else content


def _evaluate(formula: _Formula, cells: dict[str, _Content],
              results: dict[str, _Result]) -> _Result:
    """Run the postfix steps and return a number or the arithmetic error."""
    stack: list[float] = []
    for kind, payload in formula.steps:
        if kind == "num":
            stack.append(payload)  # type: ignore[arg-type]
        elif kind == "cell":
            value = _lookup(str(payload), cells, results)
            if isinstance(value, ArithmeticError):
                return value
            stack.append(value)
        elif payload == _NEGATE:
            stack.append(-stack.pop())
        elif payload != _IDENTITY:
            right = stack.pop()
            left = stack.pop()
            if payload == "+":
                stack.append(left + right)
            elif payload == "-":
                stack.append(left - right)
            elif payload == "*":
                stack.append(left * right)
            elif right == 0:
                return ZeroDivisionError("division by zero in formula")
            else:
                stack.append(left / right)
    result = stack.pop()
    if not math.isfinite(result):
        return OverflowError("formula result is too large for a float")
    return result


def _unwrap(result: _Result) -> float:
    """Return a number, or raise the error that the cell holds."""
    if isinstance(result, ArithmeticError):
        raise type(result)(*result.args)
    return result


def _resolve(target: str, cells: dict[str, _Content], results: dict[str, _Result]) -> int:
    """Evaluate target and its missing inputs depth first. Return the evaluation count."""
    count = 0
    stack = [(target, iter(cells[target].refs))]  # type: ignore[union-attr]
    active = {target}
    while stack:
        name, refs = stack[-1]
        for ref in refs:
            if ref in active:
                raise CycleError(f"circular reference through {ref!r}")
            content = cells.get(ref)
            if isinstance(content, _Formula) and ref not in results:
                stack.append((ref, iter(content.refs)))
                active.add(ref)
                break
        else:
            results[name] = _evaluate(cells[name], cells, results)  # type: ignore[arg-type]
            count += 1
            stack.pop()
            active.remove(name)
    return count


# ------------------------------------------------------------- base problem

class Spreadsheet:
    """Computes on every read. Reading a circular formula raises CycleError."""

    def __init__(self) -> None:
        self._cells: dict[str, _Content] = {}
        self._evaluations = 0

    @property
    def formula_evaluations(self) -> int:
        """The number of formula evaluations done so far."""
        return self._evaluations

    def set_cell(self, name: str, value: float) -> None:
        """Store a number in a cell."""
        _validate_name(name)
        self._cells[name] = _validate_value(value)

    def set_formula(self, name: str, formula: str) -> None:
        """Store a formula in a cell."""
        _validate_name(name)
        self._cells[name] = _parse(formula)

    def get_cell(self, name: str) -> float:
        """Return the current value of a cell."""
        _validate_name(name)
        results: dict[str, _Result] = {}
        if isinstance(self._cells.get(name), _Formula):
            self._evaluations += _resolve(name, self._cells, results)
        return _unwrap(_lookup(name, self._cells, results))


# ----------------------------------------------------------------- variants

class _DependencyGraph:
    """Edges from each formula to its inputs, and from each input to its readers."""

    def __init__(self) -> None:
        self._inputs: dict[str, tuple[str, ...]] = {}
        self._readers: dict[str, dict[str, None]] = {}

    def readers(self, name: str) -> tuple[str, ...]:
        """Return the formulas that read this cell directly."""
        return tuple(self._readers.get(name, ()))

    def set_inputs(self, name: str, refs: tuple[str, ...]) -> None:
        """Record the cells that this cell reads."""
        if not refs:
            return
        for ref in self._inputs.pop(name, ()):
            self._readers[ref].pop(name, None)
        self._inputs[name] = refs
        for ref in refs:
            self._readers.setdefault(ref, {})[name] = None

    def downstream(self, name: str) -> list[str]:
        """Return the cell followed by everything that depends on it."""
        order = [name]
        seen = {name}
        queue = deque([name])
        while queue:
            for reader in self.readers(queue.popleft()):
                if reader not in seen:
                    seen.add(reader)
                    order.append(reader)
                    queue.append(reader)
        return order


class _TrackedSpreadsheet:
    """Shared behaviour of the variants that keep results and refuse circular formulas."""

    def __init__(self) -> None:
        self._cells: dict[str, _Content] = {}
        self._results: dict[str, _Result] = {}
        self._graph = _DependencyGraph()
        self._evaluations = 0

    @property
    def formula_evaluations(self) -> int:
        """The number of formula evaluations done so far."""
        return self._evaluations

    def set_cell(self, name: str, value: float) -> None:
        """Store a number in a cell."""
        _validate_name(name)
        self._write(name, _validate_value(value), ())

    def set_formula(self, name: str, formula: str) -> None:
        """Store a formula in a cell, or raise CycleError and change nothing."""
        _validate_name(name)
        parsed = _parse(formula)
        if not set(self._graph.downstream(name)).isdisjoint(parsed.refs):
            raise CycleError(f"formula would make {name!r} depend on itself")
        self._write(name, parsed, parsed.refs)

    def _write(self, name: str, content: _Content, refs: tuple[str, ...]) -> None:
        self._graph.set_inputs(name, refs)
        self._cells[name] = content
        self._results.pop(name, None)
        self._propagate(name)

    def _propagate(self, name: str) -> None:
        raise NotImplementedError


class ReadHeavySpreadsheet(_TrackedSpreadsheet):
    """Variant 1: a write refreshes every affected formula, and a read is a lookup."""

    def get_cell(self, name: str) -> float:
        """Return the current value of a cell."""
        _validate_name(name)
        return _unwrap(_lookup(name, self._cells, self._results))

    def _propagate(self, name: str) -> None:
        for cell in self._graph.downstream(name):
            content = self._cells[cell]
            if isinstance(content, _Formula):
                self._results[cell] = _evaluate(content, self._cells, self._results)
                self._evaluations += 1


class WriteHeavySpreadsheet(_TrackedSpreadsheet):
    """Variant 2: a write drops outdated results, and a read computes what is missing."""

    def get_cell(self, name: str) -> float:
        """Return the current value of a cell."""
        _validate_name(name)
        if isinstance(self._cells.get(name), _Formula) and name not in self._results:
            self._evaluations += _resolve(name, self._cells, self._results)
        return _unwrap(_lookup(name, self._cells, self._results))

    def _propagate(self, name: str) -> None:
        stack = [name]
        while stack:
            for reader in self._graph.readers(stack.pop()):
                if reader in self._results:
                    del self._results[reader]
                    stack.append(reader)


if __name__ == "__main__":
    sheet = Spreadsheet()
    sheet.set_cell("A1", 10)
    sheet.set_cell("B1", 4)
    sheet.set_formula("C1", "A1 + B1 * 2")
    print(sheet.get_cell("C1"))
