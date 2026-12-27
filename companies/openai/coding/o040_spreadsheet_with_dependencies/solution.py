"""o040: OpenSheet, a spreadsheet with values, formulas and cell dependencies.

OpenSheet, ReadHeavySheet and WriteHeavySheet share one interface: set_cell,
set_formula and get_cell. evaluate_sheet returns the results of a whole sheet.
"""
# Every graph walk and the formula parser are iterative, so a chain of 20,000 cells or
# 20,000 nested parentheses does not reach Python's recursion limit.
from __future__ import annotations

import math
import re
from collections import deque
from typing import Iterator, Mapping, Union


class CycleError(Exception):
    """A formula depends on its own cell, directly or through other cells."""


# ---------------------------------------------------------------- validation

_DIGITS = "0123456789"  # str.isdigit would also accept other scripts and superscripts


_COLUMN_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_NAME = re.compile(r"[A-Z]+[1-9][0-9]*")  # a column label, then a row number from 1


def _check_name(name: str) -> None:
    if not isinstance(name, str) or not _NAME.fullmatch(name):
        raise ValueError(f"bad cell name: {name!r}")


def _check_number(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"a cell value must be an int or a float, got {value!r}")
    try:
        number = float(value)
    except OverflowError:
        raise ValueError("the value is too large for a float") from None
    if not math.isfinite(number):
        raise ValueError("a cell value must be finite")
    return number


# ---------------------------------------------------------------- formulas

_NEGATE = "neg"
_KEEP_SIGN = "pos"
_PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, _NEGATE: 3, _KEEP_SIGN: 3}

# A cell's result is a number, or the arithmetic error that a read must raise.
_Outcome = Union[float, ArithmeticError]


class _Formula:
    """A parsed formula: postfix steps, plus each referenced cell listed once."""

    __slots__ = ("steps", "refs")

    def __init__(self, text: str) -> None:
        self.steps: list[tuple[str, object]] = _to_postfix(text)
        # dict.fromkeys drops repeats, so "A1 * A1" is a single edge of the graph.
        self.refs: tuple[str, ...] = tuple(dict.fromkeys(
            str(payload) for kind, payload in self.steps if kind == "cell"))


def _tokens(text: str) -> Iterator[tuple[str, object]]:
    """Yield ("num", float), ("cell", name) and ("sym", character) tokens."""
    i = 0
    while i < len(text):
        char = text[i]
        if char.isspace():
            i += 1
            continue
        start = i
        if char in _DIGITS or char == ".":
            while i < len(text) and (text[i] in _DIGITS or text[i] == "."):
                i += 1
            literal = text[start:i]
            if literal.count(".") > 1 or literal == ".":
                raise ValueError(f"bad number: {literal!r}")
            yield "num", _check_number(float(literal))
        elif char in _COLUMN_LETTERS:
            while i < len(text) and (text[i] in _COLUMN_LETTERS or text[i] in _DIGITS):
                i += 1
            _check_name(text[start:i])
            yield "cell", text[start:i]
        elif char in "+-*/()":
            i += 1
            yield "sym", char
        else:
            raise ValueError(f"unexpected character {char!r} in the formula")


def _to_postfix(text: str) -> list[tuple[str, object]]:
    """Turn infix text into postfix steps with an operator stack (shunting-yard)."""
    if not isinstance(text, str):
        raise ValueError("a formula must be a string")
    text = text.strip()
    if text.startswith("="):
        text = text[1:]

    steps: list[tuple[str, object]] = []
    operators: list[str] = []
    want_operand = True  # True where a number, a cell, a sign or "(" may come next
    for kind, payload in _tokens(text):
        if kind != "sym":
            if not want_operand:
                raise ValueError("an operator is missing between two operands")
            steps.append((kind, payload))
            want_operand = False
        elif payload == "(":
            if not want_operand:
                raise ValueError("an operator is missing before '('")
            operators.append("(")
        elif payload == ")":
            if want_operand:
                raise ValueError("an operand is missing before ')'")
            while operators and operators[-1] != "(":
                steps.append(("op", operators.pop()))
            if not operators:
                raise ValueError("')' has no matching '('")
            operators.pop()
        elif want_operand:
            if payload not in ("+", "-"):
                raise ValueError(f"an operand is missing before {payload!r}")
            # A sign waits for its operand, so it never pops anything.
            operators.append(_NEGATE if payload == "-" else _KEEP_SIGN)
        else:
            symbol = str(payload)
            # ">=" makes equal precedence group from the left: 8 - 3 - 2 is 3.
            while (operators and operators[-1] != "("
                   and _PRECEDENCE[operators[-1]] >= _PRECEDENCE[symbol]):
                steps.append(("op", operators.pop()))
            operators.append(symbol)
            want_operand = True
    if want_operand:
        raise ValueError("the formula is empty or ends too early")
    while operators:
        symbol = operators.pop()
        if symbol == "(":
            raise ValueError("'(' has no matching ')'")
        steps.append(("op", symbol))
    return steps


_Cell = Union[float, _Formula]


def _known(name: str, cells: dict[str, _Cell], outcomes: dict[str, _Outcome]) -> _Outcome:
    """The result of a cell whose formula, if it has one, is already worked out."""
    content = cells.get(name, 0.0)  # an unset cell counts as zero
    return outcomes[name] if isinstance(content, _Formula) else content


def _evaluate(formula: _Formula, cells: dict[str, _Cell],
              outcomes: dict[str, _Outcome]) -> _Outcome:
    """Run the postfix steps. An arithmetic error becomes the result of the cell."""
    values: list[float] = []
    for kind, payload in formula.steps:
        if kind == "num":
            values.append(payload)  # type: ignore[arg-type]
        elif kind == "cell":
            outcome = _known(str(payload), cells, outcomes)
            if isinstance(outcome, ArithmeticError):
                return outcome
            values.append(outcome)
        elif payload == _NEGATE:
            values.append(-values.pop())
        elif payload != _KEEP_SIGN:
            right = values.pop()
            left = values.pop()
            if payload == "+":
                result = left + right
            elif payload == "-":
                result = left - right
            elif payload == "*":
                result = left * right
            elif right == 0:
                return ZeroDivisionError("a formula divides by zero")
            else:
                result = left / right
            if not math.isfinite(result):
                return OverflowError("a formula result is too large for a float")
            values.append(result)
    return values[0]


def _deliver(outcome: _Outcome) -> float:
    """Return a number, or raise a new copy of a stored error."""
    if isinstance(outcome, ArithmeticError):
        raise type(outcome)(*outcome.args)
    return outcome


def _settle(start: str, cells: dict[str, _Cell], outcomes: dict[str, _Outcome]) -> None:
    """Fill outcomes for the formula at start and everything it needs.

    This is a depth-first search with an explicit stack. A formula runs once all of its
    references have results. on_path holds only the cells between start and the current
    cell, so a second route to a finished cell is fine and a route back into the path is
    a cycle. Each formula that runs adds one entry to outcomes, also before a CycleError.
    """
    stack = [(start, iter(cells[start].refs))]  # type: ignore[union-attr]
    on_path = {start}
    while stack:
        name, pending = stack[-1]
        for ref in pending:  # the iterator resumes where the last visit stopped
            if ref in on_path:
                raise CycleError(f"circular reference through {ref!r}")
            content = cells.get(ref)
            if isinstance(content, _Formula) and ref not in outcomes:
                stack.append((ref, iter(content.refs)))
                on_path.add(ref)
                break
        else:
            outcomes[name] = _evaluate(cells[name], cells, outcomes)  # type: ignore[arg-type]
            stack.pop()
            on_path.remove(name)


# ---------------------------------------------------------------- base problem

class OpenSheet:
    """Base problem: Return current values. A circular formula is accepted, and reading it raises CycleError."""

    # Design: compute on get, and store nothing between reads.

    def __init__(self) -> None:
        self._cells: dict[str, _Cell] = {}
        self._evaluations = 0

    @property
    def formula_evaluations(self) -> int:
        """Return how many formula evaluations this sheet has done since it was created."""
        return self._evaluations

    def set_cell(self, name: str, value: float) -> None:
        """Return nothing, and make the cell hold this number."""
        _check_name(name)
        self._cells[name] = _check_number(value)

    def set_formula(self, name: str, formula: str) -> None:
        """Return nothing, and make the cell hold this formula."""
        _check_name(name)
        self._cells[name] = _Formula(formula)  # a parse error leaves the old content

    def get_cell(self, name: str) -> float:
        """Return the current value of the cell as a float."""
        _check_name(name)
        outcomes: dict[str, _Outcome] = {}  # shared work inside this one read only
        if isinstance(self._cells.get(name), _Formula):
            try:
                _settle(name, self._cells, outcomes)
            finally:  # formulas that ran before a CycleError count too
                self._evaluations += len(outcomes)
        return _deliver(_known(name, self._cells, outcomes))


# ---------------------------------------------------------------- variants

class _Links:
    """The dependency graph in both directions."""

    def __init__(self) -> None:
        self._refs: dict[str, tuple[str, ...]] = {}
        self._dependents: dict[str, set[str]] = {}

    def dependents(self, name: str) -> set[str]:
        return self._dependents.get(name, set())

    def replace(self, name: str, refs: tuple[str, ...]) -> None:
        """Drop the old edges of a cell first, then add the new ones."""
        for ref in self._refs.pop(name, ()):
            self._dependents[ref].discard(name)
            if not self._dependents[ref]:
                del self._dependents[ref]
        if refs:
            self._refs[name] = refs
            for ref in refs:
                self._dependents.setdefault(ref, set()).add(name)

    def affected_by(self, name: str) -> list[str]:
        """The cell and all of its dependents, each one after everything it needs.

        The reverse of a depth-first finishing order is a topological order. The stored
        graph has no cycle, because both variants refuse to store one.
        """
        finished: list[str] = []
        seen = {name}
        stack = [(name, iter(self.dependents(name)))]
        while stack:
            cell, pending = stack[-1]
            for dependent in pending:
                if dependent not in seen:
                    seen.add(dependent)
                    stack.append((dependent, iter(self.dependents(dependent))))
                    break
            else:
                finished.append(cell)
                stack.pop()
        finished.reverse()
        return finished


def _refuse_cycle(name: str, formula: _Formula, affected: list[str]) -> None:
    """A new formula closes a cycle exactly when it reads the cell or a dependent of it."""
    if not set(affected).isdisjoint(formula.refs):
        raise CycleError(f"this formula would make {name!r} depend on itself")


class ReadHeavySheet:
    """Variant 1: Return current values with no formula evaluation in a read. A circular formula is refused."""

    # Design: compute on set, for the written cell and all of its dependents.

    def __init__(self) -> None:
        self._cells: dict[str, _Cell] = {}
        self._outcomes: dict[str, _Outcome] = {}  # one entry for every formula cell
        self._links = _Links()
        self._evaluations = 0

    @property
    def formula_evaluations(self) -> int:
        """Return how many formula evaluations this sheet has done since it was created."""
        return self._evaluations

    def set_cell(self, name: str, value: float) -> None:
        """Return nothing, and make the cell hold this number."""
        _check_name(name)
        number = _check_number(value)
        self._store(name, number, (), self._links.affected_by(name))

    def set_formula(self, name: str, formula: str) -> None:
        """Return nothing, and make the cell hold this formula."""
        _check_name(name)
        parsed = _Formula(formula)
        affected = self._links.affected_by(name)
        _refuse_cycle(name, parsed, affected)  # nothing has changed yet
        self._store(name, parsed, parsed.refs, affected)

    def get_cell(self, name: str) -> float:
        """Return the current value of the cell as a float."""
        _check_name(name)
        return _deliver(_known(name, self._cells, self._outcomes))

    def _store(self, name: str, content: _Cell, refs: tuple[str, ...],
               affected: list[str]) -> None:
        self._links.replace(name, refs)
        self._cells[name] = content
        self._outcomes.pop(name, None)
        for cell in affected:
            formula = self._cells[cell]
            if isinstance(formula, _Formula):  # only the written cell can be a number
                self._outcomes[cell] = _evaluate(formula, self._cells, self._outcomes)
                self._evaluations += 1


class WriteHeavySheet:
    """Variant 2: Return current values with no formula evaluation in a write. A circular formula is refused."""

    # Design: mark dependents stale on set, and recompute stale formulas on get.
    # Invariant: a formula with a stored outcome is fresh, and so is everything it needs.
    # So if a formula is stale, all of its dependents are stale as well.

    def __init__(self) -> None:
        self._cells: dict[str, _Cell] = {}
        self._outcomes: dict[str, _Outcome] = {}  # fresh formula cells only
        self._links = _Links()
        self._evaluations = 0

    @property
    def formula_evaluations(self) -> int:
        """Return how many formula evaluations this sheet has done since it was created."""
        return self._evaluations

    def set_cell(self, name: str, value: float) -> None:
        """Return nothing, and make the cell hold this number."""
        _check_name(name)
        self._store(name, _check_number(value), ())  # a number cannot close a cycle

    def set_formula(self, name: str, formula: str) -> None:
        """Return nothing, and make the cell hold this formula."""
        _check_name(name)
        parsed = _Formula(formula)
        _refuse_cycle(name, parsed, self._links.affected_by(name))
        self._store(name, parsed, parsed.refs)

    def get_cell(self, name: str) -> float:
        """Return the current value of the cell as a float."""
        _check_name(name)
        if isinstance(self._cells.get(name), _Formula) and name not in self._outcomes:
            before = len(self._outcomes)
            _settle(name, self._cells, self._outcomes)
            self._evaluations += len(self._outcomes) - before
        return _deliver(_known(name, self._cells, self._outcomes))

    def _store(self, name: str, content: _Cell, refs: tuple[str, ...]) -> None:
        self._links.replace(name, refs)
        self._cells[name] = content
        self._outcomes.pop(name, None)
        stack = [name]
        while stack:
            for dependent in self._links.dependents(stack.pop()):
                if dependent in self._outcomes:  # a stale cell needs no second visit
                    del self._outcomes[dependent]
                    stack.append(dependent)


CYCLE_TEXT = "#CYCLE!"
DIVISION_TEXT = "#DIV/0!"
OVERFLOW_TEXT = "#NUM!"


def evaluate_sheet(contents: Mapping[str, Union[float, str]]) -> dict[str, Union[float, str]]:
    """Variant 3: Return the result of every listed cell, in the order of the input.

    A content is a number or the text of a formula. A result is a float, or one of the
    three texts CYCLE_TEXT, DIVISION_TEXT and OVERFLOW_TEXT.
    """
    cells: dict[str, _Cell] = {}
    for name, content in contents.items():
        _check_name(name)
        cells[name] = _Formula(content) if isinstance(content, str) else _check_number(content)

    # Kahn's algorithm. waiting[x] counts the formula cells that x still needs.
    waiting: dict[str, int] = {}
    readers: dict[str, list[str]] = {}
    for name, content in cells.items():
        if isinstance(content, _Formula):
            needed = [ref for ref in content.refs if isinstance(cells.get(ref), _Formula)]
            waiting[name] = len(needed)
            for ref in needed:
                readers.setdefault(ref, []).append(name)

    outcomes: dict[str, _Outcome] = {}
    ready = deque(name for name, count in waiting.items() if count == 0)
    while ready:
        name = ready.popleft()
        outcomes[name] = _evaluate(cells[name], cells, outcomes)  # type: ignore[arg-type]
        for reader in readers.get(name, ()):
            waiting[reader] -= 1
            if waiting[reader] == 0:
                ready.append(reader)

    results: dict[str, Union[float, str]] = {}
    for name, content in cells.items():
        if isinstance(content, _Formula) and name not in outcomes:
            results[name] = CYCLE_TEXT  # never became ready: on a circle or behind one
            continue
        outcome = _known(name, cells, outcomes)
        if isinstance(outcome, ZeroDivisionError):
            results[name] = DIVISION_TEXT
        elif isinstance(outcome, ArithmeticError):
            results[name] = OVERFLOW_TEXT
        else:
            results[name] = outcome
    return results


if __name__ == "__main__":
    sheet = OpenSheet()
    sheet.set_cell("A1", 10)
    sheet.set_cell("B1", 4)
    sheet.set_formula("C1", "A1 + B1 * 2")
    sheet.set_formula("D1", "C1 / B1 - A1")
    print(sheet.get_cell("C1"), sheet.get_cell("D1"))
