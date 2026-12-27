"""Spreadsheet cells that hold integers or sum formulas over other cells."""

from __future__ import annotations

from collections import Counter
from typing import NamedTuple, Optional, Sequence

_DIGITS = frozenset("0123456789")
_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

_Position = tuple[int, int]  # (row, column), both counted from 1


class _Content(NamedTuple):
    """A cell's rule: constant + sum(count * value(cell)). A literal has no counts."""

    constant: int
    counts: Counter[_Position]


# ---------- parsing and validation ----------

def _check_int(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    return value


def _check_size(value: object, name: str) -> int:
    if _check_int(value, name) < 1:
        raise ValueError(f"{name} must be at least 1, got {value!r}")
    return value


def _all_digits(text: str) -> bool:
    # str.isdigit also accepts non-ASCII digits, so compare with the ten ASCII ones.
    return bool(text) and all(ch in _DIGITS for ch in text)


def _column_number(label: object) -> int:
    """Turn A, B, ..., Z, AA, AB, ... into 1, 2, ..., 26, 27, 28, ..."""
    if not isinstance(label, str) or not label:
        raise ValueError(f"invalid column label: {label!r}")
    number = 0
    for ch in label:
        digit = _LETTERS.find(ch)
        if digit < 0:
            raise ValueError(f"invalid column label: {label!r}")
        number = number * 26 + digit + 1
    return number


def _check_position(row: int, column: int, rows: int, columns: int) -> _Position:
    if not (1 <= row <= rows and 1 <= column <= columns):
        raise ValueError(f"cell (row {row}, column {column}) is outside the sheet")
    return row, column


def _parse_cell(text: object, rows: int, columns: int) -> _Position:
    if not isinstance(text, str):
        raise ValueError(f"a cell name must be a string, got {text!r}")
    split = 0
    while split < len(text) and text[split] in _LETTERS:
        split += 1
    label, digits = text[:split], text[split:]
    if not label or not _all_digits(digits) or digits[0] == "0":
        raise ValueError(f"invalid cell name: {text!r}")
    return _check_position(int(digits), _column_number(label), rows, columns)


def _parse_reference(term: object, rows: int, columns: int) -> list[_Position]:
    """Return the cells named by one reference, either 'A1' or 'A1:B2'."""
    if not isinstance(term, str):
        raise ValueError(f"a reference must be a string, got {term!r}")
    if ":" not in term:
        return [_parse_cell(term, rows, columns)]
    first, last = term.split(":", 1)  # a second colon fails inside _parse_cell
    top, left = _parse_cell(first, rows, columns)
    bottom, right = _parse_cell(last, rows, columns)
    if top > bottom or left > right:
        raise ValueError(f"range corners are in the wrong order: {term!r}")
    return [(r, c) for r in range(top, bottom + 1) for c in range(left, right + 1)]


def _split_formula(formula: object) -> list[str]:
    if not isinstance(formula, str) or not formula.startswith("="):
        raise ValueError(f"a formula must be a string that starts with '=': {formula!r}")
    return formula[1:].split("+")


# ---------- base problem ----------

class Spreadsheet:
    """A sheet of cells named like 'A1'. Each cell is empty, an integer or a formula.

    An empty cell counts as 0. Every method raises ValueError for invalid input,
    and a call that raises leaves the sheet unchanged.
    """

    def __init__(self, rows: int, columns: int) -> None:
        """Create an empty sheet with the given numbers of rows and columns."""
        self._rows = _check_size(rows, "rows")
        self._columns = _check_size(columns, "columns")
        self._content: dict[_Position, _Content] = {}
        # _users[p] holds every cell whose formula mentions p (the reverse edges).
        self._users: dict[_Position, set[_Position]] = {}
        # Known values. Invariant: if a cell is missing here although it has
        # content, then every cell that uses it is missing here too.
        self._cache: dict[_Position, int] = {}

    def set(self, cell: str, value: int) -> None:
        """Store an integer in the cell. It replaces whatever the cell held."""
        position = _parse_cell(cell, self._rows, self._columns)
        self._assign(position, _Content(_check_int(value, "value"), Counter()))

    def set_formula(self, cell: str, formula: str) -> None:
        """Store a formula such as '=A1+B1:B3+5'. It replaces whatever the cell held.

        Raise ValueError if the cell would depend on itself, directly or
        through other cells.
        """
        position = _parse_cell(cell, self._rows, self._columns)
        self._assign(position, self._parse_formula(formula))

    def clear(self, cell: str) -> None:
        """Make the cell empty."""
        self._assign(_parse_cell(cell, self._rows, self._columns), None)

    def get(self, cell: str) -> int:
        """Return the current value of the cell."""
        return self._value_of(_parse_cell(cell, self._rows, self._columns))

    def evaluate(self, formula: str) -> int:
        """Return the current value of a formula without storing it in any cell."""
        constant, counts = self._parse_formula(formula)
        return constant + sum(n * self._value_of(p) for p, n in counts.items())

    # ----- internals -----

    def _parse_formula(self, formula: object) -> _Content:
        constant = 0
        counts: Counter[_Position] = Counter()
        for term in _split_formula(formula):
            if _all_digits(term):
                constant += int(term)
            else:
                counts.update(_parse_reference(term, self._rows, self._columns))
        return _Content(constant, counts)

    def _reject_cycle(self, cell: _Position, counts: Counter[_Position]) -> None:
        """Raise if a cell in counts is the cell itself or already depends on it."""
        if not counts:
            return
        seen = {cell}
        stack = [cell]
        while stack:
            current = stack.pop()
            if current in counts:
                raise ValueError("the formula would create a cycle")
            for user in self._users.get(current, ()):
                if user not in seen:
                    seen.add(user)
                    stack.append(user)

    def _replace_content(self, cell: _Position, content: Optional[_Content]) -> None:
        """Remove the old reverse edges, then store the content and add the new ones."""
        old = self._content.pop(cell, None)
        if old is not None:
            for source in old.counts:
                users = self._users[source]
                users.remove(cell)
                if not users:
                    del self._users[source]
        if content is not None:
            self._content[cell] = content
            for source in content.counts:
                self._users.setdefault(source, set()).add(cell)

    def _assign(self, cell: _Position, content: Optional[_Content]) -> None:
        if content is not None:
            self._reject_cycle(cell, content.counts)  # check before any change
        self._replace_content(cell, content)
        self._cache.pop(cell, None)
        # Forget the values of all cells downstream. By the invariant, a user
        # that is already forgotten has nothing known below it, so stop there.
        stack = [cell]
        while stack:
            for user in self._users.get(stack.pop(), ()):
                if user in self._cache:
                    del self._cache[user]
                    stack.append(user)

    def _value_of(self, cell: _Position) -> int:
        """Work out the value with an explicit stack, so long chains are safe."""
        content, cache = self._content, self._cache
        stack = [cell]
        while stack:
            current = stack[-1]
            if current in cache or current not in content:
                stack.pop()
                continue
            constant, counts = content[current]
            missing = [p for p in counts if p in content and p not in cache]
            if missing:
                stack.extend(missing)
            else:
                cache[current] = constant + sum(
                    n * cache.get(p, 0) for p, n in counts.items())
                stack.pop()
        return cache.get(cell, 0)


# ---------- variant 3: all formula work happens on writes ----------

class FastReadSpreadsheet(Spreadsheet):
    """Behaves exactly like Spreadsheet, but get does no formula work.

    Every stored value is already up to date when a write returns.
    """

    def get(self, cell: str) -> int:
        """Return the current value of the cell by looking up a stored number."""
        return self._cache.get(_parse_cell(cell, self._rows, self._columns), 0)

    def _assign(self, cell: _Position, content: Optional[_Content]) -> None:
        if content is not None:
            self._reject_cycle(cell, content.counts)
        old_value = self._cache.pop(cell, 0)
        self._replace_content(cell, content)
        new_value = 0
        if content is not None:
            new_value = content.constant + sum(
                n * self._cache.get(p, 0) for p, n in content.counts.items())
            self._cache[cell] = new_value
        if new_value != old_value:
            self._push_change(cell, new_value - old_value)

    def _push_change(self, origin: _Position, change: int) -> None:
        """Add the change to each downstream cell once, in dependency order."""
        # waiting[u] = number of affected cells that u uses directly.
        waiting: Counter[_Position] = Counter()
        stack = [origin]
        while stack:
            for user in self._users.get(stack.pop(), ()):
                if user not in waiting:
                    stack.append(user)
                waiting[user] += 1
        changes: Counter[_Position] = Counter({origin: change})
        ready = [origin]
        while ready:
            current = ready.pop()
            for user in self._users.get(current, ()):
                changes[user] += self._content[user].counts[current] * changes[current]
                waiting[user] -= 1
                if waiting[user] == 0:  # all its inputs are final now
                    self._cache[user] += changes[user]
                    ready.append(user)


# ---------- variant 1: LC 631 style ----------

class ExcelSumSheet:
    """A sheet addressed by row number and column letter, with stored sums."""

    def __init__(self, height: int, width: str) -> None:
        """Create rows 1 to height and columns 'A' to width, all with value 0."""
        self._rows = _check_size(height, "height")
        self._columns = _column_number(width)
        self._sheet = Spreadsheet(self._rows, self._columns)

    def set(self, row: int, column: str, val: int) -> None:
        """Store the integer val in the cell. It replaces a stored sum."""
        position = self._locate(row, column)
        self._sheet._assign(position, _Content(_check_int(val, "val"), Counter()))

    def get(self, row: int, column: str) -> int:
        """Return the current value of the cell."""
        return self._sheet._value_of(self._locate(row, column))

    def sum(self, row: int, column: str, numbers: Sequence[str]) -> int:
        """Store the sum of the listed references in the cell and return its value.

        Each item is a cell such as 'A1' or a range such as 'A1:B2'. The sum
        stays live until the cell is written again.
        """
        position = self._locate(row, column)
        if not isinstance(numbers, (list, tuple)) or not numbers:
            raise ValueError("numbers must be a non-empty list of references")
        counts: Counter[_Position] = Counter()
        for item in numbers:
            counts.update(_parse_reference(item, self._rows, self._columns))
        self._sheet._assign(position, _Content(0, counts))
        return self._sheet._value_of(position)

    def _locate(self, row: int, column: str) -> _Position:
        return _check_position(
            _check_int(row, "row"), _column_number(column), self._rows, self._columns)


# ---------- variant 2: LC 3484 style ----------

class PairSumSheet:
    """A sheet with columns 'A' to 'Z' whose cells hold integers only."""

    def __init__(self, rows: int) -> None:
        """Create rows 1 to rows, with every cell equal to 0."""
        self._rows = _check_size(rows, "rows")
        self._values: dict[_Position, int] = {}

    def set_cell(self, cell: str, value: int) -> None:
        """Store an integer in the cell."""
        self._values[self._locate(cell)] = _check_int(value, "value")

    def reset_cell(self, cell: str) -> None:
        """Set the cell back to 0."""
        self._values.pop(self._locate(cell), None)

    def get_value(self, formula: str) -> int:
        """Return the value of '=X+Y', where X and Y are cells or whole numbers."""
        terms = _split_formula(formula)
        if len(terms) != 2:
            raise ValueError(f"expected exactly two terms: {formula!r}")
        return sum(int(term) if _all_digits(term)
                   else self._values.get(self._locate(term), 0) for term in terms)

    def _locate(self, cell: str) -> _Position:
        return _parse_cell(cell, self._rows, 26)
