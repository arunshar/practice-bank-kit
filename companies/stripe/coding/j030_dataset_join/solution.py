"""SQL-style joins over tables given as lists of comma-separated strings."""
from __future__ import annotations

import csv
from typing import Iterable, Iterator, Sequence

_Row = list[str]


# ---------------------------------------------------------------- reading and writing rows

def _split(line: str, quoted: bool) -> _Row:
    """Cut one line into fields."""
    if not quoted:
        if "\n" in line or "\r" in line:
            raise ValueError(f"line break inside a row: {line!r}")
        return line.split(",")
    # csv.reader would silently drop a final line break, so reject it here. A line break
    # inside quotes is never last, because the closing quote follows it.
    if line.endswith(("\n", "\r")):
        raise ValueError(f"line break at the end of a row: {line!r}")
    try:
        records = list(csv.reader([line], strict=True))
    except csv.Error as error:
        raise ValueError(f"bad quoting in {line!r}: {error}") from error
    # csv.reader gives an empty record for "", but here "" is one empty field.
    return records[0] if records and records[0] else [""]


def _join_fields(fields: _Row, quoted: bool) -> str:
    """Turn fields back into one line."""
    if quoted:
        fields = [
            '"' + f.replace('"', '""') + '"' if any(c in f for c in ',"\r\n') else f
            for f in fields
        ]
    return ",".join(fields)


def _open_table(lines: Iterable[str], name: str, quoted: bool) -> tuple[_Row, Iterator[_Row]]:
    """Return the checked header and an iterator over the checked rows."""
    if isinstance(lines, str):
        raise ValueError(f"the {name} table must be a list of strings, not one string")
    source = iter(lines)
    first = next(source, None)
    if first is None:
        raise ValueError(f"the {name} table has no header")
    header = _split(first, quoted)
    if "" in header or len(set(header)) != len(header):
        raise ValueError(f"the {name} header has an empty or repeated column name")

    def rows() -> Iterator[_Row]:
        for number, line in enumerate(source, start=1):
            fields = _split(line, quoted)
            if len(fields) != len(header):
                raise ValueError(
                    f"{name} row {number} has {len(fields)} fields, expected {len(header)}"
                )
            yield fields

    return header, rows()


def _positions(header: _Row, keys: Sequence[str], name: str) -> list[int]:
    """Return the index of each key column."""
    place = {column: position for position, column in enumerate(header)}
    for key in keys:
        if key not in place:
            raise ValueError(f"the {name} table has no column {key!r}")
    return [place[key] for key in keys]


def _output_header(left_header: _Row, right_names: _Row) -> _Row:
    """Left names, then the right names that are not keys, renamed when they clash."""
    taken = set(left_header)
    header = left_header + [f"right_{n}" if n in taken else n for n in right_names]
    if len(set(header)) != len(header):
        raise ValueError("two output columns would have the same name")
    return header


# ---------------------------------------------------------------- the join itself

def _join(
    left: Iterable[str],
    right: Iterable[str],
    left_keys: Sequence[str],
    right_keys: Sequence[str],
    keep_left: bool,
    keep_right: bool,
    quoted: bool = False,
    unique_right: bool = False,
) -> list[str]:
    """Join the tables. Every public list-based function is a thin wrapper around this."""
    left_header, left_rows = _open_table(left, "left", quoted)
    right_header, right_rows_iter = _open_table(right, "right", quoted)
    left_at = _positions(left_header, left_keys, "left")
    right_at = _positions(right_header, right_keys, "right")
    key_positions = set(right_at)
    extra_at = [i for i in range(len(right_header)) if i not in key_positions]
    header = _output_header(left_header, [right_header[i] for i in extra_at])

    # Index the right table: key value -> positions of its rows, in input order.
    right_rows = list(right_rows_iter)
    index: dict[tuple[str, ...], list[int]] = {}
    for position, row in enumerate(right_rows):
        key = tuple(row[i] for i in right_at)
        if "" in key:
            continue  # an empty key never matches, so it stays out of the index
        if unique_right and key in index:
            raise ValueError(f"key {key} appears more than once in the right table")
        index.setdefault(key, []).append(position)

    output = [_join_fields(header, quoted)]
    blank = [""] * len(extra_at)
    matched = [False] * len(right_rows)

    for row in left_rows:
        # A left key with an empty part is never in the index, so it finds no match.
        matches = index.get(tuple(row[i] for i in left_at), [])
        for position in matches:
            matched[position] = True
            other = right_rows[position]
            output.append(_join_fields(row + [other[i] for i in extra_at], quoted))
        if not matches and keep_left:
            output.append(_join_fields(row + blank, quoted))

    if keep_right:
        for position, other in enumerate(right_rows):
            if not matched[position]:
                row = [""] * len(left_header)
                for to, source in zip(left_at, right_at):
                    row[to] = other[source]
                output.append(_join_fields(row + [other[i] for i in extra_at], quoted))
    return output


def inner_join(left: list[str], right: list[str], key: str) -> list[str]:
    """Part 1. Return the output header and one combined row per left row that has a match.

    Raise ValueError when a non-empty key value appears twice in the right table.
    """
    return _join(left, right, [key], [key], False, False, unique_right=True)


def left_join(left: list[str], right: list[str], key: str) -> list[str]:
    """Part 2. Return the output header and one row per left row, with empty fields for the
    right columns when there is no match.

    Raise ValueError when a non-empty key value appears twice in the right table.
    """
    return _join(left, right, [key], [key], True, False, unique_right=True)


def join_data_set(
    left: list[str], right: list[str], key: str, skip_unmatched: bool = False
) -> list[str]:
    """Parts 3 and 4. Return the output header and one row per matching pair.

    A left row with no match appears once with empty right fields, or is left out when
    skip_unmatched is true.
    """
    return _join(left, right, [key], [key], not skip_unmatched, False)


# ---------------------------------------------------------------- variant 1: general join

def join_tables(
    left: list[str],
    right: list[str],
    left_keys: Sequence[str],
    right_keys: Sequence[str] | None = None,
    how: str = "inner",
    quoted: bool = False,
) -> list[str]:
    """Return the join on one or more key columns, as a header and rows.

    right_keys defaults to left_keys. how is "inner", "left", "right" or "full". Unmatched
    right rows come last. With quoted=True, fields may be wrapped in double quotes.
    """
    if right_keys is None:
        right_keys = left_keys
    for keys in (left_keys, right_keys):
        if isinstance(keys, str) or not keys or len(set(keys)) != len(keys):
            raise ValueError("keys must be a non-empty list of different column names")
    if len(left_keys) != len(right_keys):
        raise ValueError("left_keys and right_keys must have the same length")
    if how not in ("inner", "left", "right", "full"):
        raise ValueError(f"unknown join type {how!r}")
    return _join(
        left, right, left_keys, right_keys,
        keep_left=how in ("left", "full"),
        keep_right=how in ("right", "full"),
        quoted=quoted,
    )


# ---------------------------------------------------------------- variant 2: sorted streams

def _sorted_rows(rows: Iterator[_Row], at: int, name: str) -> Iterator[_Row]:
    """Pass rows through and raise ValueError when the key decreases."""
    previous = ""  # the smallest string
    for row in rows:
        if row[at] < previous:
            raise ValueError(f"the {name} table is not sorted at key {row[at]!r}")
        previous = row[at]
        yield row


def join_sorted_streams(
    left: Iterable[str], right: Iterable[str], key: str, skip_unmatched: bool = False
) -> Iterator[str]:
    """Yield the same strings as join_data_set for two inputs that are sorted by the key.

    Neither input is held in memory as a whole. Raise ValueError when a key decreases.
    Errors appear while the result is being read.
    """
    left_header, left_rows = _open_table(left, "left", False)
    right_header, right_rows = _open_table(right, "right", False)
    left_at = _positions(left_header, [key], "left")[0]
    right_at = _positions(right_header, [key], "right")[0]
    extra_names = [n for n in right_header if n != key]
    yield ",".join(_output_header(left_header, extra_names))

    left_rows = _sorted_rows(left_rows, left_at, "left")
    right_rows = _sorted_rows(right_rows, right_at, "right")
    blank = [""] * len(extra_names)
    group_key = ""         # the key of the right rows held in group
    group: list[_Row] = []  # right fields without the key, for group_key only
    ahead = next(right_rows, None)  # the first right row that is not yet used

    for row in left_rows:
        wanted = row[left_at]
        if wanted != group_key:
            # Left keys never decrease, so smaller right keys are finished with.
            group_key, group = wanted, []
            while ahead is not None and ahead[right_at] < wanted:
                ahead = next(right_rows, None)
            while ahead is not None and ahead[right_at] == wanted:
                group.append(ahead[:right_at] + ahead[right_at + 1:])
                ahead = next(right_rows, None)
        # An empty key equals the starting group_key, so its group is always empty.
        for extra in group:
            yield ",".join(row + extra)
        if not group and not skip_unmatched:
            yield ",".join(row + blank)

    for _ in right_rows:  # check the rest of the right table
        pass
