"""In-memory single-table database built from a CSV string.

The table supports projection, filtering, multi-key ordering, aggregation with
GROUP BY, and row changes. The CSV parser is a four-state machine that reads
each character once, so quoted commas, doubled quotes and line breaks inside
quotes are all handled in a single pass.
"""

import math
import operator
import re
from typing import Callable, Dict, List, Mapping, Optional, Sequence, Tuple, Union

Value = Union[int, float, str, None]  # None means that the cell is missing
Row = Dict[str, Value]
Predicate = Tuple[str, str, Value]  # (column, operator, literal)
Ordering = Tuple[str, str]  # (column, "ASC" or "DESC")
Aggregate = Tuple[str, str]  # (function, column), or ("COUNT", "*")

_BLANKS = " \t"
_FIELD_START, _IN_FIELD, _IN_QUOTED_FIELD, _AFTER_CLOSING_QUOTE = range(4)

_OPERATORS: Dict[str, Callable] = {
    "==": operator.eq,
    "!=": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
}
_FUNCTIONS = ("SUM", "COUNT", "AVG", "MIN", "MAX")

# [0-9] is used on purpose, because \d also matches digits outside ASCII.
_INTEGER = re.compile(r"[+-]?[0-9]+")
_DECIMAL = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?")


# ---------------------------------------------------------------- CSV parsing

def _parse_cells(text: str, trim: bool) -> List[List[Tuple[str, bool]]]:
    """Return rows of (cell text, was the cell quoted)."""
    rows: List[List[Tuple[str, bool]]] = []
    row: List[Tuple[str, bool]] = []
    buffer: List[str] = []
    quoted = False
    state = _FIELD_START

    def end_field() -> None:
        nonlocal quoted, state
        cell = "".join(buffer)
        if trim and not quoted:
            cell = cell.strip(_BLANKS)
        row.append((cell, quoted))
        buffer.clear()
        quoted = False
        state = _FIELD_START

    def end_row() -> None:
        end_field()
        if row != [("", False)]:  # a blank line is not a row
            rows.append(row[:])
        row.clear()

    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        i += 1
        if state == _IN_QUOTED_FIELD:
            if ch != '"':
                buffer.append(ch)  # commas and line breaks are data here
            elif i < n and text[i] == '"':
                buffer.append('"')  # a doubled quote is one literal quote
                i += 1
            else:
                state = _AFTER_CLOSING_QUOTE
        elif ch == ",":
            end_field()
        elif ch in "\r\n":
            if ch == "\r" and i < n and text[i] == "\n":
                i += 1
            end_row()
        elif state == _AFTER_CLOSING_QUOTE:
            if not (trim and ch in _BLANKS):
                raise ValueError(f"unexpected {ch!r} after a closing quote")
        elif ch == '"':
            if state == _IN_FIELD:
                raise ValueError("a quote appears inside an unquoted field")
            buffer.clear()  # drop the blanks before the opening quote
            quoted = True
            state = _IN_QUOTED_FIELD
        else:
            buffer.append(ch)
            if not (trim and ch in _BLANKS):
                state = _IN_FIELD

    if state == _IN_QUOTED_FIELD:
        raise ValueError("a quoted field is never closed")
    if row or buffer or quoted:  # the last line has no line break
        end_row()
    return rows


def parse_csv(text: str, trim: bool = True) -> List[List[str]]:
    """Return the rows of the CSV text, header included, as lists of strings.

    With trim=True, spaces and tabs around a field are dropped unless they are
    inside quotes. Raise ValueError when the quoting is malformed.
    """
    return [[cell for cell, _ in row] for row in _parse_cells(text, trim)]


# --------------------------------------------------------------------- values

def _to_number(value: Value) -> Union[int, float, None]:
    """Return the value as a number, or None when it does not look numeric."""
    if not isinstance(value, str):
        return value
    if _INTEGER.fullmatch(value):
        return int(value)
    if _DECIMAL.fullmatch(value):
        number = float(value)
        return number if math.isfinite(number) else None
    return None


def _require_number(value: Value) -> Union[int, float]:
    number = _to_number(value)
    if number is None:
        raise TypeError(f"{value!r} cannot be compared or combined with numbers")
    return number


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _check_value(value: object) -> None:
    """Accept text and finite numbers only."""
    if not isinstance(value, str) and not _is_number(value):
        raise TypeError(f"unsupported value {value!r}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("NaN and infinity are not supported")


def _matches(cell: Value, compare: Callable, literal: Value) -> bool:
    if cell is None:
        return False
    if _is_number(cell) or _is_number(literal):
        return compare(_require_number(cell), _require_number(literal))
    return compare(cell, literal)


class _RunningState:
    """Running result of one aggregate function for one group."""

    def __init__(self, function: str, numeric: bool) -> None:
        self.function = function
        self.numeric = numeric  # MIN and MAX compare as numbers or as text
        self.count = 0
        self.total: Union[int, float] = 0
        self.best: Value = None
        self.best_key: Union[int, float, str, None] = None

    def add(self, value: Value) -> None:
        if value is None:
            return
        self.count += 1
        if self.function in ("SUM", "AVG"):
            self.total += _require_number(value)
        elif self.function in ("MIN", "MAX"):
            key = _require_number(value) if self.numeric else value
            better = operator.lt if self.function == "MIN" else operator.gt
            if self.count == 1 or better(key, self.best_key):
                self.best, self.best_key = value, key

    def result(self) -> Value:
        if self.function == "COUNT":
            return self.count
        if self.count == 0:
            return None
        if self.function == "SUM":
            return self.total
        if self.function == "AVG":
            return self.total / self.count
        return self.best


# ------------------------------------------------------------------- database

class InMemoryDB:
    """A single table that is loaded from a CSV string.

    With typed=True, an unquoted numeric cell loads as int or float, and a
    quoted cell stays a string. With typed=False, every cell stays a string.
    An unquoted empty cell loads as None in both modes.
    """

    def __init__(self, csv_string: str, typed: bool = True, trim: bool = True) -> None:
        parsed = _parse_cells(csv_string, trim)
        if not parsed:
            raise ValueError("the CSV text has no header line")
        header, *body = parsed
        self._typed = typed
        self._columns = [name for name, _ in header]
        if "" in self._columns or len(set(self._columns)) != len(self._columns):
            raise ValueError("column names must be non-empty and distinct")
        self._rows: List[Row] = []
        for number, cells in enumerate(body, start=1):
            if len(cells) != len(self._columns):
                raise ValueError(f"data row {number} has {len(cells)} fields, "
                                 f"but the header has {len(self._columns)}")
            self._rows.append({name: self._load(cell, quoted)
                               for name, (cell, quoted) in zip(self._columns, cells)})

    @property
    def columns(self) -> List[str]:
        """Return the column names in header order."""
        return list(self._columns)

    def select(self, columns: Sequence[str],
               where: Optional[Sequence[Predicate]] = None,
               order_by: Optional[Sequence[Ordering]] = None) -> List[Row]:
        """Return the requested columns of every row that meets all predicates.

        Each result row is a new dict whose keys follow the requested order.
        """
        self._check_columns(columns)
        if not columns or len(set(columns)) != len(columns):
            raise ValueError("request at least one column, and each one once")
        matches = self._compile(where)
        rows = [row for row in self._rows if matches(row)]
        self._sort(rows, order_by)
        return [{name: row[name] for name in columns} for row in rows]

    def aggregate(self, aggregates: Sequence[Aggregate],
                  where: Optional[Sequence[Predicate]] = None,
                  group_by: Optional[Sequence[str]] = None) -> List[Row]:
        """Return one dict per group, in order of each group's first row.

        A dict holds the group_by columns and one entry per aggregate, with a
        name such as "SUM(age)" or "COUNT(*)". Without group_by, the result is
        exactly one dict.
        """
        group_columns = list(group_by or [])
        self._check_columns(group_columns)
        if not aggregates:
            raise ValueError("request at least one aggregate")
        for function, column in aggregates:
            if function not in _FUNCTIONS:
                raise ValueError(f"unknown aggregate function {function!r}")
            if (function, column) != ("COUNT", "*"):
                self._check_columns([column])
        labels = [f"{function}({column})" for function, column in aggregates]
        if len(set(group_columns + labels)) != len(group_columns + labels):
            raise ValueError("two output columns have the same name")

        numeric = [function in ("MIN", "MAX") and self._is_numeric(column, self._rows)
                   for function, column in aggregates]

        def new_states() -> List[_RunningState]:
            return [_RunningState(function, flag)
                    for (function, _), flag in zip(aggregates, numeric)]

        matches = self._compile(where)
        groups: Dict[Tuple[Value, ...], List[_RunningState]] = {}
        if not group_columns:
            groups[()] = new_states()
        for row in self._rows:
            if not matches(row):
                continue
            key = tuple(row[name] for name in group_columns)
            if key not in groups:
                groups[key] = new_states()
            for state, (function, column) in zip(groups[key], aggregates):
                state.add(1 if (function, column) == ("COUNT", "*") else row[column])

        result: List[Row] = []
        for key, states in groups.items():
            entry: Row = dict(zip(group_columns, key))
            entry.update((label, state.result()) for label, state in zip(labels, states))
            result.append(entry)
        return result

    def insert(self, row: Mapping[str, Value]) -> None:
        """Add one row at the end. A column that is left out becomes None."""
        values = self._checked_values(row)
        self._rows.append({name: values.get(name) for name in self._columns})

    def update(self, changes: Mapping[str, Value],
               where: Optional[Sequence[Predicate]] = None) -> int:
        """Write the changes into every matching row and return their number."""
        values = self._checked_values(changes)
        if not values:
            raise ValueError("an update needs at least one column")
        matches = self._compile(where)
        updated = 0
        for row in self._rows:
            if matches(row):
                row.update(values)
                updated += 1
        return updated

    def delete(self, where: Optional[Sequence[Predicate]] = None) -> int:
        """Remove every matching row and return how many were removed."""
        matches = self._compile(where)
        kept = [row for row in self._rows if not matches(row)]
        removed = len(self._rows) - len(kept)
        self._rows = kept
        return removed

    # ------------------------------------------------------------- internals

    def _load(self, cell: str, quoted: bool) -> Value:
        if quoted:
            return cell
        if cell == "":
            return None
        number = _to_number(cell) if self._typed else None
        return cell if number is None else number

    def _check_columns(self, columns: Sequence[str]) -> None:
        for name in columns:
            if name not in self._columns:
                raise ValueError(f"unknown column {name!r}")

    def _checked_values(self, values: Mapping[str, Value]) -> Row:
        """Validate the values of an insert or update and return a copy."""
        self._check_columns(list(values))
        result: Row = {}
        for name, value in values.items():
            if value is not None:
                _check_value(value)
                if not self._typed:
                    value = str(value)
            result[name] = value
        return result

    def _compile(self, where: Optional[Sequence[Predicate]]) -> Callable[[Row], bool]:
        """Validate the predicates and return one function that tests a row."""
        tests: List[Tuple[str, Callable, Value]] = []
        for column, symbol, literal in where or []:
            self._check_columns([column])
            if symbol not in _OPERATORS:
                raise ValueError(f"unknown operator {symbol!r}")
            _check_value(literal)
            tests.append((column, _OPERATORS[symbol], literal))

        def matches(row: Row) -> bool:
            # The list makes every predicate run, so a type mismatch is always reported.
            return all([_matches(row[column], compare, literal)
                        for column, compare, literal in tests])

        return matches

    def _is_numeric(self, column: str, rows: Sequence[Row]) -> bool:
        """Tell whether a column compares as numbers or as text."""
        cells = [row[column] for row in rows if row[column] is not None]
        if self._typed:
            return any(_is_number(cell) for cell in cells)
        return all(_to_number(cell) is not None for cell in cells)

    def _sort(self, rows: List[Row], order_by: Optional[Sequence[Ordering]]) -> None:
        """Sort the rows in place, with earlier order_by entries counting first."""
        ordering = list(order_by or [])
        for column, direction in ordering:
            self._check_columns([column])
            if direction not in ("ASC", "DESC"):
                raise ValueError(f"unknown direction {direction!r}")
        # The sort is stable, so sorting by the last key first leaves the first key in charge.
        for column, direction in reversed(ordering):
            numeric = self._is_numeric(column, rows)

            def sort_key(row: Row) -> Tuple[int, Value]:
                cell = row[column]
                if cell is None:
                    return (1, 0)  # None counts as larger than any value
                return (0, _require_number(cell) if numeric else cell)

            rows.sort(key=sort_key)
            if direction == "DESC":
                rows.reverse()
