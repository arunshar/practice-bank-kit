"""Cursor pagination over sorted logs (q021).

The public functions share one contract. The log is sorted by (timestamp, id), and a
cursor is a text token that the caller stores and sends back without reading it.
"""

import base64
import heapq
import json
import sqlite3
from typing import Callable, List, NamedTuple, Optional, Sequence, Tuple


class LogEntry(NamedTuple):
    """One log line. The id is unique across the whole log."""

    timestamp: int
    id: int
    message: str


class Page(NamedTuple):
    """One page of results, plus the cursor for the next call or None."""

    entries: List
    next_cursor: Optional[str]


# --- Cursor tokens -----------------------------------------------------------
# A token is URL-safe base64 over the JSON list [kind, a, b]. The kind stops a token
# made by one family of functions from being accepted by the other.

_BY_ENTRY = "entry"  # a = timestamp, b = id of the last entry that was consumed
_BY_COUNT = "count"  # a = timestamp, b = entries already consumed at that timestamp


def _encode(kind: str, first: int, second: int) -> str:
    raw = json.dumps([kind, first, second], separators=(",", ":"))
    return base64.urlsafe_b64encode(raw.encode("ascii")).decode("ascii")


def _decode(token: str, kind: str) -> Tuple[int, int]:
    """Return the two integers in a token, or raise ValueError."""
    if not isinstance(token, str):
        raise ValueError("cursor must be a string")
    try:
        fields = json.loads(base64.urlsafe_b64decode(token.encode("ascii")))
    except (ValueError, RecursionError):  # covers bad base64, bad text and bad JSON
        raise ValueError("malformed cursor") from None
    # type() is used here because isinstance(True, int) is True.
    if (
        not isinstance(fields, list)
        or len(fields) != 3
        or type(fields[1]) is not int
        or type(fields[2]) is not int
    ):
        raise ValueError("malformed cursor")
    # The base64 decoder skips stray characters, so accept only the exact form we issue.
    # This comparison also rejects a token of the other kind.
    if _encode(kind, fields[1], fields[2]) != token:
        raise ValueError("malformed cursor")
    return fields[1], fields[2]


# --- Shared helpers ----------------------------------------------------------


def _check_positive(name: str, value: int) -> None:
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def _key(entry: LogEntry) -> Tuple[int, int]:
    return entry.timestamp, entry.id


def _first_index(size: int, is_right_side: Callable[[int], bool]) -> int:
    """Return the first index in range(size) that passes the test, or size.

    The test must be False for a prefix of the indices and True for the rest.
    """
    low, high = 0, size
    while low < high:
        middle = (low + high) // 2
        if is_right_side(middle):
            high = middle
        else:
            low = middle + 1
    return low


def _start_after(logs: Sequence[LogEntry], cursor: Optional[str]) -> int:
    """Return the index of the first entry whose key is greater than the cursor."""
    if cursor is None:
        return 0
    position = _decode(cursor, _BY_ENTRY)
    return _first_index(len(logs), lambda i: _key(logs[i]) > position)


# --- Base problem ------------------------------------------------------------


def get_page(logs: Sequence[LogEntry], limit: int, cursor: Optional[str] = None) -> Page:
    """Return up to limit entries that come after the cursor, oldest first.

    A cursor of None starts at the oldest entry. next_cursor is None when no entry
    follows this page. Raise ValueError for a bad limit or a malformed cursor.
    """
    _check_positive("limit", limit)
    start = _start_after(logs, cursor)
    end = min(start + limit, len(logs))
    entries = list(logs[start:end])
    has_more = end < len(logs)
    return Page(entries, cursor_for(entries[-1]) if has_more else None)


def cursor_for(entry: LogEntry) -> str:
    """Return the cursor that marks the position of this entry in the log."""
    return _encode(_BY_ENTRY, entry.timestamp, entry.id)


# --- Variants ----------------------------------------------------------------


def tail_page(logs: Sequence[LogEntry], limit: int, cursor: Optional[str] = None) -> Page:
    """Return the same entries as get_page, for a reader that polls a growing log.

    next_cursor is the position after this page, even when the page reaches the end.
    An empty page returns the cursor that came in.
    """
    entries = get_page(logs, limit, cursor).entries
    return Page(entries, cursor_for(entries[-1]) if entries else cursor)


def get_previous_page(
    logs: Sequence[LogEntry], limit: int, cursor: Optional[str] = None
) -> Page:
    """Return the limit entries that come just before the cursor, oldest first.

    A cursor of None starts from the end of the log. next_cursor leads further back,
    and it is None when no earlier entry exists.
    """
    _check_positive("limit", limit)
    end = len(logs)
    if cursor is not None:
        position = _decode(cursor, _BY_ENTRY)
        end = _first_index(len(logs), lambda i: _key(logs[i]) >= position)
    start = max(0, end - limit)
    entries = list(logs[start:end])
    return Page(entries, cursor_for(entries[0]) if start > 0 else None)


def get_page_newest_first(
    logs: Sequence[LogEntry], limit: int, cursor: Optional[str] = None
) -> Page:
    """Return up to limit entries that come before the cursor, newest first.

    A cursor of None starts at the newest entry. next_cursor leads to older entries.
    """
    page = get_previous_page(logs, limit, cursor)
    return Page(page.entries[::-1], page.next_cursor)


def get_matching_page(
    logs: Sequence[LogEntry],
    limit: int,
    matches: Callable[[LogEntry], bool],
    max_examined: int,
    cursor: Optional[str] = None,
) -> Page:
    """Return up to limit entries after the cursor that pass the matches test.

    Look at no more than max_examined entries in one call, and stop once the page is
    full. next_cursor is None only when every entry up to the end has been examined.
    """
    _check_positive("limit", limit)
    _check_positive("max_examined", max_examined)
    index = _start_after(logs, cursor)
    stop = min(index + max_examined, len(logs))
    entries: List[LogEntry] = []
    while index < stop and len(entries) < limit:
        if matches(logs[index]):
            entries.append(logs[index])
        index += 1
    # The cursor marks the last entry examined, which may not be the last one returned.
    return Page(entries, cursor_for(logs[index - 1]) if index < len(logs) else None)


def get_page_from_shards(
    shards: Sequence[Sequence[LogEntry]], limit: int, cursor: Optional[str] = None
) -> Page:
    """Return one page over several logs as if they were a single sorted log.

    Each shard is sorted on its own, and ids are unique across all shards.
    """
    _check_positive("limit", limit)
    heap = []  # (timestamp, id, shard number, index in that shard)
    for number, shard in enumerate(shards):
        index = _start_after(shard, cursor)
        if index < len(shard):
            heap.append((*_key(shard[index]), number, index))
    heapq.heapify(heap)

    entries: List[LogEntry] = []
    while heap and len(entries) < limit:
        _, _, number, index = heap[0]
        shard = shards[number]
        entries.append(shard[index])
        if index + 1 < len(shard):
            heapq.heapreplace(heap, (*_key(shard[index + 1]), number, index + 1))
        else:
            heapq.heappop(heap)
    return Page(entries, cursor_for(entries[-1]) if heap else None)


def get_page_without_ids(
    logs: Sequence[Tuple[int, str]], limit: int, cursor: Optional[str] = None
) -> Page:
    """Return one page of an append-only log of (timestamp, message) pairs.

    The pairs have no id, and equal pairs may repeat. New pairs only join at the end.
    A deletion inside the timestamp group at the cursor can make the page skip pairs.
    """
    _check_positive("limit", limit)

    def first_at_or_after(timestamp: int) -> int:
        return _first_index(len(logs), lambda i: logs[i][0] >= timestamp)

    start = 0
    if cursor is not None:
        timestamp, consumed = _decode(cursor, _BY_COUNT)
        if consumed < 1:
            raise ValueError("malformed cursor")
        after_group = _first_index(len(logs), lambda i: logs[i][0] > timestamp)
        start = min(first_at_or_after(timestamp) + consumed, after_group)
    end = min(start + limit, len(logs))
    entries = list(logs[start:end])
    if end == len(logs):
        return Page(entries, None)
    last_timestamp = entries[-1][0]
    consumed = end - first_at_or_after(last_timestamp)
    return Page(entries, _encode(_BY_COUNT, last_timestamp, consumed))


_SQL_MAX = 2**63 - 1  # the largest SQLite integer


def get_page_sql(
    connection: sqlite3.Connection, limit: int, cursor: Optional[str] = None
) -> Page:
    """Return the get_page result from the table logs(timestamp, id, message).

    Raise ValueError also for a cursor whose numbers do not fit in 64 bits.
    """
    _check_positive("limit", limit)
    where, parameters = "", []
    if cursor is not None:
        where = "WHERE (timestamp, id) > (?, ?)"
        parameters.extend(_decode(cursor, _BY_ENTRY))
    # One extra row shows whether another page exists. SQLite integers have 64 bits, and
    # no table holds that many rows, so a larger limit can be cut without any effect.
    parameters.append(min(limit + 1, _SQL_MAX))
    query = f"SELECT timestamp, id, message FROM logs {where} ORDER BY timestamp, id LIMIT ?"
    try:
        rows = connection.execute(query, parameters).fetchall()
    except OverflowError:  # the cursor holds a number that no row can have
        raise ValueError("cursor is out of range") from None
    entries = [LogEntry(*row) for row in rows[:limit]]
    return Page(entries, cursor_for(entries[-1]) if len(rows) > limit else None)
