"""A small in-memory database with tables, inserts and filtered selects.

Base problem: Database.create_table, Database.insert and Database.select
Variant 1:    nested AND, OR and NOT conditions in select
Variant 2:    Database.execute, which takes SQL text
Variant 3:    Database.create_index, for repeated equality filters
"""

import math
import operator
import re
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

Value = Union[int, float, str, None]  # None stands for NULL
Row = Tuple[Value, ...]

MAX_DEPTH = 100
"""The deepest nesting of AND, OR, NOT or brackets that a filter may have."""

# A compiled filter returns True, False, or None for "unknown".
_Test = Callable[[Row], Optional[bool]]

_COMPARE: Dict[str, Callable[[Any, Any], bool]] = {
    "=": operator.eq,
    "!=": operator.ne,
    "<>": operator.ne,
    "<": operator.lt,
    "<=": operator.le,
    ">": operator.gt,
    ">=": operator.ge,
}
_TYPES = ("INT", "FLOAT", "TEXT")
_RESERVED = {
    "AND", "OR", "NOT", "IS", "NULL", "SELECT", "FROM", "WHERE",
    "CREATE", "TABLE", "INSERT", "INTO", "VALUES",
}
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


# --------------------------------------------------------------------- checks

def _check_name(name: str) -> None:
    if not isinstance(name, str):
        raise TypeError(f"a name must be text, not {name!r}")
    if not _NAME.fullmatch(name) or name.upper() in _RESERVED:
        raise ValueError(f"invalid name {name!r}")


def _as_list(items: Sequence[Any], what: str) -> List[Any]:
    """Copy a sequence, but refuse types that list() would turn into other data.

    A string or bytes would split up, a dict would lose its values, and a set
    has no order.
    """
    if isinstance(items, (str, bytes, dict, set, frozenset)):
        raise TypeError(f"{what} must be a list, not {type(items).__name__}")
    return list(items)


def _check_type(kind: str, value: Value) -> None:
    """Raise unless the value can be stored in, or compared with, the type."""
    if value is None:
        return
    if kind == "TEXT":
        fits = isinstance(value, str)
    else:  # bool is a subclass of int in Python, so it needs its own check
        fits = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not fits:
        raise TypeError(f"{value!r} does not fit a column of type {kind}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("NaN and infinity are not supported")


# ---------------------------------------------------------------------- table

class _Table:
    def __init__(self, schema: Sequence[Tuple[str, str]]) -> None:
        self.columns: List[str] = []
        self.types: List[str] = []
        self.position: Dict[str, int] = {}
        for name, kind in _as_list(schema, "the schema"):
            _check_name(name)
            if name in self.position:
                raise ValueError(f"column {name!r} is listed twice")
            if kind not in _TYPES:
                raise ValueError(f"unknown type {kind!r}")
            self.position[name] = len(self.columns)
            self.columns.append(name)
            self.types.append(kind)
        if not self.columns:
            raise ValueError("a table needs at least one column")
        self.rows: List[Row] = []
        # column name -> value -> rows with that value, in insertion order
        self.indexes: Dict[str, Dict[Value, List[Row]]] = {}

    def find(self, column: str) -> int:
        """Return the position of the column."""
        if column not in self.position:
            raise ValueError(f"unknown column {column!r}")
        return self.position[column]

    def make_row(self, values: Sequence[Value],
                 columns: Optional[Sequence[str]]) -> Row:
        """Check the values and return a full row, without storing it."""
        given = _as_list(values, "values")
        names = self.columns if columns is None else _as_list(columns, "columns")
        places = [self.find(name) for name in names]
        if len(set(places)) != len(places):
            raise ValueError("a column is listed twice")
        if len(places) != len(given):
            raise ValueError(f"{len(places)} columns but {len(given)} values")
        row: List[Value] = [None] * len(self.columns)
        for place, value in zip(places, given):
            kind = self.types[place]
            _check_type(kind, value)
            if kind == "INT" and isinstance(value, float):
                raise TypeError(f"{value!r} does not fit a column of type INT")
            if kind == "FLOAT" and value is not None:
                try:
                    value = float(value)
                except OverflowError:
                    raise ValueError("the number is too large for FLOAT") from None
            row[place] = value
        return tuple(row)

    def add(self, row: Row) -> None:
        self.rows.append(row)
        for column, buckets in self.indexes.items():
            self._add_to_index(buckets, row, self.position[column])

    def build_index(self, column: str) -> None:
        place = self.find(column)
        if column not in self.indexes:
            buckets: Dict[Value, List[Row]] = {}
            for row in self.rows:
                self._add_to_index(buckets, row, place)
            self.indexes[column] = buckets

    @staticmethod
    def _add_to_index(buckets: Dict[Value, List[Row]], row: Row, place: int) -> None:
        if row[place] is not None:  # "= value" never matches a NULL
            buckets.setdefault(row[place], []).append(row)

    def candidates(self, conditions: Sequence[Any]) -> List[Row]:
        """Return a list of rows that holds every row meeting all conditions."""
        best = self.rows
        for condition in conditions:
            if condition[1] == "=" and condition[0] in self.indexes:
                bucket = self.indexes[condition[0]].get(condition[2], [])
                if len(bucket) < len(best):
                    best = bucket
        return best


# -------------------------------------------------------------------- filters

def _compile(table: _Table, condition: Any, depth: int = 0) -> _Test:
    """Check one condition fully and turn it into a function of a row."""
    if not isinstance(condition, tuple) or not condition:
        raise ValueError(f"malformed condition {condition!r}")
    head = condition[0]
    if head in ("AND", "OR", "NOT"):
        if depth >= MAX_DEPTH:
            raise ValueError("the filter is nested too deeply")
        parts = [_compile(table, part, depth + 1) for part in condition[1:]]
        if not parts or (head == "NOT" and len(parts) != 1):
            raise ValueError(f"{head} has the wrong number of conditions")
        if head == "NOT":
            return _negate(parts[0])
        # AND is settled by the first False, and OR by the first True.
        return _combine(parts, settles=(head == "OR"))
    if len(condition) != 3:
        raise ValueError(f"malformed condition {condition!r}")
    return _compile_comparison(table, *condition)


def _compile_comparison(table: _Table, column: str, symbol: str,
                        literal: Value) -> _Test:
    place = table.find(column)
    if symbol in ("IS", "IS NOT"):
        if literal is not None:
            raise ValueError(f"{symbol} works only with None")
        wanted = symbol == "IS"
        return lambda row: (row[place] is None) == wanted
    if symbol not in _COMPARE:
        raise ValueError(f"unknown operator {symbol!r}")
    _check_type(table.types[place], literal)
    if literal is None:
        return lambda row: None  # a comparison with NULL is unknown
    compare = _COMPARE[symbol]

    def test(row: Row) -> Optional[bool]:
        cell = row[place]
        return None if cell is None else compare(cell, literal)

    return test


def _negate(part: _Test) -> _Test:
    def test(row: Row) -> Optional[bool]:
        answer = part(row)
        return None if answer is None else not answer  # NOT unknown is unknown

    return test


def _combine(parts: List[_Test], settles: bool) -> _Test:
    def test(row: Row) -> Optional[bool]:
        result: Optional[bool] = not settles
        for part in parts:
            answer = part(row)
            if answer is settles:
                return settles
            if answer is None:
                result = None
        return result

    return test


# ------------------------------------------------------------------- SQL text

_TOKEN = re.compile(r"""
      (?P<space>[ \t\r\n]+)
    | (?P<text>'(?:[^']|'')*')
    | (?P<number>[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?(?![A-Za-z0-9_.]))
    | (?P<word>[A-Za-z_][A-Za-z0-9_]*)
    | (?P<symbol><=|>=|<>|!=|[=<>(),*;])
""", re.VERBOSE)


def _tokenize(sql: str) -> List[Tuple[str, str]]:
    tokens: List[Tuple[str, str]] = []
    at = 0
    while at < len(sql):
        match = _TOKEN.match(sql, at)
        if match is None:
            raise ValueError(f"cannot read the statement at position {at}")
        if match.lastgroup != "space":
            tokens.append((str(match.lastgroup), match.group()))
        at = match.end()
    tokens.append(("end", ""))
    return tokens


class _Parser:
    """Recursive descent over the tokens, with one method per grammar rule."""

    def __init__(self, sql: str) -> None:
        self.tokens = _tokenize(sql)
        self.at = 0
        self.depth = 0

    def accept(self, wanted: str) -> bool:
        """Step over the next token if it is this keyword or symbol."""
        kind, text = self.tokens[self.at]
        if kind in ("word", "symbol") and text.upper() == wanted:
            self.at += 1
            return True
        return False

    def expect(self, *wanted: str) -> None:
        for word in wanted:
            if not self.accept(word):
                found = self.tokens[self.at][1] or "the end"
                raise ValueError(f"expected {word} but found {found}")

    def finish(self) -> None:
        self.accept(";")
        if self.tokens[self.at][0] != "end":
            raise ValueError(f"unexpected {self.tokens[self.at][1]!r}")

    def name(self) -> str:
        kind, text = self.tokens[self.at]
        if kind != "word":
            raise ValueError(f"expected a name but found {text or 'the end'}")
        _check_name(text)
        self.at += 1
        return text

    def literal(self) -> Value:
        if self.accept("NULL"):
            return None
        kind, text = self.tokens[self.at]
        self.at += 1
        if kind == "text":
            return text[1:-1].replace("''", "'")
        if kind == "number":
            return float(text) if any(c in text for c in ".eE") else int(text)
        raise ValueError(f"expected a value but found {text or 'the end'}")

    def comma_list(self, item: Callable[[], Any]) -> List[Any]:
        items = [item()]
        while self.accept(","):
            items.append(item())
        return items

    def bracket_list(self, item: Callable[[], Any]) -> List[Any]:
        self.expect("(")
        items = self.comma_list(item)
        self.expect(")")
        return items

    def column_definition(self) -> Tuple[str, str]:
        return self.name(), self.name().upper()

    # OR binds loosest, then AND, then NOT, then a single comparison.
    def either(self) -> Tuple[Any, ...]:
        parts = [self.both()]
        while self.accept("OR"):
            parts.append(self.both())
        return parts[0] if len(parts) == 1 else ("OR", *parts)

    def both(self) -> Tuple[Any, ...]:
        parts = [self.single()]
        while self.accept("AND"):
            parts.append(self.single())
        return parts[0] if len(parts) == 1 else ("AND", *parts)

    def single(self) -> Tuple[Any, ...]:
        negated = self.accept("NOT")
        if negated or self.accept("("):
            self.depth += 1
            if self.depth > MAX_DEPTH:
                raise ValueError("the filter is nested too deeply")
            if negated:
                inner: Tuple[Any, ...] = ("NOT", self.single())
            else:
                inner = self.either()
                self.expect(")")
            self.depth -= 1
            return inner
        column = self.name()
        if self.accept("IS"):
            symbol = "IS NOT" if self.accept("NOT") else "IS"
            self.expect("NULL")
            return column, symbol, None
        symbol = self.tokens[self.at][1]
        if symbol not in _COMPARE:
            raise ValueError(f"expected an operator but found {symbol or 'the end'}")
        self.at += 1
        return column, symbol, self.literal()


# ------------------------------------------------------------------- database

class Database:
    """A set of named tables that live in memory."""

    def __init__(self) -> None:
        self._tables: Dict[str, _Table] = {}

    def create_table(self, table: str, schema: Sequence[Tuple[str, str]]) -> None:
        """Create an empty table from (column name, type) pairs.

        A type is "INT", "FLOAT" or "TEXT". Raise ValueError for an invalid or
        repeated name, an unknown type, or an empty schema.
        """
        _check_name(table)
        if table in self._tables:
            raise ValueError(f"table {table!r} already exists")
        self._tables[table] = _Table(schema)

    def insert(self, table: str, values: Sequence[Value],
               columns: Optional[Sequence[str]] = None) -> None:
        """Add one row at the end of the table.

        The values follow the given columns, or all columns in table order. A
        column that is left out becomes None. Raise ValueError for an unknown
        or repeated name or a wrong number of values, and TypeError for a value
        of the wrong type. When an error is raised, the table is unchanged.
        """
        target = self._find(table)
        target.add(target.make_row(values, columns))

    def select(self, table: str, columns: Optional[Sequence[str]] = None,
               where: Optional[Sequence[Any]] = None) -> List[Row]:
        """Return the chosen columns of every matching row, in insertion order.

        Without columns, return all of them in table order. The filter is a
        list of (column, operator, value) conditions that must all hold. It can
        also be one condition, or a nested tuple ("AND", c1, c2, ...),
        ("OR", c1, c2, ...) or ("NOT", c). Raise ValueError for an unknown name
        or operator or a malformed filter, and TypeError for a value that does
        not fit the type of its column.
        """
        source = self._find(table)
        names = source.columns if columns is None else _as_list(columns, "columns")
        if not names:
            raise ValueError("select at least one column")
        places = [source.find(name) for name in names]

        if isinstance(where, str):
            raise TypeError("the filter must be conditions, not text")
        if where is None or len(where) == 0:
            rows = source.rows
        else:
            if isinstance(where, tuple) and isinstance(where[0], str):
                condition = where
            else:
                condition = ("AND", *where)
            test = _compile(source, condition)  # all errors surface here
            known = condition[1:] if condition[0] == "AND" else [condition]
            # Only True keeps a row. Unknown is dropped, as False is.
            rows = [row for row in source.candidates(known) if test(row) is True]
        return [tuple(row[place] for place in places) for row in rows]

    def create_index(self, table: str, column: str) -> None:
        """Prepare a column for many filters of the form column = value.

        The results of select stay the same. A second call for the same column
        changes nothing. Raise ValueError for an unknown table or column.
        """
        self._find(table).build_index(column)

    def execute(self, sql: str) -> List[Row]:
        """Run one CREATE TABLE, INSERT INTO or SELECT statement.

        Return the rows of a SELECT, and an empty list for the other two. Raise
        ValueError for text that is not a valid statement, and otherwise the
        same errors as the matching method. A failed statement changes nothing.
        """
        parser = _Parser(sql)
        if parser.accept("CREATE"):
            parser.expect("TABLE")
            table = parser.name()
            schema = parser.bracket_list(parser.column_definition)
            parser.finish()
            self.create_table(table, schema)
            return []
        if parser.accept("INSERT"):
            parser.expect("INTO")
            table = parser.name()
            columns = None
            if not parser.accept("VALUES"):
                columns = parser.bracket_list(parser.name)
                parser.expect("VALUES")
            tuples = parser.comma_list(lambda: parser.bracket_list(parser.literal))
            parser.finish()
            target = self._find(table)
            # Check every row before storing the first one.
            for row in [target.make_row(values, columns) for values in tuples]:
                target.add(row)
            return []
        parser.expect("SELECT")
        columns = None if parser.accept("*") else parser.comma_list(parser.name)
        parser.expect("FROM")
        table = parser.name()
        where = parser.either() if parser.accept("WHERE") else None
        parser.finish()
        return self.select(table, columns, where)

    def _find(self, table: str) -> _Table:
        if table not in self._tables:
            raise ValueError(f"unknown table {table!r}")
        return self._tables[table]
