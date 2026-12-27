"""Validate stored store coordinates against a paid geocoding service."""

from __future__ import annotations

import csv
import json
import math
import re
import tempfile
import unicodedata
import zlib
from typing import Callable, Iterable, Iterator, NamedTuple, Optional, Sequence

Point = tuple[float, float]  # (latitude, longitude) in degrees
Geocoder = Callable[[str], Optional[Point]]

EARTH_RADIUS_M = 6_371_000.0

MATCH = "match"
MISMATCH = "mismatch"
NOT_FOUND = "not_found"
BAD_ROW = "bad_row"
UNCHECKED = "unchecked"
UNVERIFIED = "unverified"

CSV_COLUMNS = ("store_id", "address", "latitude", "longitude")


class StoreRow(NamedTuple):
    """One store: its id, its address, and its stored point in degrees."""

    store_id: str
    address: str
    latitude: Optional[float]
    longitude: Optional[float]


class GeocodeError(Exception):
    """The geocoding service failed to answer, and a new try may succeed."""


# ---------------------------------------------------------------- helpers

_COMMA = re.compile(r"\s*,\s*")
_DECIMAL = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?")
_FAILED = object()  # marks an address whose every attempt raised an error


def normalize_address(address: str) -> str:
    """Return the cleaned text of an address.

    Letter case, the amount of white space, and white space around commas do
    not affect the result. Every other difference is kept.
    """
    # NFC joins a letter with its accent. NFKC would be unsafe here, because it
    # turns "10½" into "101⁄2" and so changes a house number.
    text = unicodedata.normalize("NFC", address).casefold()
    text = unicodedata.normalize("NFC", text)
    text = " ".join(text.split())
    return _COMMA.sub(", ", text).strip()


def distance_m(a: Point, b: Point) -> float:
    """Return the great-circle distance in meters between two points."""
    lat1, lat2 = math.radians(a[0]), math.radians(b[0])
    half_dlat = (lat2 - lat1) / 2
    # remainder() takes the short way around, so 180 and -180 differ by exactly 0.
    half_dlon = math.radians(math.remainder(b[1] - a[1], 360.0)) / 2
    # Haversine formula. It stays accurate for points that are close together.
    h = (
        math.sin(half_dlat) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(half_dlon) ** 2
    )
    # Rounding can push h just above 1 for opposite points on the globe.
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(min(1.0, h)))


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_point(latitude: object, longitude: object) -> bool:
    # NaN fails both comparisons, so it needs no special case.
    return (
        _is_number(latitude)
        and _is_number(longitude)
        and -90 <= latitude <= 90
        and -180 <= longitude <= 180
    )


def _key_of(row: StoreRow) -> Optional[str]:
    """Return the grouping key of a row, or None when the row is bad."""
    if not isinstance(row.address, str) or not _is_point(row.latitude, row.longitude):
        return None
    key = normalize_address(row.address)
    return key if any(ch.isalnum() for ch in key) else None


def _check_tolerance(tolerance_m: float) -> None:
    if not (_is_number(tolerance_m) and 0 <= tolerance_m < math.inf):
        raise ValueError("tolerance_m must be a finite number that is at least 0")


def _check_count(name: str, value: int, smallest: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < smallest:
        raise ValueError(f"{name} must be an integer that is at least {smallest}")


def _checked_answer(answer: Optional[Point]) -> Optional[Point]:
    """Reject a malformed answer before it can mark rows as wrong."""
    if answer is None:
        return None
    if len(answer) != 2 or not _is_point(answer[0], answer[1]):
        raise ValueError(f"the geocoder returned an invalid point: {answer!r}")
    return answer


def _judge(row: StoreRow, truth: Optional[Point], tolerance_m: float) -> str:
    if truth is None:
        return NOT_FOUND
    gap = distance_m((row.latitude, row.longitude), truth)
    return MATCH if gap <= tolerance_m else MISMATCH


# ----------------------------------------------------------- base problem


def validate_rows(
    rows: Iterable[StoreRow], geocode: Geocoder, tolerance_m: float = 100.0
) -> Iterator[tuple[str, str]]:
    """Yield (store_id, status) for each row, in input order.

    The status is MATCH, MISMATCH, NOT_FOUND or BAD_ROW. Rows are read one at a
    time, and geocode is called as few times as the rules allow.
    """
    _check_tolerance(tolerance_m)  # runs now, before the first row is read
    return _validate_stream(rows, geocode, tolerance_m)


def _validate_stream(
    rows: Iterable[StoreRow], geocode: Geocoder, tolerance_m: float
) -> Iterator[tuple[str, str]]:
    answers: dict[str, Optional[Point]] = {}  # cleaned address -> answer
    for row in rows:
        key = _key_of(row)
        if key is None:
            yield row.store_id, BAD_ROW
            continue
        # Test membership, because None is a stored "not found" answer.
        if key not in answers:
            answers[key] = _checked_answer(geocode(row.address))
        yield row.store_id, _judge(row, answers[key], tolerance_m)


def _parse_decimal(text: str) -> Optional[float]:
    # float() alone would also accept "1_0", "nan" and non-ASCII digits.
    text = text.strip()
    return float(text) if _DECIMAL.fullmatch(text) else None


def validate_csv(
    lines: Iterable[str], geocode: Geocoder, tolerance_m: float = 100.0
) -> Iterator[tuple[str, str]]:
    """Yield (store_id, status) for each data row of CSV text, in file order.

    The header must name store_id, address, latitude and longitude, or the
    function raises ValueError. A row with missing or extra fields is BAD_ROW.
    """
    reader = csv.DictReader(lines)
    missing = [c for c in CSV_COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        raise ValueError(f"missing CSV columns: {missing}")
    return validate_rows(_parse_rows(reader), geocode, tolerance_m)


def _parse_rows(reader: csv.DictReader) -> Iterator[StoreRow]:
    for record in reader:
        store_id = record["store_id"] or ""
        # DictReader puts extra fields under the key None and fills short rows
        # with the value None. An unquoted comma in an address causes the first.
        if None in record or None in record.values():
            yield StoreRow(store_id, "", None, None)
            continue
        yield StoreRow(
            store_id,
            record["address"],
            _parse_decimal(record["latitude"]),
            _parse_decimal(record["longitude"]),
        )


# --------------------------------------------------------------- variants


def _collect(
    rows: Sequence[StoreRow],
) -> tuple[list[Optional[str]], dict[str, str], dict[str, int]]:
    """Return the key of each row, the first text per key, and rows per key."""
    keys = [_key_of(row) for row in rows]
    first_text: dict[str, str] = {}
    row_count: dict[str, int] = {}
    for row, key in zip(rows, keys):
        if key is not None:
            first_text.setdefault(key, row.address)
            row_count[key] = row_count.get(key, 0) + 1
    return keys, first_text, row_count


def validate_rows_in_batches(
    rows: Sequence[StoreRow],
    geocode_many: Callable[[list[str]], Sequence[Optional[Point]]],
    batch_size: int,
    tolerance_m: float = 100.0,
) -> list[tuple[str, str]]:
    """Return (store_id, status) for each row, in input order.

    geocode_many takes 1 to batch_size addresses and returns one answer per
    address in the same order. It is called as few times as possible.
    """
    _check_tolerance(tolerance_m)
    _check_count("batch_size", batch_size, 1)
    keys, first_text, _ = _collect(rows)
    waiting = list(first_text)
    answers: dict[str, Optional[Point]] = {}
    for start in range(0, len(waiting), batch_size):
        batch = waiting[start : start + batch_size]
        replies = geocode_many([first_text[key] for key in batch])
        if len(replies) != len(batch):
            raise ValueError("the geocoder returned the wrong number of answers")
        for key, reply in zip(batch, replies):
            answers[key] = _checked_answer(reply)
    return [
        (row.store_id, BAD_ROW if key is None else _judge(row, answers[key], tolerance_m))
        for row, key in zip(rows, keys)
    ]


def validate_with_budget(
    rows: Sequence[StoreRow],
    geocode: Geocoder,
    max_calls: int,
    tolerance_m: float = 100.0,
) -> list[tuple[str, str]]:
    """Return (store_id, status) for each row, in input order.

    At most max_calls calls are made, and as few rows as possible get the
    status UNCHECKED. On a tie, the address that appears first is called.
    """
    _check_tolerance(tolerance_m)
    _check_count("max_calls", max_calls, 0)
    keys, first_text, row_count = _collect(rows)
    # sorted() is stable and the dict keeps first-seen order, so ties resolve
    # to the address that appears first.
    chosen = sorted(row_count, key=lambda key: -row_count[key])[:max_calls]
    answers = {key: _checked_answer(geocode(first_text[key])) for key in chosen}
    result = []
    for row, key in zip(rows, keys):
        if key is None:
            status = BAD_ROW
        elif key not in answers:
            status = UNCHECKED
        else:
            status = _judge(row, answers[key], tolerance_m)
        result.append((row.store_id, status))
    return result


def validate_with_retries(
    rows: Iterable[StoreRow],
    geocode: Geocoder,
    max_attempts: int,
    tolerance_m: float = 100.0,
) -> Iterator[tuple[str, str]]:
    """Yield (store_id, status) for each row, in input order.

    A call that raises GeocodeError may be tried again. Each address gets at
    most max_attempts tries in the whole run. If all of them fail, every row
    with that address gets the status UNVERIFIED.
    """
    _check_tolerance(tolerance_m)
    _check_count("max_attempts", max_attempts, 1)
    return _validate_retrying(rows, geocode, max_attempts, tolerance_m)


def _validate_retrying(
    rows: Iterable[StoreRow], geocode: Geocoder, max_attempts: int, tolerance_m: float
) -> Iterator[tuple[str, str]]:
    answers: dict[str, object] = {}
    for row in rows:
        key = _key_of(row)
        if key is None:
            yield row.store_id, BAD_ROW
            continue
        if key not in answers:
            answers[key] = _FAILED
            for _ in range(max_attempts):
                try:
                    answers[key] = _checked_answer(geocode(row.address))
                    break
                except GeocodeError:
                    pass  # production code waits here, longer after each failure
        truth = answers[key]
        if truth is _FAILED:
            yield row.store_id, UNVERIFIED
        else:
            yield row.store_id, _judge(row, truth, tolerance_m)


def validate_low_memory(
    rows: Iterable[StoreRow],
    geocode: Geocoder,
    max_files: int,
    tolerance_m: float = 100.0,
) -> Iterator[tuple[int, str]]:
    """Yield (row_index, status) for each row, in any order.

    Row indices start at 0. At most max_files temporary files are open
    at once. geocode is called no more often than in validate_rows.
    """
    _check_tolerance(tolerance_m)
    _check_count("max_files", max_files, 1)
    return _validate_partitioned(rows, geocode, max_files, tolerance_m)


def _validate_partitioned(
    rows: Iterable[StoreRow], geocode: Geocoder, partitions: int, tolerance_m: float
) -> Iterator[tuple[int, str]]:
    files = []
    try:
        for _ in range(partitions):
            files.append(tempfile.TemporaryFile("w+", encoding="utf-8"))
        # Equal keys share a hash, so one address never spans two files.
        for index, row in enumerate(rows):
            key = _key_of(row)
            if key is None:
                yield index, BAD_ROW
                continue
            slot = zlib.crc32(key.encode("utf-8", "surrogatepass")) % partitions
            record = [index, row.address, row.latitude, row.longitude]
            files[slot].write(json.dumps(record) + "\n")
        for file in files:
            file.seek(0)
            part = (StoreRow(i, a, lat, lon) for i, a, lat, lon in map(json.loads, file))
            # The dictionary of answers is dropped after each file.
            yield from _validate_stream(part, geocode, tolerance_m)
    finally:
        for file in files:
            file.close()  # closing a TemporaryFile also deletes it
