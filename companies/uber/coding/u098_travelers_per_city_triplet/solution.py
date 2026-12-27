"""Distinct travelers for each run of three consecutive cities."""

from __future__ import annotations

import os
import tempfile
import zlib
from collections import Counter, defaultdict
from typing import Iterable

Trip = tuple[str, int, str]
Row = tuple[str, str, str, int]

_DIGITS = frozenset("0123456789")
_MAX_FILES = 128  # stays well under the usual limit on open files


def _parse_number(token: str) -> int:
    # str.isdigit would also accept non-ASCII digits, so check each character.
    if not token or any(ch not in _DIGITS for ch in token):
        raise ValueError(f"not a non-negative integer: {token!r}")
    return int(token)


def _parse_line(line: str) -> Trip:
    parts = line.split()
    if len(parts) != 3:
        raise ValueError(f"expected 'name timestamp city', got {line!r}")
    name, stamp, city = parts
    return name, _parse_number(stamp), city


def _check_trip(name: str, stamp: int, city: str) -> None:
    for text in (name, city):
        if not isinstance(text, str) or text.split() != [text]:
            raise ValueError(f"bad name or city: {text!r}")
    # bool is a subclass of int, so reject it by name.
    if not isinstance(stamp, int) or isinstance(stamp, bool) or stamp < 0:
        raise ValueError(f"bad timestamp: {stamp!r}")


def _count(trips: Iterable[Trip]) -> Counter:
    """Map each triplet to its number of distinct travelers."""
    visits: defaultdict[str, list[tuple[int, str]]] = defaultdict(list)
    for name, stamp, city in trips:
        _check_trip(name, stamp, city)
        visits[name].append((stamp, city))

    totals: Counter = Counter()
    for history in visits.values():
        history.sort()  # by timestamp, then by city name
        cities = [city for _, city in history]
        # The set makes one traveler add at most 1 to each triplet.
        totals.update(set(zip(cities, cities[1:], cities[2:])))
    return totals


def _rows(totals: Counter) -> list[Row]:
    return [(a, b, c, count) for (a, b, c), count in sorted(totals.items())]


def count_city_triplets(trips: Iterable[Trip]) -> list[Row]:
    """Return sorted (cityA, cityB, cityC, travelers) rows.

    Each trip is (name, timestamp, city). The trips of one traveler are read in
    timestamp order, and equal timestamps are read in city name order.
    travelers is the number of different names that visit the three cities one
    after another. Raise ValueError for a bad name, city or timestamp.
    """
    return _rows(_count(trips))


def solve(text: str) -> str:
    """Return the output text for the whole input text.

    The first non-blank line is n, followed by n lines "name timestamp city".
    The result has one "cityA cityB cityC count" line per triplet, with no
    trailing newline. It is empty when there is no triplet. Raise ValueError
    for malformed input.
    """
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("the input is empty")
    declared = _parse_number(lines[0].strip())
    if declared != len(lines) - 1:
        raise ValueError(f"declared {declared} lines, found {len(lines) - 1}")
    rows = count_city_triplets(_parse_line(line) for line in lines[1:])
    return "\n".join(f"{a} {b} {c} {count}" for a, b, c, count in rows)


def count_city_triplets_large(lines: Iterable[str], num_files: int = 16) -> list[Row]:
    """Return the same rows as count_city_triplets for a very long log.

    lines yields "name timestamp city" strings and may be read only once.
    Blank lines are ignored. num_files (1 to 128) is the number of temporary
    files that may be used. Raise ValueError for a bad line or bad num_files.
    """
    if (
        not isinstance(num_files, int)
        or isinstance(num_files, bool)
        or not 1 <= num_files <= _MAX_FILES
    ):
        raise ValueError(f"num_files must be from 1 to {_MAX_FILES}")

    totals: Counter = Counter()
    with tempfile.TemporaryDirectory() as folder:
        paths = [os.path.join(folder, f"part{i:03d}") for i in range(num_files)]
        files = [open(path, "w", encoding="utf-8") for path in paths]
        try:
            for line in lines:
                if not line.strip():
                    continue
                name, stamp, city = _parse_line(line)
                # All lines of one traveler go to the same file.
                index = zlib.crc32(name.encode("utf-8")) % num_files
                files[index].write(f"{name} {stamp} {city}\n")
        finally:
            for handle in files:
                handle.close()

        for path in paths:
            with open(path, encoding="utf-8") as handle:
                # No traveler is in two files, so the counts simply add up.
                totals.update(_count(_parse_line(line) for line in handle))
    return _rows(totals)


if __name__ == "__main__":
    import sys

    result = solve(sys.stdin.read())
    if result:
        print(result)
