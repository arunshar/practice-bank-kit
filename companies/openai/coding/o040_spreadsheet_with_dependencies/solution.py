"""o040: OpenSheet, a spreadsheet whose cells hold numbers and formulas.

Spreadsheet, OptimizedSpreadsheet and WriteHeavySheet share one interface: setCell(key,
value) takes a string, and getCell(key) returns a float. HistorySpreadsheet adds undo,
redo and saving. evaluate_sheet returns the results of a whole sheet.
"""
# Every graph walk and the formula parser are iterative, so a chain of 20,000 cells or
# 20,000 nested parentheses does not reach Python's recursion limit.
from __future__ import annotations

import json
import math
import re
from collections import deque
from typing import Iterator, Mapping, Optional, Union


class CycleError(ValueError):
    """A formula depends on its own cell, directly or through other cells."""


# ---------------------------------------------------------------- validation

_DIGITS = "0123456789"  # str.isdigit would also accept other scripts and superscripts


_COLUMN_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_NAME = re.compile(r"[A-Z]+[1-9][0-9]*")  # a column label, then a row number from 1


_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")


def _check_name(name: str) -> None:
    if not isinstance(name, str) or not _NAME.fullmatch(name):
        raise ValueError(f"bad cell name: {name!r}")


def _to_number(text: str) -> float:
    if not _NUMBER.fullmatch(text):  # float() alone would accept "nan", "1e3" and "1_000"
        raise ValueError(f"bad number: {text!r}")
    number = float(text)
    if not math.isfinite(number):
        raise ValueError("the number is too large for a float")
    return number


# ---------------------------------------------------------------- formulas

_NEGATE = "neg"
_KEEP_SIGN = "pos"
_PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, _NEGATE: 3, _KEEP_SIGN: 3}

# Brackets on the operator stack. _SUM_MORE means that a running total of the earlier
# arguments already waits among the postfix steps.
_SUM_FIRST = "SUM("
_SUM_MORE = "SUM+("
_OPEN = {"(", _SUM_FIRST, _SUM_MORE}

MAX_RANGE_CELLS = 100_000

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


def _column_number(letters: str) -> int:
    number = 0
    for letter in letters:
        number = number * 26 + _COLUMN_LETTERS.index(letter) + 1
    return number


def _column_label(number: int) -> str:
    letters = []
    while number:
        number, rest = divmod(number - 1, 26)
        letters.append(_COLUMN_LETTERS[rest])
    return "".join(reversed(letters))


def _range_cells(first: str, last: str) -> list[str]:
    """Every cell of the rectangle between two corners, row by row from the left."""
    corners = []
    for name in (first, last):
        letters = name.rstrip(_DIGITS)
        corners.append((_column_number(letters), int(name[len(letters):])))
    (c1, r1), (c2, r2) = corners
    c1, c2, r1, r2 = min(c1, c2), max(c1, c2), min(r1, r2), max(r1, r2)
    if (c2 - c1 + 1) * (r2 - r1 + 1) > MAX_RANGE_CELLS:
        raise ValueError(f"a range may cover at most {MAX_RANGE_CELLS} cells")
    labels = [_column_label(column) for column in range(c1, c2 + 1)]
    return [f"{label}{row}" for row in range(r1, r2 + 1) for label in labels]


def _tokens(text: str) -> Iterator[tuple[str, object]]:
    """Yield ("num", float), ("cell", name), ("range", names), ("sum", "SUM(") and ("sym", character)."""

    def after_spaces(at: int) -> int:
        while at < len(text) and text[at].isspace():
            at += 1
        return at

    def word_end(at: int) -> int:
        while at < len(text) and (text[at] in _COLUMN_LETTERS or text[at] in _DIGITS):
            at += 1
        return at

    i = after_spaces(0)
    while i < len(text):
        char = text[i]
        start = i
        if char in _DIGITS or char == ".":
            while i < len(text) and (text[i] in _DIGITS or text[i] == "."):
                i += 1
            yield "num", _to_number(text[start:i])
        elif char in _COLUMN_LETTERS:
            # Reading the whole word keeps A1 apart from the start of A10.
            i = word_end(i)
            word = text[start:i]
            i = after_spaces(i)
            if word == "SUM" and text[i:i + 1] == "(":
                i += 1
                yield "sum", _SUM_FIRST
            else:
                _check_name(word)
                if text[i:i + 1] == ":":
                    start = after_spaces(i + 1)
                    i = word_end(start)
                    _check_name(text[start:i])
                    yield "range", _range_cells(word, text[start:i])
                else:
                    yield "cell", word
        elif char in "+-*/(),":
            i += 1
            yield "sym", char
        else:
            raise ValueError(f"unexpected character {char!r} in the formula")
        i = after_spaces(i)


def _to_postfix(text: str) -> list[tuple[str, object]]:
    """Turn infix text into postfix steps with an operator stack (shunting-yard)."""
    steps: list[tuple[str, object]] = []
    operators: list[str] = []
    want_operand = True  # True where a number, a cell, a sign or a bracket may come next
    after_range = False

    def pop_to_bracket() -> None:
        while operators and operators[-1] not in _OPEN:
            steps.append(("op", operators.pop()))

    for kind, payload in _tokens(text):
        if after_range and payload not in (",", ")"):
            raise ValueError("a range must be a whole argument of SUM")
        after_range = False
        if kind != "sym" or payload == "(":
            if not want_operand:
                raise ValueError("an operator is missing between two operands")
            if kind == "range":
                if not operators or operators[-1] not in (_SUM_FIRST, _SUM_MORE):
                    raise ValueError("a range must be a whole argument of SUM")
                # A range is the sum of its cells, so it needs no step of its own.
                for index, name in enumerate(payload):  # type: ignore[arg-type]
                    steps.append(("cell", name))
                    if index:
                        steps.append(("op", "+"))
                after_range = True
                want_operand = False
            elif kind in ("num", "cell"):
                steps.append((kind, payload))
                want_operand = False
            else:
                operators.append(str(payload))
        elif payload in (")", ","):
            if want_operand:
                raise ValueError(f"an operand is missing before {payload!r}")
            pop_to_bracket()
            if not operators:
                raise ValueError(f"{payload!r} has no matching opening bracket")
            bracket = operators.pop()
            if payload == "," and bracket == "(":
                raise ValueError("',' is only allowed between arguments of SUM")
            if bracket == _SUM_MORE:
                steps.append(("op", "+"))  # add this argument to the running total
            if payload == ",":
                operators.append(_SUM_MORE)
                want_operand = True
        elif want_operand:
            if payload not in ("+", "-"):
                raise ValueError(f"an operand is missing before {payload!r}")
            # A sign waits for its operand, so it never pops anything.
            operators.append(_NEGATE if payload == "-" else _KEEP_SIGN)
        else:
            symbol = str(payload)
            # ">=" makes equal precedence group from the left: 8 - 3 - 2 is 3.
            while (operators and operators[-1] not in _OPEN
                   and _PRECEDENCE[operators[-1]] >= _PRECEDENCE[symbol]):
                steps.append(("op", operators.pop()))
            operators.append(symbol)
            want_operand = True
    if want_operand:
        raise ValueError("the formula is empty or ends too early")
    pop_to_bracket()
    if operators:
        raise ValueError("an opening bracket has no matching ')'")
    return steps


_Cell = Union[float, _Formula]


def _parse(value: str) -> _Cell:
    """A number, or a formula when the text starts with "="."""
    if not isinstance(value, str):
        raise ValueError(f"a cell value must be a string, got {value!r}")
    text = value.strip()
    return _Formula(text[1:]) if text.startswith("=") else _to_number(text)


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
                raise CycleError(f"Circular dependency through cell {ref!r}")
            content = cells.get(ref)
            if isinstance(content, _Formula) and ref not in outcomes:
                stack.append((ref, iter(content.refs)))
                on_path.add(ref)
                break
        else:
            outcomes[name] = _evaluate(cells[name], cells, outcomes)  # type: ignore[arg-type]
            stack.pop()
            on_path.remove(name)


# ---------------------------------------------------------------- parts 1 and 2

class Spreadsheet:
    """Part 1: Return current values. A circular formula is accepted, and reading it raises CycleError."""

    # Design: compute on get, and store nothing between reads.

    def __init__(self) -> None:
        self._cells: dict[str, _Cell] = {}
        self._evaluations = 0

    @property
    def formula_evaluations(self) -> int:
        """Return how many formula evaluations this sheet has done since it was created."""
        return self._evaluations

    def setCell(self, key: str, value: str) -> None:
        """Return nothing, and make the cell hold this number or formula."""
        _check_name(key)
        self._cells[key] = _parse(value)  # a parse error leaves the old content

    def getCell(self, key: str) -> float:
        """Return the current value of the cell as a float."""
        _check_name(key)
        outcomes: dict[str, _Outcome] = {}  # shared work inside this one read only
        if isinstance(self._cells.get(key), _Formula):
            try:
                _settle(key, self._cells, outcomes)
            finally:  # formulas that ran before a CycleError count too
                self._evaluations += len(outcomes)
        return _deliver(_known(key, self._cells, outcomes))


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
        graph has no cycle, because no sheet that uses this class stores one.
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


def _refs_of(content: Optional[_Cell]) -> tuple[str, ...]:
    return content.refs if isinstance(content, _Formula) else ()


def _refuse_cycle(name: str, content: _Cell, affected: list[str]) -> None:
    """A new formula closes a cycle exactly when it reads the cell or a dependent of it."""
    if not set(affected).isdisjoint(_refs_of(content)):
        raise CycleError(f"Circular dependency: this formula would make {name!r} depend on itself")


class OptimizedSpreadsheet:
    """Part 2: Return current values with no formula evaluation in getCell. A circular formula is refused."""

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

    def setCell(self, key: str, value: str) -> None:
        """Return nothing, and make the cell hold this number or formula."""
        _check_name(key)
        content = _parse(value)
        affected = self._links.affected_by(key)
        _refuse_cycle(key, content, affected)  # nothing has changed yet
        self._store(key, content, affected)

    def getCell(self, key: str) -> float:
        """Return the current value of the cell as a float."""
        _check_name(key)
        return _deliver(_known(key, self._cells, self._outcomes))

    def _store(self, key: str, content: Optional[_Cell], affected: list[str]) -> None:
        """Replace the content, where None empties the cell, and work out every affected cell."""
        self._links.replace(key, _refs_of(content))
        self._outcomes.pop(key, None)
        if content is None:
            self._cells.pop(key, None)
        else:
            self._cells[key] = content
        for cell in affected:
            formula = self._cells.get(cell)
            if isinstance(formula, _Formula):  # only the written cell can be something else
                self._outcomes[cell] = _evaluate(formula, self._cells, self._outcomes)
                self._evaluations += 1


# ---------------------------------------------------------------- follow-ups and variants

def _formulas_in_order(cells: dict[str, _Cell]) -> list[str]:
    """The formula cells, each after every formula that it needs (Kahn's algorithm).

    Cells on a circle, and cells that depend on a circle, are left out.
    """
    waiting: dict[str, int] = {}  # how many formula cells a cell still needs
    readers: dict[str, list[str]] = {}
    for name, content in cells.items():
        if isinstance(content, _Formula):
            needed = [ref for ref in content.refs if isinstance(cells.get(ref), _Formula)]
            waiting[name] = len(needed)
            for ref in needed:
                readers.setdefault(ref, []).append(name)
    order: list[str] = []
    ready = deque(name for name, count in waiting.items() if count == 0)
    while ready:
        name = ready.popleft()
        order.append(name)
        for reader in readers.get(name, ()):
            waiting[reader] -= 1
            if waiting[reader] == 0:
                ready.append(reader)
    return order


class HistorySpreadsheet(OptimizedSpreadsheet):
    """Follow-up: Return current values, with undo, redo and a text form for saving."""

    def __init__(self) -> None:
        super().__init__()
        self._texts: dict[str, str] = {}
        self._undo: list[tuple[str, Optional[str], str]] = []  # (key, old text, new text)
        self._redo: list[tuple[str, Optional[str], str]] = []

    def setCell(self, key: str, value: str) -> None:
        """Return nothing, and make the cell hold this number or formula."""
        super().setCell(key, value)  # a refused call stops here and leaves no history
        self._undo.append((key, self._texts.get(key), value))
        self._redo.clear()
        self._texts[key] = value

    def undo(self) -> bool:
        """Return True after taking back the newest change, or False when none is left."""
        if not self._undo:
            return False
        change = self._undo.pop()
        self._redo.append(change)
        self._put(change[0], change[1])
        return True

    def redo(self) -> bool:
        """Return True after repeating the change that was taken back last, or False when none is left."""
        if not self._redo:
            return False
        change = self._redo.pop()
        self._undo.append(change)
        self._put(change[0], change[2])
        return True

    def _put(self, key: str, text: Optional[str]) -> None:
        # The sheet as a whole returns to an earlier state, so no cycle can appear.
        if text is None:
            del self._texts[key]
            self._store(key, None, self._links.affected_by(key))
        else:
            self._texts[key] = text
            self._store(key, _parse(text), self._links.affected_by(key))

    def to_json(self) -> str:
        """Return the sheet as JSON text. The history is not part of it."""
        return json.dumps({"version": 1, "cells": self._texts}, sort_keys=True)

    @classmethod
    def from_json(cls, text: str) -> "HistorySpreadsheet":
        """Return a new sheet with the saved cells and an empty history."""
        try:
            saved = json.loads(text)
        except RecursionError:
            raise ValueError("the text is nested too deeply") from None
        # The comparison with the text "1" also refuses true and 1.0, which equal 1 in Python.
        if (not isinstance(saved, dict) or repr(saved.get("version")) != "1"
                or not isinstance(saved.get("cells"), dict)):
            raise ValueError("the text is not a saved sheet of version 1")
        cells: dict[str, _Cell] = {}
        for key, value in saved["cells"].items():
            _check_name(key)
            cells[key] = _parse(value)
        formulas = _formulas_in_order(cells)
        numbers = [key for key, content in cells.items() if not isinstance(content, _Formula)]
        if len(numbers) + len(formulas) < len(cells):
            raise CycleError("Circular dependency in the saved sheet")
        sheet = cls()
        sheet._texts = dict(saved["cells"])
        for key in numbers + formulas:  # inputs first, so each formula runs once
            sheet._store(key, cells[key], [key])
        return sheet


class WriteHeavySheet:
    """Variant: Return current values with no formula evaluation in setCell. A circular formula is refused."""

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

    def setCell(self, key: str, value: str) -> None:
        """Return nothing, and make the cell hold this number or formula."""
        _check_name(key)
        content = _parse(value)
        if isinstance(content, _Formula):  # a number cannot close a cycle
            _refuse_cycle(key, content, self._links.affected_by(key))
        self._links.replace(key, _refs_of(content))
        self._cells[key] = content
        self._outcomes.pop(key, None)
        stack = [key]
        while stack:
            for dependent in self._links.dependents(stack.pop()):
                if dependent in self._outcomes:  # a stale cell needs no second visit
                    del self._outcomes[dependent]
                    stack.append(dependent)

    def getCell(self, key: str) -> float:
        """Return the current value of the cell as a float."""
        _check_name(key)
        if isinstance(self._cells.get(key), _Formula) and key not in self._outcomes:
            before = len(self._outcomes)
            _settle(key, self._cells, self._outcomes)
            self._evaluations += len(self._outcomes) - before
        return _deliver(_known(key, self._cells, self._outcomes))


CYCLE_TEXT = "#CYCLE!"
DIVISION_TEXT = "#DIV/0!"
OVERFLOW_TEXT = "#NUM!"


def evaluate_sheet(contents: Mapping[str, str]) -> dict[str, Union[float, str]]:
    """Variant: Return the result of every listed cell, in the order of the input.

    A content is the text of a number or a formula. A result is a float, or one of the
    three texts CYCLE_TEXT, DIVISION_TEXT and OVERFLOW_TEXT.
    """
    cells: dict[str, _Cell] = {}
    for name, content in contents.items():
        _check_name(name)
        cells[name] = _parse(content)
    outcomes: dict[str, _Outcome] = {}
    for name in _formulas_in_order(cells):
        outcomes[name] = _evaluate(cells[name], cells, outcomes)  # type: ignore[arg-type]

    results: dict[str, Union[float, str]] = {}
    for name, content in cells.items():
        if isinstance(content, _Formula) and name not in outcomes:
            results[name] = CYCLE_TEXT  # on a circle, or behind one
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
    sheet = Spreadsheet()
    for cell, content in (("A1", "1"), ("A2", "2"), ("A3", "=A1 + A2"),
                          ("A4", "=A3 + A2"), ("A5", "=A3 + A4")):
        sheet.setCell(cell, content)
    print(sheet.getCell("A3"), sheet.getCell("A4"), sheet.getCell("A5"))
