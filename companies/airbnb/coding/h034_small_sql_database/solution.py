"""A small in-memory database with typed tables, inserts and filtered selects.

Base problem: Engine.create_table, Engine.insert, Engine.select and the predicates
Variant 1:    Engine.create_index, for equality and range filters
Variant 2:    Engine.group_by
Variant 3:    Engine.join
Variant 4:    Engine.begin and Transaction
Variant 5:    Engine.execute, which takes SQL text
"""

from __future__ import annotations

import math
import operator
import re
from bisect import bisect_left, bisect_right, insort
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

Value = Union[int, float, str, None]  # None stands for NULL
Row = Dict[str, Value]  # a row is a dictionary from column name to value

MAX_DEPTH = 100
"""The deepest nesting of And, Or, Not or brackets that a filter may have."""

_TYPES = ("INT", "FLOAT", "TEXT")
_AGGREGATES = ("COUNT", "SUM", "AVG", "MIN", "MAX")
_RESERVED = {
    "AND", "OR", "NOT", "IS", "NULL", "SELECT", "FROM", "WHERE",
    "CREATE", "TABLE", "INSERT", "INTO", "VALUES",
}
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class ConflictError(Exception):
    """Another writer changed a table that this transaction also changed."""


# --------------------------------------------------------------------- checks

def _check_name(name: str) -> None:
    if not isinstance(name, str):
        raise TypeError(f"a name must be text, not {name!r}")
    if not _NAME.fullmatch(name) or name.upper() in _RESERVED:
        raise ValueError(f"invalid name {name!r}")


def _as_names(items: Sequence[str]) -> List[str]:
    """Copy a list of names. A string would split into letters, and a set has no order."""
    if not isinstance(items, (list, tuple)):
        raise TypeError(f"names must be a list, not {type(items).__name__}")
    names = list(items)
    if any(not isinstance(name, str) for name in names):
        raise TypeError("every name must be text")
    if len(set(names)) != len(names):
        raise ValueError("a name is listed twice")
    return names


def _check_type(kind: str, value: Value) -> None:
    """Raise unless the value can be compared with a column of this type."""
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


def _stored(kind: str, value: Value) -> Value:
    """Check a value for storage and return it in the form of its column."""
    _check_type(kind, value)
    if kind == "INT" and isinstance(value, float):
        raise TypeError(f"{value!r} does not fit a column of type INT")
    if kind == "FLOAT" and value is not None:
        try:
            return float(value)
        except OverflowError:
            raise ValueError("the number is too large for FLOAT") from None
    return value


# ----------------------------------------------------------------- predicates

class Predicate:
    """A condition on one row."""

    def matches(self, row: Row) -> Optional[bool]:
        """Return True, False, or None for unknown.

        The row must hold every column that the condition names.
        """
        raise NotImplementedError


@dataclass(frozen=True)
class Comparison(Predicate):
    """Compare a column with a constant. Use Eq, Ne, Lt, Le, Gt or Ge."""

    column: str
    value: Value

    def matches(self, row: Row) -> Optional[bool]:
        """Return the result of the comparison, or None when a side is missing."""
        cell = row[self.column]
        if cell is None or self.value is None:
            return None
        return self._compare(cell, self.value)

    @staticmethod
    def _compare(cell: Any, value: Any) -> bool:
        raise NotImplementedError


class Eq(Comparison):
    """column = value"""

    _compare = staticmethod(operator.eq)


class Ne(Comparison):
    """column != value"""

    _compare = staticmethod(operator.ne)


class Lt(Comparison):
    """column < value"""

    _compare = staticmethod(operator.lt)


class Le(Comparison):
    """column <= value"""

    _compare = staticmethod(operator.le)


class Gt(Comparison):
    """column > value"""

    _compare = staticmethod(operator.gt)


class Ge(Comparison):
    """column >= value"""

    _compare = staticmethod(operator.ge)


@dataclass(frozen=True)
class IsNull(Predicate):
    """True when the column has no value. The answer is never unknown."""

    column: str

    def matches(self, row: Row) -> Optional[bool]:
        """Return True when the value is missing, and False when it is there."""
        return row[self.column] is None


def _checked_parts(parts: Tuple[Predicate, ...]) -> Tuple[Predicate, ...]:
    if not parts:
        raise ValueError("at least one condition is required")
    if any(not isinstance(part, Predicate) for part in parts):
        raise TypeError("every part must be a predicate")
    return parts


def _combine(parts: Tuple[Predicate, ...], row: Row, settles: bool) -> Optional[bool]:
    """Ask each part in turn, and stop at the first answer that settles the result."""
    result: Optional[bool] = not settles
    for part in parts:
        answer = part.matches(row)
        if answer is settles:
            return settles
        if answer is None:
            result = None
    return result


class And(Predicate):
    """True when every part is true. One false part makes it false."""

    def __init__(self, *parts: Predicate) -> None:
        self.parts = _checked_parts(parts)

    def matches(self, row: Row) -> Optional[bool]:
        """Return True, False, or None for unknown."""
        return _combine(self.parts, row, settles=False)


class Or(Predicate):
    """True when some part is true, even next to an unknown part."""

    def __init__(self, *parts: Predicate) -> None:
        self.parts = _checked_parts(parts)

    def matches(self, row: Row) -> Optional[bool]:
        """Return True, False, or None for unknown."""
        return _combine(self.parts, row, settles=True)


class Not(Predicate):
    """The opposite of one condition. Not unknown is unknown."""

    def __init__(self, part: Predicate) -> None:
        if not isinstance(part, Predicate):
            raise TypeError("the part must be a predicate")
        self.part = part

    def matches(self, row: Row) -> Optional[bool]:
        """Return the opposite answer, or None when the part is unknown."""
        answer = self.part.matches(row)
        return None if answer is None else not answer


# ---------------------------------------------------------------------- table

class _Table:
    """A schema, its rows, and optional indexes. A row id is a position in rows."""

    def __init__(self, columns: Mapping[str, str]) -> None:
        if not isinstance(columns, Mapping):
            raise TypeError("columns must map each name to a type")
        if not columns:
            raise ValueError("a table needs at least one column")
        for name, kind in columns.items():
            _check_name(name)
            if kind not in _TYPES:
                raise ValueError(f"unknown type {kind!r}")
        self.types: Dict[str, str] = dict(columns)
        self.rows: List[Row] = []
        # column -> value -> row ids, in rising order
        self.hashed: Dict[str, Dict[Value, List[int]]] = {}
        # column -> (value, row id) pairs, in sorted order
        self.ordered: Dict[str, List[Tuple[Any, int]]] = {}
        # A shared table is part of a snapshot, so it must be copied before a write.
        self.shared = False

    def copy(self) -> _Table:
        """Return a table that can change alone. Stored rows never change, so both use them."""
        twin = _Table(self.types)
        twin.rows = list(self.rows)
        twin.hashed = {
            column: {value: list(found) for value, found in buckets.items()}
            for column, buckets in self.hashed.items()
        }
        twin.ordered = {column: list(pairs) for column, pairs in self.ordered.items()}
        return twin

    def kind(self, column: str) -> str:
        """Return the type of the column."""
        if not isinstance(column, str) or column not in self.types:
            raise ValueError(f"unknown column {column!r}")
        return self.types[column]

    def make_row(self, given: Mapping[str, Value]) -> Row:
        """Check the values and return a full row, without storing it."""
        if not isinstance(given, Mapping):
            raise TypeError("a row must map column names to values")
        for name in given:
            self.kind(name)
        return {name: _stored(kind, given.get(name)) for name, kind in self.types.items()}

    def add(self, row: Row) -> None:
        row_id = len(self.rows)
        self.rows.append(row)
        for column, buckets in self.hashed.items():
            if row[column] is not None:  # no comparison is true for a missing value
                buckets.setdefault(row[column], []).append(row_id)
        for column, pairs in self.ordered.items():
            if row[column] is not None:
                insort(pairs, (row[column], row_id))

    def build_index(self, column: str, kind: str) -> None:
        self.kind(column)
        present = [
            (row[column], row_id)
            for row_id, row in enumerate(self.rows)
            if row[column] is not None
        ]
        if kind == "ordered":
            self.ordered[column] = sorted(present)
        elif kind == "hash":
            buckets: Dict[Value, List[int]] = {}
            for value, row_id in present:
                buckets.setdefault(value, []).append(row_id)
            self.hashed[column] = buckets
        else:
            raise ValueError(f"unknown index kind {kind!r}")

    def check(self, where: Optional[Predicate]) -> None:
        """Raise unless the whole filter fits this table. Read no row."""
        if where is None:
            return
        if not isinstance(where, Predicate):
            raise TypeError("the filter must be a predicate")
        waiting = [(where, 0)]
        while waiting:
            part, depth = waiting.pop()
            if isinstance(part, (And, Or, Not)):
                if depth >= MAX_DEPTH:
                    raise ValueError("the filter is nested too deeply")
                inner = (part.part,) if isinstance(part, Not) else part.parts
                waiting.extend((child, depth + 1) for child in inner)
            elif isinstance(part, IsNull):
                self.kind(part.column)
            elif isinstance(part, Comparison):
                _check_type(self.kind(part.column), part.value)
            else:
                raise TypeError(f"unsupported predicate {type(part).__name__}")

    def matching(self, where: Optional[Predicate]) -> List[Row]:
        """Check the filter, then return the rows for which it is true, in order."""
        self.check(where)
        if where is None:
            return self.rows
        rows = self.rows
        row_ids = self._candidates(where)
        if row_ids is not None:
            rows = [self.rows[row_id] for row_id in row_ids]
        # Only True keeps a row. Unknown is dropped, as False is.
        return [row for row in rows if where.matches(row) is True]

    def _candidates(self, where: Predicate) -> Optional[List[int]]:
        """Return sorted ids that include every match, or None when no index helps."""
        best: Optional[Tuple[int, List[Any], int, int]] = None
        needed = [where]  # every condition in this list must be true for a match
        while needed:
            part = needed.pop()
            if isinstance(part, And):
                needed.extend(part.parts)
            elif isinstance(part, Comparison) and part.value is not None:
                found = self._lookup(part)
                if found is not None:
                    source, low, high = found
                    if best is None or high - low < best[0]:
                        best = (high - low, source, low, high)
        if best is None:
            return None
        _, source, low, high = best
        ids = [item[1] if isinstance(item, tuple) else item for item in source[low:high]]
        return sorted(ids)

    def _lookup(self, part: Comparison) -> Optional[Tuple[List[Any], int, int]]:
        """Return (index entries, low, high) that hold the matches of one comparison."""
        if isinstance(part, Eq) and part.column in self.hashed:
            bucket = self.hashed[part.column].get(part.value, [])
            return bucket, 0, len(bucket)
        if part.column not in self.ordered:
            return None
        pairs = self.ordered[part.column]
        # (value,) sorts before every (value, row id), and (value, inf) after them.
        before = bisect_left(pairs, (part.value,))
        after = bisect_right(pairs, (part.value, math.inf))
        if isinstance(part, Eq):
            return pairs, before, after
        if isinstance(part, Lt):
            return pairs, 0, before
        if isinstance(part, Le):
            return pairs, 0, after
        if isinstance(part, Gt):
            return pairs, after, len(pairs)
        if isinstance(part, Ge):
            return pairs, before, len(pairs)
        return None  # a comparison that is added later must not be read as a range


def _aggregate(function: str, values: List[Any]) -> Value:
    """Apply one function to the values of a group, without the missing ones."""
    if function == "COUNT":
        return len(values)
    if not values:
        return None
    if function in ("MIN", "MAX"):
        return min(values) if function == "MIN" else max(values)
    try:
        result = sum(values) if function == "SUM" else sum(values) / len(values)
    except OverflowError:
        raise ValueError("the result is too large for FLOAT") from None
    if isinstance(result, float) and not math.isfinite(result):
        raise ValueError("the result is too large for FLOAT")
    return result


# ------------------------------------------------------------------- SQL text

_SYMBOLS = {"=": Eq, "!=": Ne, "<>": Ne, "<": Lt, "<=": Le, ">": Gt, ">=": Ge}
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
    def either(self) -> Predicate:
        parts = [self.both()]
        while self.accept("OR"):
            parts.append(self.both())
        return parts[0] if len(parts) == 1 else Or(*parts)

    def both(self) -> Predicate:
        parts = [self.single()]
        while self.accept("AND"):
            parts.append(self.single())
        return parts[0] if len(parts) == 1 else And(*parts)

    def single(self) -> Predicate:
        negated = self.accept("NOT")
        if negated or self.accept("("):
            self.depth += 1
            if self.depth > MAX_DEPTH:
                raise ValueError("the filter is nested too deeply")
            if negated:
                inner: Predicate = Not(self.single())
            else:
                inner = self.either()
                self.expect(")")
            self.depth -= 1
            return inner
        column = self.name()
        if self.accept("IS"):
            negated = self.accept("NOT")
            self.expect("NULL")
            return Not(IsNull(column)) if negated else IsNull(column)
        symbol = self.tokens[self.at][1]
        if symbol not in _SYMBOLS:
            raise ValueError(f"expected an operator but found {symbol or 'the end'}")
        self.at += 1
        return _SYMBOLS[symbol](column, self.literal())


# --------------------------------------------------------------------- engine

class Engine:
    """A set of named tables that live in memory."""

    def __init__(self) -> None:
        """Start with no tables."""
        self._tables: Dict[str, _Table] = {}

    def create_table(self, name: str, columns: Mapping[str, str]) -> None:
        """Create an empty table. columns maps each column name to its type.

        A type is "INT", "FLOAT" or "TEXT". Raise ValueError for an invalid or
        used name, an unknown type, or no columns, and TypeError for a name that
        is not text or columns that are not a mapping.
        """
        _check_name(name)
        if name in self._tables:
            raise ValueError(f"table {name!r} already exists")
        self._tables[name] = _Table(columns)

    def insert(self, table: str, row: Mapping[str, Value]) -> None:
        """Add one row at the end of the table. row maps column names to values.

        A column that is left out becomes None. Raise ValueError for an unknown
        name, and TypeError for a value of the wrong type. When an error is
        raised, the table is unchanged.
        """
        full = self._find(table).make_row(row)
        self._writable(table).add(full)

    def select(self, table: str, columns: Optional[Sequence[str]] = None,
               where: Optional[Predicate] = None) -> List[Row]:
        """Return the chosen columns of every matching row, in insertion order.

        Each result is a dictionary. Without columns, it holds all of them in
        table order. Raise ValueError for an unknown or repeated name, and
        TypeError for a filter value that does not fit the type of its column.
        """
        source = self._find(table)
        names = list(source.types) if columns is None else _as_names(columns)
        if not names:
            raise ValueError("select at least one column")
        for name in names:
            source.kind(name)
        return [{name: row[name] for name in names} for row in source.matching(where)]

    def create_index(self, table: str, column: str, kind: str = "hash") -> None:
        """Prepare a column for many filters. The results of select stay the same.

        kind is "hash" for filters with Eq, or "ordered" for Eq and ranges.
        Raise ValueError for an unknown table, column or kind.
        """
        self._find(table).kind(column)
        if kind not in ("hash", "ordered"):
            raise ValueError(f"unknown index kind {kind!r}")
        self._writable(table).build_index(column, kind)

    def group_by(self, table: str, keys: Sequence[str],
                 aggregates: Mapping[str, Tuple[str, str]],
                 where: Optional[Predicate] = None) -> List[Row]:
        """Return one dictionary per group of rows with equal keys.

        aggregates maps an output name to (function, column). A function is
        COUNT, SUM, AVG, MIN or MAX, and ("COUNT", "*") counts rows. Groups
        appear in the order of their first row. Without keys there is exactly
        one group. Raise ValueError for an unknown or repeated name or function,
        and TypeError for SUM or AVG of a TEXT column.
        """
        source = self._find(table)
        key_names = _as_names(keys)
        for name in key_names:
            source.kind(name)
        if not isinstance(aggregates, Mapping):
            raise TypeError("aggregates must map output names to pairs")
        for output, (function, column) in aggregates.items():
            _check_name(output)
            if output in key_names:
                raise ValueError(f"{output!r} is already a key")
            if function not in _AGGREGATES:
                raise ValueError(f"unknown function {function!r}")
            if (function, column) != ("COUNT", "*"):
                if source.kind(column) == "TEXT" and function in ("SUM", "AVG"):
                    raise TypeError(f"{function} needs a numeric column")
        if not key_names and not aggregates:
            raise ValueError("ask for at least one key or aggregate")

        groups: Dict[Tuple[Value, ...], List[Row]] = {}
        if not key_names:
            groups[()] = []
        for row in source.matching(where):
            groups.setdefault(tuple(row[name] for name in key_names), []).append(row)
        result = []
        for key, rows in groups.items():
            line: Row = dict(zip(key_names, key))
            for output, (function, column) in aggregates.items():
                if column == "*":
                    line[output] = len(rows)
                else:
                    present = [row[column] for row in rows if row[column] is not None]
                    line[output] = _aggregate(function, present)
            result.append(line)
        return result

    def join(self, left: str, right: str, on: Tuple[str, str]) -> List[Row]:
        """Return the pairs of rows whose two columns are equal.

        on is (column of left, column of right). Output names have the form
        "table.column". Pairs follow the order of left, and then of right. A
        missing value matches nothing. Raise ValueError for an unknown name or
        equal tables, and TypeError when a TEXT column meets a number.
        """
        first, second = self._find(left), self._find(right)
        if left == right:
            raise ValueError("joining a table with itself is not supported")
        left_column, right_column = on
        kinds = (first.kind(left_column), second.kind(right_column))
        if kinds.count("TEXT") == 1:
            raise TypeError("the two columns cannot be compared")
        partners: Dict[Value, List[Row]] = {}
        for row in second.rows:
            if row[right_column] is not None:
                partners.setdefault(row[right_column], []).append(row)
        result = []
        for row in first.rows:
            for partner in partners.get(row[left_column], []):
                pair = {f"{left}.{name}": value for name, value in row.items()}
                pair.update({f"{right}.{name}": value for name, value in partner.items()})
                result.append(pair)
        return result

    def begin(self) -> Transaction:
        """Return a transaction that sees the tables as they are now."""
        return Transaction(self)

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
            definitions = parser.bracket_list(parser.column_definition)
            parser.finish()
            _as_names([name for name, _ in definitions])  # refuse a repeated name
            self.create_table(table, dict(definitions))
            return []
        if parser.accept("INSERT"):
            parser.expect("INTO")
            table = parser.name()
            names = None
            if not parser.accept("VALUES"):
                names = _as_names(parser.bracket_list(parser.name))
                parser.expect("VALUES")
            tuples = parser.comma_list(lambda: parser.bracket_list(parser.literal))
            parser.finish()
            target = self._find(table)
            if names is None:
                names = list(target.types)
            # Check every row before storing the first one.
            full = []
            for values in tuples:
                if len(values) != len(names):
                    raise ValueError(f"{len(names)} columns but {len(values)} values")
                full.append(target.make_row(dict(zip(names, values))))
            target = self._writable(table)
            for row in full:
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
        if not isinstance(table, str) or table not in self._tables:
            raise ValueError(f"unknown table {table!r}")
        return self._tables[table]

    def _writable(self, table: str) -> _Table:
        """Return the table for a write, and copy it first if a snapshot holds it."""
        current = self._tables[table]
        if current.shared:
            current = self._tables[table] = current.copy()
        return current


class Transaction:
    """A private view of an engine. Nothing is visible outside before commit."""

    def __init__(self, engine: Engine) -> None:
        """Take a snapshot of the engine. Use Engine.begin to call this."""
        self._engine = engine
        self._before = dict(engine._tables)
        for table in self._before.values():
            table.shared = True
        self._view: Optional[Engine] = Engine()
        self._view._tables = dict(self._before)

    def insert(self, table: str, row: Mapping[str, Value]) -> None:
        """Add one row that only this transaction sees until commit.

        The errors are those of Engine.insert. Raise ValueError after the end
        of the transaction.
        """
        self._open().insert(table, row)

    def select(self, table: str, columns: Optional[Sequence[str]] = None,
               where: Optional[Predicate] = None) -> List[Row]:
        """Return matching rows of the snapshot and of this transaction's inserts.

        The rules and the errors are those of Engine.select. Raise ValueError
        after the end of the transaction.
        """
        return self._open().select(table, columns, where)

    def commit(self) -> None:
        """Make the inserts visible in the engine, all at once.

        Raise ConflictError and change nothing when somebody else wrote to one
        of the same tables after the snapshot. The transaction ends in both cases.
        """
        view = self._open()
        self._view = None
        changed = {
            name: table
            for name, table in view._tables.items()
            if table is not self._before[name]
        }
        for name in changed:
            if self._engine._tables[name] is not self._before[name]:
                raise ConflictError(f"table {name!r} changed after the snapshot")
        self._engine._tables.update(changed)

    def rollback(self) -> None:
        """Drop the inserts and end the transaction."""
        self._open()
        self._view = None

    def _open(self) -> Engine:
        if self._view is None:
            raise ValueError("the transaction has ended")
        return self._view
