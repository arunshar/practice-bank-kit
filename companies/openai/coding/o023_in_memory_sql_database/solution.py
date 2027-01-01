"""o023: In-memory database with SQL-like operations."""

from __future__ import annotations

import heapq
import operator
import re
from bisect import bisect_left, bisect_right, insort
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from itertools import islice
from typing import Any

Rule = tuple[str, str, Any]  # (column, operator, value)
RowFilter = Callable[[dict[str, Any]], bool]

_OPERATORS: dict[str, Callable] = {
    "=": operator.eq, "!=": operator.ne,
    "<": operator.lt, "<=": operator.le,
    ">": operator.gt, ">=": operator.ge,
}


def _null_first(value: Any) -> tuple[bool, Any]:
    """Sort key that puts None before every real value and never compares the two."""
    return (value is not None, value)


class Database:
    """Base problem. Named tables that hold rows as dictionaries."""

    def __init__(self) -> None:
        # For each table, a row with every column set to None. It is also the schema.
        self._blank: dict[str, dict[str, None]] = {}
        self._rows: dict[str, list[dict[str, Any]]] = {}

    def create_table(self, table_name: str, columns: Sequence[str]) -> None:
        """Part 1. Create an empty table with the given column names. Return None."""
        if table_name in self._rows:
            raise ValueError(f"table {table_name!r} already exists")
        blank = dict.fromkeys(columns)
        if not blank or len(blank) != len(columns):
            raise ValueError("a table needs at least one column, and no name twice")
        self._blank[table_name] = blank
        self._rows[table_name] = []

    def insert(self, table_name: str, row: Mapping[str, Any]) -> None:
        """Part 1. Add one row, given as column to value. Return None."""
        self._check_columns(table_name, row)
        # This builds a new dictionary, so a later change to row is not seen here.
        self._rows[table_name].append({**self._blank[table_name], **row})

    def query(
        self,
        table_name: str,
        columns: Sequence[str],
        where: RowFilter | Sequence[Rule] | None = None,
        order_by: str | tuple[Sequence[str], bool] | None = None,
    ) -> list[dict[str, Any]]:
        """Parts 1 to 5. Return the matching rows with only the requested columns."""
        if order_by is None:
            sort_columns, is_ascending = [], True
        elif isinstance(order_by, str):  # Part 4: one column, ascending.
            sort_columns, is_ascending = [order_by], True
        else:  # Part 5: several columns that share one direction.
            sort_columns, is_ascending = order_by
        self._check_columns(table_name, [*columns, *sort_columns])
        rows = self._filter(table_name, where)
        if sort_columns:
            rows.sort(
                key=lambda row: [_null_first(row[column]) for column in sort_columns],
                reverse=not is_ascending,
            )
        # Project last, because a sort column may be missing from the result.
        return [{column: row[column] for column in columns} for row in rows]

    def query_mixed_order(
        self,
        table_name: str,
        columns: Sequence[str],
        where: RowFilter | Sequence[Rule] | None = None,
        order_by: Sequence[tuple[str, bool]] = (),
    ) -> list[dict[str, Any]]:
        """Variant 1. Return the same as query, where each (column, is_ascending) pair has its own direction."""
        self._check_columns(table_name, [*columns, *(column for column, _ in order_by)])
        rows = self._filter(table_name, where)
        # Stable sorts from the last key to the first keep the earlier work on ties.
        for column, is_ascending in reversed(order_by):
            rows.sort(key=lambda row, c=column: _null_first(row[c]), reverse=not is_ascending)
        return [{column: row[column] for column in columns} for row in rows]

    def _check_columns(self, table_name: str, columns: Iterable[str]) -> None:
        """Raise ValueError for an unknown table or an unknown column."""
        if table_name not in self._rows:
            raise ValueError(f"table {table_name!r} does not exist")
        for column in columns:
            if column not in self._blank[table_name]:
                raise ValueError(f"table {table_name!r} has no column {column!r}")

    def _filter(self, table_name: str, where: RowFilter | Sequence[Rule] | None) -> list[dict[str, Any]]:
        """Return a new list of the stored rows that pass, in insertion order."""
        rows = self._rows[table_name]
        if where is None:
            return list(rows)
        if callable(where):
            return [row for row in rows if where(row)]
        # Check every rule once, before any row is read.
        self._check_columns(table_name, [column for column, _, _ in where])
        for _, symbol, _ in where:
            if symbol not in _OPERATORS:
                raise ValueError(f"unknown operator {symbol!r}")
        return [row for row in rows if all(self._passes(row[column], symbol, value)
                                           for column, symbol, value in where)]

    @staticmethod
    def _passes(cell: Any, symbol: str, value: Any) -> bool:
        return cell is not None and value is not None and _OPERATORS[symbol](cell, value)


# The rest of this file is the bank's own practice version, with typed columns.

Value = int | str | None
Row = tuple[Value, ...]
Condition = tuple[str, str, Value]  # (column, operator, value)

_TYPES: dict[str, type] = {"int": int, "text": str}
_DIRECTIONS = ("asc", "desc")
_FUNCTIONS = ("count", "sum", "min", "max", "avg")


def _check_name(name: str, what: str) -> None:
    if not isinstance(name, str) or not name:
        raise ValueError(f"a {what} name must be a non-empty string")


class _Descending:
    """Wrap a sort key so that larger keys come first."""

    __slots__ = ("key",)

    def __init__(self, key: tuple[bool, Value]) -> None:
        self.key = key

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _Descending) and self.key == other.key

    def __lt__(self, other: _Descending) -> bool:
        return other.key < self.key


class _Index:
    """Pairs (value, row id) of one column in increasing order. None is left out."""

    def __init__(self, pairs: Iterable[tuple[Value, int]]) -> None:
        self._pairs = sorted(p for p in pairs if p[0] is not None)

    def add(self, value: Value, row_id: int) -> None:
        if value is not None:
            insort(self._pairs, (value, row_id))

    def remove(self, value: Value, row_id: int) -> None:
        if value is not None:
            del self._pairs[bisect_left(self._pairs, (value, row_id))]

    def span(self, op: str, value: Value) -> tuple[int, int]:
        """Half-open range of positions whose value satisfies the condition."""
        if value is None:
            return 0, 0
        if op in ("=", ">="):
            low = bisect_left(self._pairs, value, key=lambda p: p[0])
        elif op == ">":
            low = bisect_right(self._pairs, value, key=lambda p: p[0])
        else:
            low = 0
        if op in ("=", "<="):
            high = bisect_right(self._pairs, value, key=lambda p: p[0])
        elif op == "<":
            high = bisect_left(self._pairs, value, key=lambda p: p[0])
        else:
            high = len(self._pairs)
        return low, high

    def row_ids(self, span: tuple[int, int]) -> list[int]:
        return [row_id for _, row_id in self._pairs[span[0]:span[1]]]


class _Table:
    """The schema, the rows and the indexes of one table."""

    def __init__(self, columns: Sequence[tuple[str, str]]) -> None:
        if not columns:
            raise ValueError("a table needs at least one column")
        self.names: list[str] = []
        self.types: list[type] = []
        self.position: dict[str, int] = {}
        for name, type_name in columns:
            _check_name(name, "column")
            if name in self.position:
                raise ValueError(f"duplicate column {name!r}")
            if not isinstance(type_name, str) or type_name not in _TYPES:
                raise ValueError(f"unknown type {type_name!r}")
            self.position[name] = len(self.names)
            self.names.append(name)
            self.types.append(_TYPES[type_name])
        # A dict keeps insertion order, and it lets a row leave without moving others.
        self.rows: dict[int, Row] = {}
        self.next_id = 0
        self.indexes: dict[int, _Index] = {}  # column position -> index

    def locate(self, column: str) -> int:
        if not isinstance(column, str) or column not in self.position:
            raise ValueError(f"unknown column {column!r}")
        return self.position[column]

    def check_value(self, position: int, value: Value) -> None:
        # type() and not isinstance(), because bool is a subclass of int.
        if value is not None and type(value) is not self.types[position]:
            raise ValueError(f"wrong type for column {self.names[position]!r}: {value!r}")

    def compile_where(self, where: Sequence[Condition]) -> list[tuple[int, str, Value]]:
        """Check every condition once, before any row is read."""
        compiled = []
        for column, op, value in where:
            position = self.locate(column)
            if not isinstance(op, str) or op not in _OPERATORS:
                raise ValueError(f"unknown operator {op!r}")
            self.check_value(position, value)
            compiled.append((position, op, value))
        return compiled


def _satisfies(row: Row, compiled: Sequence[tuple[int, str, Value]]) -> bool:
    for position, op, value in compiled:
        cell = row[position]
        if cell is None or value is None or not _OPERATORS[op](cell, value):
            return False
    return True


class TypedDatabase:
    """Variant 2. Named tables with typed columns and SQL-like reads and writes."""

    def __init__(self) -> None:
        self._tables: dict[str, _Table] = {}
        self._examined = 0

    def _table(self, table: str) -> _Table:
        if not isinstance(table, str) or table not in self._tables:
            raise ValueError(f"unknown table {table!r}")
        return self._tables[table]

    # Create a table and insert rows.

    def create_table(self, table: str, columns: Sequence[tuple[str, str]]) -> None:
        """Create an empty table from (column, type) pairs. Return None."""
        _check_name(table, "table")
        if table in self._tables:
            raise ValueError(f"table {table!r} already exists")
        self._tables[table] = _Table(columns)

    def insert(self, table: str, row: Mapping[str, Value]) -> None:
        """Add one row given as column to value. Return None."""
        t = self._table(table)
        cells: list[Value] = [None] * len(t.names)
        for column, value in row.items():
            position = t.locate(column)
            t.check_value(position, value)
            cells[position] = value
        # Every check is done, so a bad row leaves the table unchanged.
        row_id = t.next_id
        t.next_id += 1
        t.rows[row_id] = tuple(cells)
        for position, index in t.indexes.items():
            index.add(cells[position], row_id)

    # Variant 2: projection, WHERE, ORDER BY and LIMIT.

    def _matches(self, t: _Table, compiled: Sequence[tuple[int, str, Value]]) -> Iterator[tuple[int, Row]]:
        """Yield (row id, row) for each matching row, in insertion order."""
        self._examined = 0
        best: tuple[_Index, tuple[int, int]] | None = None
        for position, op, value in compiled:
            if position in t.indexes and op != "!=":
                index = t.indexes[position]
                low, high = index.span(op, value)
                if best is None or high - low < best[1][1] - best[1][0]:
                    best = (index, (low, high))
        # Row ids grow with each insert, so sorted ids give insertion order again.
        ids: Iterable[int] = t.rows if best is None else sorted(best[0].row_ids(best[1]))
        for row_id in ids:
            row = t.rows[row_id]
            self._examined += 1
            if _satisfies(row, compiled):
                yield row_id, row

    def select(
        self,
        table: str,
        columns: Sequence[str] | None = None,
        where: Sequence[Condition] = (),
        order_by: Sequence[tuple[str, str]] = (),
        limit: int | None = None,
    ) -> list[Row]:
        """Return the chosen columns of the matching rows as a list of tuples."""
        t = self._table(table)
        if columns is None:
            columns = t.names
        if not columns:
            raise ValueError("select needs at least one column")
        projection = [t.locate(column) for column in columns]
        compiled = t.compile_where(where)
        ordering = []
        for column, direction in order_by:
            if direction not in _DIRECTIONS:
                raise ValueError(f"unknown direction {direction!r}")
            ordering.append((t.locate(column), direction == "desc"))
        if limit is not None and (type(limit) is not int or limit < 0):
            raise ValueError("limit must be an integer that is at least 0")

        if limit is not None:
            limit = min(limit, len(t.rows))  # islice rejects very large numbers
        self._examined = 0  # with limit 0 the generator below never starts
        rows: Iterable[Row] = (row for _, row in self._matches(t, compiled))
        if not ordering:
            rows = islice(rows, limit)  # stops early, and None means no limit
        elif limit is None:
            # Stable sorts from the last key to the first keep earlier work on ties.
            rows = list(rows)
            for position, descending in reversed(ordering):
                rows.sort(key=lambda r, p=position: _null_first(r[p]), reverse=descending)
        else:
            def sort_key(row: Row) -> list:
                keys = []
                for position, descending in ordering:
                    key = _null_first(row[position])
                    keys.append(_Descending(key) if descending else key)
                return keys
            rows = heapq.nsmallest(limit, rows, key=sort_key)
        # Project last, because ORDER BY may name a column that is not returned.
        return [tuple(row[p] for p in projection) for row in rows]

    # Variant 3: index.

    def create_index(self, table: str, column: str) -> None:
        """Variant 3. Prepare a column for faster conditions. Return None."""
        t = self._table(table)
        position = t.locate(column)
        if position in t.indexes:
            raise ValueError(f"column {column!r} already has an index")
        t.indexes[position] = _Index((row[position], row_id) for row_id, row in t.rows.items())

    def rows_examined(self) -> int:
        """Variant 3. Return how many rows the latest read, update or delete tested."""
        return self._examined

    # Variant 4: aggregates.

    @staticmethod
    def _check_aggregate(t: _Table, function: str, column: str | None) -> int | None:
        if function not in _FUNCTIONS:
            raise ValueError(f"unknown function {function!r}")
        if column is None:
            if function != "count":
                raise ValueError(f"{function} needs a column")
            return None
        position = t.locate(column)
        if function in ("sum", "avg") and t.types[position] is not int:
            raise ValueError(f"{function} needs an int column")
        return position

    @staticmethod
    def _combine(function: str, values: list[Value]) -> int | float | str | None:
        if function == "count":
            return len(values)
        if not values:
            return None
        if function == "sum":
            return sum(values)
        if function == "avg":
            return sum(values) / len(values)
        return min(values) if function == "min" else max(values)

    def aggregate(
        self, table: str, function: str, column: str | None = None, where: Sequence[Condition] = ()
    ) -> int | float | str | None:
        """Variant 4. Return one summary value for the matching rows."""
        t = self._table(table)
        position = self._check_aggregate(t, function, column)
        compiled = t.compile_where(where)
        values = [
            1 if position is None else row[position]
            for _, row in self._matches(t, compiled)
            if position is None or row[position] is not None
        ]
        return self._combine(function, values)

    def aggregate_by(
        self,
        table: str,
        group_column: str,
        function: str,
        column: str | None = None,
        where: Sequence[Condition] = (),
    ) -> list[tuple[Value, int | float | str | None]]:
        """Variant 4. Return (group value, summary value) pairs by increasing group value."""
        t = self._table(table)
        group_position = t.locate(group_column)
        position = self._check_aggregate(t, function, column)
        compiled = t.compile_where(where)
        groups: dict[Value, list[Value]] = {}
        for _, row in self._matches(t, compiled):
            # The group exists even when its only cell is None.
            values = groups.setdefault(row[group_position], [])
            if position is None:
                values.append(1)
            elif row[position] is not None:
                values.append(row[position])
        return [(g, self._combine(function, groups[g])) for g in sorted(groups, key=_null_first)]

    # Variant 5: update and delete.

    def update(self, table: str, changes: Mapping[str, Value], where: Sequence[Condition] = ()) -> int:
        """Variant 5. Return the number of rows that matched and were rewritten."""
        t = self._table(table)
        if not changes:
            raise ValueError("update needs at least one change")
        new_cells: dict[int, Value] = {}
        for column, value in changes.items():
            position = t.locate(column)
            t.check_value(position, value)
            new_cells[position] = value
        # Collect the matches first, so no write disturbs the read.
        matches = list(self._matches(t, t.compile_where(where)))
        for row_id, row in matches:
            cells = list(row)
            for position, value in new_cells.items():
                if position in t.indexes:
                    t.indexes[position].remove(cells[position], row_id)
                    t.indexes[position].add(value, row_id)
                cells[position] = value
            t.rows[row_id] = tuple(cells)
        return len(matches)

    def delete(self, table: str, where: Sequence[Condition] = ()) -> int:
        """Variant 5. Return the number of rows removed."""
        t = self._table(table)
        matches = list(self._matches(t, t.compile_where(where)))
        for row_id, row in matches:
            del t.rows[row_id]
            for position, index in t.indexes.items():
                index.remove(row[position], row_id)
        return len(matches)

    # Variant 6: SQL text.

    def execute(self, sql: str) -> list[Row] | None:
        """Variant 6. Return the rows of a SELECT, and None for other statements."""
        return _Statement(self, sql).run()


_TOKEN = re.compile(
    r"\s*(?:(?P<number>-?[0-9]+(?![A-Za-z0-9_]))"
    r"|(?P<string>'(?:[^']|'')*')"
    r"|(?P<word>[A-Za-z_][A-Za-z0-9_]*)"
    r"|(?P<symbol><=|>=|!=|<>|[=<>(),*;]))"
)
_KEYWORDS = frozenset(
    "CREATE TABLE INSERT INTO VALUES SELECT FROM WHERE AND ORDER BY ASC DESC LIMIT INT TEXT NULL".split()
)


def _tokenize(sql: str) -> list[tuple[str, Value]]:
    """Split the text into (kind, value) tokens and finish with ("end", None)."""
    tokens: list[tuple[str, Value]] = []
    sql = sql.rstrip()
    at = 0
    while at < len(sql):
        match = _TOKEN.match(sql, at)
        if match is None:
            raise ValueError(f"cannot read the statement at position {at}")
        kind, text = match.lastgroup, match.group(match.lastgroup)
        if kind == "number":
            tokens.append(("literal", int(text)))
        elif kind == "string":
            tokens.append(("literal", text[1:-1].replace("''", "'")))
        elif kind == "word" and text.upper() in _KEYWORDS:
            tokens.append(("keyword", text.upper()))
        elif kind == "word":
            tokens.append(("name", text))
        else:
            tokens.append(("symbol", "!=" if text == "<>" else text))
        at = match.end()
    tokens.append(("end", None))
    return tokens


class _Statement:
    """Read one statement from left to right, then call the matching method."""

    def __init__(self, database: TypedDatabase, sql: str) -> None:
        self._db = database
        self._tokens = _tokenize(sql)
        self._at = 0

    def _accept(self, kind: str, *values: str) -> bool:
        """Move past the next token when it fits."""
        token_kind, token_value = self._tokens[self._at]
        if token_kind == kind and (not values or token_value in values):
            self._at += 1
            return True
        return False

    def _expect(self, kind: str, *values: str) -> Value:
        if not self._accept(kind, *values):
            raise ValueError(f"expected {' or '.join(values) or kind}, found {self._tokens[self._at][1]!r}")
        return self._tokens[self._at - 1][1]

    def _keywords(self, *words: str) -> None:
        for word in words:
            self._expect("keyword", word)

    def _comma_list(self, read_item: Callable) -> list:
        items = [read_item()]
        while self._accept("symbol", ","):
            items.append(read_item())
        return items

    def _name(self) -> str:
        return self._expect("name")

    def _literal(self) -> Value:
        return None if self._accept("keyword", "NULL") else self._expect("literal")

    def _finish(self) -> None:
        self._accept("symbol", ";")
        self._expect("end")

    def run(self) -> list[Row] | None:
        first = self._expect("keyword", "CREATE", "INSERT", "SELECT")
        return {"CREATE": self._create, "INSERT": self._insert, "SELECT": self._select}[first]()

    def _create(self) -> None:
        self._keywords("TABLE")
        table = self._name()
        self._expect("symbol", "(")
        columns = self._comma_list(
            lambda: (self._name(), self._expect("keyword", "INT", "TEXT").lower()))
        self._expect("symbol", ")")
        self._finish()
        self._db.create_table(table, columns)

    def _insert(self) -> None:
        self._keywords("INTO")
        table = self._name()
        if self._accept("symbol", "("):
            columns = self._comma_list(self._name)
            self._expect("symbol", ")")
        else:
            columns = self._db._table(table).names
        self._keywords("VALUES")
        self._expect("symbol", "(")
        values = self._comma_list(self._literal)
        self._expect("symbol", ")")
        self._finish()
        if len(values) != len(columns) or len(set(columns)) != len(columns):
            raise ValueError("each column needs exactly one value")
        self._db.insert(table, dict(zip(columns, values)))

    def _condition(self) -> Condition:
        return self._name(), self._expect("symbol", *_OPERATORS), self._literal()

    def _order_item(self) -> tuple[str, str]:
        column = self._name()
        if self._accept("keyword", "DESC"):
            return column, "desc"
        self._accept("keyword", "ASC")
        return column, "asc"

    def _select(self) -> list[Row]:
        columns = None if self._accept("symbol", "*") else self._comma_list(self._name)
        self._keywords("FROM")
        table = self._name()
        where: list[Condition] = []
        order_by: list[tuple[str, str]] = []
        limit = None
        if self._accept("keyword", "WHERE"):
            where.append(self._condition())
            while self._accept("keyword", "AND"):
                where.append(self._condition())
        if self._accept("keyword", "ORDER"):
            self._keywords("BY")
            order_by = self._comma_list(self._order_item)
        if self._accept("keyword", "LIMIT"):
            limit = self._expect("literal")
        self._finish()
        return self._db.select(table, columns, where, order_by, limit)
