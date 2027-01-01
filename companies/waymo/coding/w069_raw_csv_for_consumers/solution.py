"""w069: Turn raw CSV text into a form that other teams can use."""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Iterable, Iterator, Mapping
from datetime import date
from typing import NamedTuple


class RowError(NamedTuple):
    """One problem in a row. The column is None when the number of fields is wrong."""

    kind: str  # "missing_field", "extra_field" or "wrong_type"
    column: str | None
    detail: str


class CheckedRow(NamedTuple):
    """One data row with its verdict, its typed values and its original fields."""

    line_number: int  # 1 is the first line of the text
    is_valid: bool
    errors: tuple[RowError, ...]
    values: dict[str, object]
    raw: tuple[str, ...]


Record = tuple[int, list[str]]  # line number and fields


# ---------------------------------------------------------------- reading lines


def _plain_records(lines: Iterable[str]) -> Iterator[Record]:
    """Split each line at its commas and skip empty lines. Quotes have no meaning here."""
    for number, line in enumerate(lines, start=1):
        line = line.removesuffix("\n").removesuffix("\r")
        if line:
            yield number, line.split(",")


def _header(records: Iterator[Record]) -> list[str]:
    _, columns = next(records, (0, []))
    if not columns:
        raise ValueError("the text has no header")
    if not all(name.strip() for name in columns):
        raise ValueError("the header has an empty column name")
    if len(set(columns)) != len(columns):
        raise ValueError("the header repeats a column name")
    return columns


def _clean(text: str) -> tuple[list[str], list[list[str]]]:
    records = _plain_records(text.split("\n"))
    columns = _header(records)
    rows = []
    for number, fields in records:
        if len(fields) != len(columns):
            raise ValueError(f"line {number} has {len(fields)} fields, expected {len(columns)}")
        rows.append(fields)
    return columns, rows


# ---------------------------------------------------------------- base problem: clean data


def parse_rows(text: str) -> list[dict[str, str]]:
    """Return one dict per row, from column name to field text.

    Quoted fields, other separators and other encodings are not handled. Raise ValueError for a bad header or for a row with the wrong number of fields.
    """
    columns, rows = _clean(text)
    return [dict(zip(columns, fields)) for fields in rows]


def parse_columns(text: str) -> dict[str, list[str]]:
    """Return one list of field texts per column, all in row order.

    Raise ValueError for a bad header or for a row with the wrong number of fields.
    """
    columns, rows = _clean(text)
    return {name: [fields[i] for fields in rows] for i, name in enumerate(columns)}


# ---------------------------------------------------------------- follow-up: corrupted rows


def _to_int(text: str) -> int:
    if not re.fullmatch(r"[+-]?[0-9]+", text):  # int() alone would accept "1_000" and " 5"
        raise ValueError(text)
    return int(text)


def _to_float(text: str) -> float:
    if not re.fullmatch(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?", text):
        raise ValueError(text)
    if not math.isfinite(number := float(text)):
        raise ValueError(text)
    return number


def _to_bool(text: str) -> bool:
    if text.lower() not in ("true", "false"):
        raise ValueError(text)
    return text.lower() == "true"


def _to_date(text: str) -> date:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        raise ValueError(text)
    return date.fromisoformat(text)


_CONVERT: dict[str, Callable[[str], object]] = {
    "int": _to_int,
    "float": _to_float,
    "bool": _to_bool,
    "date": _to_date,
    "str": str,
}


def _check(records: Iterator[Record], schema: Mapping[str, str] | None) -> Iterator[CheckedRow]:
    columns = _header(records)
    schema = dict(schema or {})
    if unknown := schema.keys() - set(columns):
        raise ValueError(f"the schema names unknown columns: {sorted(unknown)}")
    if bad := [kind for kind in schema.values() if kind not in _CONVERT]:
        raise ValueError(f"unknown types in the schema: {bad}")
    kinds = [schema.get(name, "str") for name in columns]

    for number, fields in records:
        errors: list[RowError] = []
        values: dict[str, object] = {}
        if len(fields) != len(columns):
            # Nobody can tell which field is missing or extra, so no field gets a column.
            kind = "missing_field" if len(fields) < len(columns) else "extra_field"
            errors.append(RowError(kind, None, f"expected {len(columns)} fields, found {len(fields)}"))
        else:
            for name, kind, text in zip(columns, kinds, fields):
                values[name] = None
                if text == "":
                    errors.append(RowError("missing_field", name, "the field is empty"))
                    continue
                try:
                    values[name] = _CONVERT[kind](text)
                except ValueError:
                    errors.append(RowError("wrong_type", name, f"expected {kind}, found {text!r}"))
        yield CheckedRow(number, not errors, tuple(errors), values, tuple(fields))


def parse_checked(
    text: str, schema: Mapping[str, str] | None = None, quoted: bool = False
) -> list[CheckedRow]:
    """Return every data row with its errors. No row is dropped.

    The schema maps column names to "int", "float", "bool", "date" or "str". Columns that
    it does not name are "str". Raise ValueError for a bad header or a bad schema.
    """
    records = _quoted_records(text) if quoted else _plain_records(text.split("\n"))
    return list(_check(records, schema))


# ---------------------------------------------------------------- variants


def iter_checked(
    lines: Iterable[str], schema: Mapping[str, str] | None = None
) -> Iterator[CheckedRow]:
    """Variant 1: Yield the checked rows one by one while the lines arrive.

    A bad header or schema raises ValueError when the first row is requested.
    """
    return _check(_plain_records(lines), schema)


def infer_schema(text: str, min_share: float = 0.9) -> dict[str, str]:
    """Variant 2: Return a type name for each column, judged from the fields themselves.

    The type that fits most of the non-empty fields is chosen when its share is at least
    min_share, and "str" otherwise. Rows with the wrong number of fields are ignored. Raise
    ValueError for a bad header or share.
    """
    if not 0 < min_share <= 1:
        raise ValueError("min_share must be above 0 and at most 1")
    records = _plain_records(text.split("\n"))
    columns = _header(records)
    filled = [0] * len(columns)
    fits = [dict.fromkeys(("int", "float", "bool", "date"), 0) for _ in columns]
    for _, fields in records:
        if len(fields) != len(columns):
            continue
        for i, field in enumerate(fields):
            if field == "":
                continue
            filled[i] += 1
            for kind in fits[i]:
                # A number would lose the zeros of an id such as 00123.
                if kind in ("int", "float") and re.match(r"[+-]?0[0-9]", field):
                    continue
                try:
                    _CONVERT[kind](field)
                except ValueError:
                    continue
                fits[i][kind] += 1
    schema = {}
    for name, total, counts in zip(columns, filled, fits):
        # Every int also fits float, so a column with both becomes float. A tie gives int.
        best = max(counts, key=counts.__getitem__)
        schema[name] = best if total and counts[best] / total >= min_share else "str"
    return schema


_UNQUOTED = re.compile(r"[^,\n]*")


def _quoted_records(text: str) -> Iterator[Record]:
    """Read records whose fields may stand in double quotes and hold commas or line ends."""
    at, line = 0, 1
    while at < len(text):
        first_line, fields, any_quote = line, [], False
        while True:  # one field per turn
            if text.startswith('"', at):
                any_quote = True
                parts, at = [], at + 1
                while True:
                    end = text.find('"', at)
                    if end < 0:
                        raise ValueError(f"a quote in the row at line {first_line} never closes")
                    parts.append(text[at:end])
                    at = end + 1
                    if not text.startswith('"', at):
                        break
                    parts.append('"')  # two quotes inside a quoted field mean one
                    at += 1
                field = "".join(parts)
                line += field.count("\n")
                if text[at : at + 2] in ("\r", "\r\n"):
                    at += 1
            else:
                match = _UNQUOTED.match(text, at)
                field, at = match.group(), match.end()
                if not text.startswith(",", at):
                    field = field.removesuffix("\r")
            fields.append(field)
            if text.startswith(",", at):
                at += 1
                continue
            if at < len(text) and text[at] != "\n":
                raise ValueError(f"text follows a closing quote on line {line}")
            at += 1
            line += 1
            break
        if fields != [""] or any_quote:
            yield first_line, fields


def read_quoted_records(text: str) -> list[list[str]]:
    """Variant 3: Return the fields of every record, header included.

    A field in double quotes may hold commas, line ends and "" for one quote. Raise
    ValueError for a quote that never closes and for text after a closing quote.
    """
    return [fields for _, fields in _quoted_records(text)]
