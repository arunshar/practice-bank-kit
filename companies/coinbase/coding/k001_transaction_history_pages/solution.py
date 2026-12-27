"""k001: filter transaction history and return it in pages.

The file has three layers. `list_transactions` is the simple endpoint that loops over
the rows. `InMemoryTransactionHistory` adds offset and cursor paging. The class
`SqlTransactionHistory` gives the same interface on top of a real database.
"""

from __future__ import annotations

import base64
import binascii
import json
import sqlite3
from abc import ABC, abstractmethod
from bisect import bisect_left, bisect_right, insort
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

MAX_PAGE_SIZE = 100

_INT64_MIN = -(2**63)
_INT64_MAX = 2**63 - 1
_CURSOR_VERSION = 1

_Key = tuple[int, int]  # (time, id), which is unique because the id is unique


class InvalidCursorError(ValueError):
    """A cursor is malformed, or it was issued for a different filter or sort direction."""


def _check_int(name: str, value: object, minimum: int = _INT64_MIN) -> None:
    """Reject non-integers, bools and values that a 64-bit column cannot hold."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if not minimum <= value <= _INT64_MAX:
        raise ValueError(f"{name} is out of range")


@dataclass(frozen=True)
class Transaction:
    """One ledger row. Ids and codes are positive, and the amount may be negative.

    A field with a wrong type or an illegal value raises ValueError.
    """

    time: int
    id: int
    user_id: int
    currency: int
    amount: int

    def __post_init__(self) -> None:
        for name, minimum in (
            ("time", _INT64_MIN), ("id", 1), ("user_id", 1), ("currency", 1), ("amount", _INT64_MIN)
        ):
            value = getattr(self, name)
            # type() is used because isinstance(True, int) is true.
            if type(value) is not int or not minimum <= value <= _INT64_MAX:
                raise ValueError(f"{name} must be an integer from {minimum} to {_INT64_MAX}")


@dataclass(frozen=True)
class TransactionFilter:
    """The optional conditions of a request. None means that the condition is absent.

    The time range is start_time <= time < end_time. A start after the end raises
    ValueError, and so does a field with a wrong type or an illegal value.
    """

    start_time: int | None = None
    end_time: int | None = None
    user_id: int | None = None
    currency: int | None = None

    def __post_init__(self) -> None:
        if self.start_time is not None:
            _check_int("start_time", self.start_time)
        if self.end_time is not None:
            _check_int("end_time", self.end_time)
        if self.user_id is not None:
            _check_int("user_id", self.user_id, 1)
        if self.currency is not None:
            _check_int("currency", self.currency, 1)
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.start_time > self.end_time
        ):
            raise ValueError("start_time must not be after end_time")

    def matches(self, row: Transaction) -> bool:
        """Return True when the row satisfies every condition that is present."""
        return (
            (self.start_time is None or row.time >= self.start_time)
            and (self.end_time is None or row.time < self.end_time)
            and (self.user_id is None or row.user_id == self.user_id)
            and (self.currency is None or row.currency == self.currency)
        )


@dataclass(frozen=True)
class OffsetPage:
    """One page by position, plus the count of all rows that match the filter."""

    items: tuple[Transaction, ...]
    offset: int
    limit: int
    total: int


@dataclass(frozen=True)
class CursorPage:
    """One page by cursor. A cursor is None when no row lies on that side of the page."""

    items: tuple[Transaction, ...]
    next_cursor: str | None
    prev_cursor: str | None


def list_transactions(
    rows: Iterable[Transaction],
    where: TransactionFilter | None = None,
    newest_first: bool = False,
) -> list[Transaction]:
    """Return a list of every matching row.

    Rows are ordered by time and then by id. With newest_first the whole order is
    reversed, including the order of ids at one time. No filter means that all rows match.
    """
    where = where or TransactionFilter()
    return sorted(
        (row for row in rows if where.matches(row)),
        key=lambda row: (row.time, row.id),
        reverse=newest_first,
    )


def _encode_cursor(where: TransactionFilter, newest_first: bool, row: Transaction) -> str:
    """Pack the query and the position of one row into a URL-safe string."""
    fields = [
        _CURSOR_VERSION,
        int(newest_first),
        where.start_time,
        where.end_time,
        where.user_id,
        where.currency,
        row.time,
        row.id,
    ]
    raw = json.dumps(fields, separators=(",", ":")).encode("ascii")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def _decode_cursor(token: str, where: TransactionFilter, newest_first: bool) -> _Key:
    """Return the (time, id) position in the token, or raise InvalidCursorError."""
    if not isinstance(token, str):
        raise InvalidCursorError("cursor must be a string")
    try:
        raw = base64.b64decode(token.encode("ascii"), altchars=b"-_", validate=True)
        fields = json.loads(raw)
    except (ValueError, binascii.Error, RecursionError) as error:
        raise InvalidCursorError("cursor is malformed") from error
    if not isinstance(fields, list) or len(fields) != 8:
        raise InvalidCursorError("cursor is malformed")
    time, row_id = fields[-2:]
    try:
        _check_int("time", time)
        _check_int("id", row_id, 1)
    except ValueError as error:
        raise InvalidCursorError("cursor is malformed") from error
    # Building the token again checks the version, the direction and the filter at once.
    position = Transaction(time, row_id, 1, 1, 0)
    if token != _encode_cursor(where, newest_first, position):
        raise InvalidCursorError("cursor belongs to a different query")
    return time, row_id


def _check_limit(limit: int) -> None:
    _check_int("limit", limit, 1)
    if limit > MAX_PAGE_SIZE:
        raise ValueError(f"limit must be at most {MAX_PAGE_SIZE}")


class TransactionHistory(ABC):
    """The service boundary. Every storage backend answers the same calls the same way."""

    @abstractmethod
    def add(self, row: Transaction) -> None:
        """Store one row. A repeated id raises ValueError and changes nothing."""

    @abstractmethod
    def _count(self, where: TransactionFilter) -> int:
        """Count the matching rows."""

    @abstractmethod
    def _fetch(
        self,
        where: TransactionFilter,
        descending: bool,
        count: int,
        skip: int = 0,
        above: _Key | None = None,
        below: _Key | None = None,
    ) -> list[Transaction]:
        """Return up to `count` matching rows with above < (time, id) < below."""

    def page_by_offset(
        self,
        where: TransactionFilter | None = None,
        limit: int = 20,
        offset: int = 0,
        newest_first: bool = False,
    ) -> OffsetPage:
        """Return up to `limit` matching rows after skipping the first `offset` of them.

        Rows are ordered by time and then by id, and newest_first reverses that order.
        An offset at or past the end gives an empty page. A limit outside
        1..MAX_PAGE_SIZE or a negative offset raises ValueError.
        """
        where = where or TransactionFilter()
        _check_limit(limit)
        _check_int("offset", offset, 0)
        items = self._fetch(where, newest_first, limit, skip=offset)
        return OffsetPage(tuple(items), offset, limit, self._count(where))

    def page_by_cursor(
        self,
        where: TransactionFilter | None = None,
        limit: int = 20,
        after: str | None = None,
        before: str | None = None,
        newest_first: bool = False,
    ) -> CursorPage:
        """Return up to `limit` matching rows next to a cursor.

        Without a cursor the page is the first one. `after` takes the next_cursor of a
        page and returns the rows that follow it. `before` takes the prev_cursor of a page
        and returns the rows that come just ahead of it. Both keep the display order, which
        is time and then id, reversed when newest_first is set. An empty page has no
        cursors. Passing both cursors or a limit outside 1..MAX_PAGE_SIZE raises
        ValueError. A bad cursor raises InvalidCursorError.
        """
        where = where or TransactionFilter()
        _check_limit(limit)
        if after is not None and before is not None:
            raise ValueError("pass after or before, but not both")
        forward = before is None
        token = after if forward else before
        anchor = None if token is None else _decode_cursor(token, where, newest_first)

        # Walk away from the anchor. A backward page walks against the display order.
        descending = newest_first if forward else not newest_first
        above, below = (None, anchor) if descending else (anchor, None)
        walked = self._fetch(where, descending, limit + 1, above=above, below=below)
        more_ahead = len(walked) > limit  # the extra row only proves that more rows exist
        walked = walked[:limit]
        if not walked:
            return CursorPage((), None, None)

        # One row on the near side is enough to know whether the way back is open.
        more_behind = False
        if anchor is not None:
            near = (walked[0].time, walked[0].id)
            above, below = (near, None) if descending else (None, near)
            more_behind = bool(
                self._fetch(where, not descending, 1, above=above, below=below)
            )

        items = walked if forward else walked[::-1]
        has_next, has_prev = (
            (more_ahead, more_behind) if forward else (more_behind, more_ahead)
        )
        return CursorPage(
            tuple(items),
            _encode_cursor(where, newest_first, items[-1]) if has_next else None,
            _encode_cursor(where, newest_first, items[0]) if has_prev else None,
        )


class InMemoryTransactionHistory(TransactionHistory):
    """Transaction history held in process memory."""

    def __init__(self, rows: Iterable[Transaction] = ()) -> None:
        """Store the given rows. A repeated id raises ValueError."""
        self._by_id: dict[int, Transaction] = {}
        # One sorted key list per (user or None, currency or None). None means "any".
        self._keys: defaultdict[tuple[int | None, int | None], list[_Key]] = defaultdict(list)
        # Sorting first turns every insertion below into a cheap append.
        for row in sorted(rows, key=lambda row: (row.time, row.id)):
            self.add(row)

    def add(self, row: Transaction) -> None:
        """Store one row. A repeated id raises ValueError and changes nothing."""
        if row.id in self._by_id:
            raise ValueError(f"duplicate transaction id {row.id}")
        self._by_id[row.id] = row
        for user in (None, row.user_id):
            for currency in (None, row.currency):
                insort(self._keys[user, currency], (row.time, row.id))

    def _bounds(self, where: TransactionFilter) -> tuple[list[_Key], int, int]:
        """Return the key list for the filter and the slice that the time range covers."""
        keys = self._keys.get((where.user_id, where.currency), [])
        # The 1-tuple (t,) sorts before every (t, id), so it marks the start of time t.
        low = 0 if where.start_time is None else bisect_left(keys, (where.start_time,))
        high = len(keys) if where.end_time is None else bisect_left(keys, (where.end_time,))
        return keys, low, high

    def _count(self, where: TransactionFilter) -> int:
        _, low, high = self._bounds(where)
        return high - low

    def _fetch(
        self,
        where: TransactionFilter,
        descending: bool,
        count: int,
        skip: int = 0,
        above: _Key | None = None,
        below: _Key | None = None,
    ) -> list[Transaction]:
        keys, low, high = self._bounds(where)
        if above is not None:
            low = max(low, bisect_right(keys, above))
        if below is not None:
            high = min(high, bisect_left(keys, below))
        if descending:
            stop = max(low, high - skip)
            chosen = keys[max(low, stop - count) : stop][::-1]
        else:
            start = min(high, low + skip)
            chosen = keys[start : max(start, min(high, start + count))]
        return [self._by_id[row_id] for _, row_id in chosen]


class SqlTransactionHistory(TransactionHistory):
    """Transaction history held in a SQL database."""

    def __init__(self, connection: sqlite3.Connection, rows: Iterable[Transaction] = ()) -> None:
        """Create the table when it is missing, then store the given rows.

        A repeated id raises ValueError, and then none of the given rows is stored.
        """
        self._db = connection
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY,
                time INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                currency INTEGER NOT NULL,
                amount INTEGER NOT NULL
            );
            CREATE INDEX IF NOT EXISTS tx_time ON transactions (time, id);
            CREATE INDEX IF NOT EXISTS tx_user ON transactions (user_id, time, id);
            CREATE INDEX IF NOT EXISTS tx_currency ON transactions (currency, time, id);
            CREATE INDEX IF NOT EXISTS tx_user_currency
                ON transactions (user_id, currency, time, id);
            """
        )
        self._insert(rows)

    def add(self, row: Transaction) -> None:
        """Store one row. A repeated id raises ValueError and changes nothing."""
        self._insert([row])

    def _insert(self, rows: Iterable[Transaction]) -> None:
        """Store all the rows in one database transaction, or none of them."""
        try:
            with self._db:  # commits at the end, and rolls back when an insert fails
                self._db.executemany(
                    "INSERT INTO transactions (time, id, user_id, currency, amount)"
                    " VALUES (?, ?, ?, ?, ?)",
                    ((row.time, row.id, row.user_id, row.currency, row.amount) for row in rows),
                )
        except sqlite3.IntegrityError as error:
            raise ValueError("duplicate transaction id") from error

    @staticmethod
    def _where_sql(
        where: TransactionFilter, above: _Key | None = None, below: _Key | None = None
    ) -> tuple[str, list[int]]:
        """Build the WHERE clause. Values travel as parameters and never as SQL text.

        A key inside the time range already implies the range bound on its side. Sending
        only the tighter one stops the planner from seeking to the start of the range and
        walking all the way to the cursor.
        """
        start, end = where.start_time, where.end_time
        if above is not None and start is not None and above[0] >= start:
            start = None
        if below is not None and end is not None and below[0] < end:
            end = None
        clauses: list[str] = []
        values: list[int] = []
        for clause, value in (
            ("time >= ?", start),
            ("time < ?", end),
            ("user_id = ?", where.user_id),
            ("currency = ?", where.currency),
        ):
            if value is not None:
                clauses.append(clause)
                values.append(value)
        for clause, key in (("(time, id) > (?, ?)", above), ("(time, id) < (?, ?)", below)):
            if key is not None:
                clauses.append(clause)
                values.extend(key)
        return (" WHERE " + " AND ".join(clauses) if clauses else ""), values

    def _count(self, where: TransactionFilter) -> int:
        clause, values = self._where_sql(where)
        return self._db.execute(
            f"SELECT COUNT(*) FROM transactions{clause}", values
        ).fetchone()[0]

    def _fetch(
        self,
        where: TransactionFilter,
        descending: bool,
        count: int,
        skip: int = 0,
        above: _Key | None = None,
        below: _Key | None = None,
    ) -> list[Transaction]:
        clause, values = self._where_sql(where, above, below)
        way = "DESC" if descending else "ASC"
        found = self._db.execute(
            f"SELECT time, id, user_id, currency, amount FROM transactions{clause}"
            f" ORDER BY time {way}, id {way} LIMIT ? OFFSET ?",
            [*values, count, skip],
        )
        return [Transaction(*fields) for fields in found]
