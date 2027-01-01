"""g131: objects that appear in two logs and have at least two different clients."""

from __future__ import annotations

import heapq
import os
import tempfile
import zlib
from itertools import groupby, islice
from operator import itemgetter
from typing import Iterable, Iterator, TextIO

Row = tuple[object, str, str]  # (timestamp, obj_id, client_id)
Pair = tuple[str, str]  # (obj_id, client_id)

_MERGE_WIDTH = 16  # open files in one merge
_BUFFER_BYTES = 8192  # read buffer of each of these files


def _check_count(name: str, value: object, least: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < least:
        raise ValueError(f"{name} must be a whole number of at least {least}")


def shared_objects(log_a: Iterable[Row], log_b: Iterable[Row]) -> list[str]:
    """Return the objects in both logs that have two or more different clients.

    Clients are counted over both logs together. The result is in ascending order.
    """
    first_client: dict[str, str] = {}  # the objects of log_a
    several: set[str] = set()  # objects with a client that differs from the first
    for _, obj, client in log_a:
        if first_client.setdefault(obj, client) != client:
            several.add(obj)
    in_both: set[str] = set()
    for _, obj, client in log_b:
        if obj in first_client:  # other objects of log_b need no memory
            in_both.add(obj)
            if first_client[obj] != client:
                several.add(obj)
    return sorted(in_both & several)


def shared_objects_with_clients(
    log_a: Iterable[Row], log_b: Iterable[Row], min_clients: int
) -> list[str]:
    """Return the objects in both logs that have at least min_clients clients.

    Clients are counted over both logs together. The result is in ascending
    order. Raise ValueError unless min_clients is an integer of at least 1.
    """
    _check_count("min_clients", min_clients, 1)
    clients: dict[str, set[str]] = {}
    for _, obj, client in log_a:
        seen = clients.setdefault(obj, set())
        if len(seen) < min_clients:  # more clients would not change the answer
            seen.add(client)
    in_both: set[str] = set()
    for _, obj, client in log_b:
        seen = clients.get(obj)
        if seen is not None:
            in_both.add(obj)
            if len(seen) < min_clients:
                seen.add(client)
    return sorted(obj for obj in in_both if len(clients[obj]) >= min_clients)


# Files that do not fit in memory --------------------------------------------------

def _read_log(path: str) -> Iterator[Pair]:
    """Yield (obj_id, client_id) for each line "timestamp,obj_id,client_id"."""
    with open(path, encoding="utf-8") as file:
        for number, line in enumerate(file, 1):
            fields = line.rstrip("\n").split(",")
            if len(fields) != 3 or not fields[1] or not fields[2]:
                raise ValueError(f"line {number} is not timestamp,obj_id,client_id")
            yield fields[1], fields[2]


def _read_pairs(file: TextIO) -> Iterator[Pair]:
    for line in file:
        obj, client = line.rstrip("\n").split(",")
        yield obj, client


def _write_pairs(pairs: Iterable[Pair], folder: str) -> str:
    """Write sorted pairs to a new file, each different pair once."""
    handle, path = tempfile.mkstemp(dir=folder, text=True)
    with open(handle, "w", encoding="utf-8") as file:
        for (obj, client), _ in groupby(pairs):
            file.write(f"{obj},{client}\n")
    return path


def _merge(paths: list[str], folder: str) -> str:
    """Merge sorted files into one sorted file and delete the old files."""
    files: list[TextIO] = []
    try:
        for path in paths:
            files.append(open(path, encoding="utf-8", buffering=_BUFFER_BYTES))
        merged = _write_pairs(heapq.merge(*map(_read_pairs, files)), folder)
    finally:
        for file in files:
            file.close()
    for path in paths:
        os.remove(path)
    return merged


def _sorted_file(path: str, max_rows: int, folder: str) -> str:
    """Return a new file with the pairs of one log, sorted and without repeats."""
    rows = _read_log(path)
    runs: list[str] = []
    while chunk := list(islice(rows, max_rows)):
        chunk.sort()
        runs.append(_write_pairs(chunk, folder))
    if not runs:
        return _write_pairs([], folder)
    # A merge holds one row of each open file, so it also obeys max_rows.
    width = min(max_rows, _MERGE_WIDTH)
    while len(runs) > 1:
        runs = [_merge(runs[i:i + width], folder) for i in range(0, len(runs), width)]
    return runs[0]


def shared_objects_from_files(
    path_a: str, path_b: str, max_rows: int, min_clients: int = 2, work_dir: str | None = None
) -> Iterator[str]:
    """Yield the objects in both files that have at least min_clients clients.

    Each line of a file is "timestamp,obj_id,client_id". The objects come in
    ascending order, each one once. At most max_rows rows and a few extra ones
    are in memory at any time. Temporary files go to work_dir, and none remain
    when the iterator ends or is closed. Raise ValueError at once for max_rows
    below 2 or min_clients below 1, and during the iteration for a malformed line.
    """
    _check_count("max_rows", max_rows, 2)
    _check_count("min_clients", min_clients, 1)
    return _scan_files(path_a, path_b, max_rows, min_clients, work_dir)


def _scan_files(
    path_a: str, path_b: str, max_rows: int, min_clients: int, work_dir: str | None
) -> Iterator[str]:
    with tempfile.TemporaryDirectory(dir=work_dir) as folder:
        sorted_a = _sorted_file(path_a, max_rows, folder)
        sorted_b = _sorted_file(path_b, max_rows, folder)
        with open(sorted_a, encoding="utf-8") as a, open(sorted_b, encoding="utf-8") as b:
            groups_a = groupby(_read_pairs(a), key=itemgetter(0))
            groups_b = groupby(_read_pairs(b), key=itemgetter(0))
            group_a, group_b = next(groups_a, None), next(groups_b, None)
            while group_a is not None and group_b is not None:
                if group_a[0] < group_b[0]:
                    group_a = next(groups_a, None)
                elif group_a[0] > group_b[0]:
                    group_b = next(groups_b, None)
                else:
                    # Both groups are sorted by client, so equal clients meet.
                    merged = groupby(heapq.merge(group_a[1], group_b[1]))
                    if sum(1 for _ in islice(merged, min_clients)) == min_clients:
                        yield group_a[0]
                    group_a, group_b = next(groups_a, None), next(groups_b, None)


def shared_objects_by_parts(
    path_a: str, path_b: str, parts: int, work_dir: str | None = None
) -> list[str]:
    """Return the same objects as shared_objects, for two files of the same form.

    The work is done in `parts` separate steps, and each step needs only its own
    share of the rows. No temporary file remains. Raise ValueError for a
    malformed line or for parts below 1.
    """
    _check_count("parts", parts, 1)
    result: list[str] = []
    with tempfile.TemporaryDirectory(dir=work_dir) as folder:
        for name, path in (("a", path_a), ("b", path_b)):
            files: list[TextIO] = []
            try:
                for part in range(parts):
                    files.append(open(os.path.join(folder, f"{name}{part}"), "w", encoding="utf-8"))
                for obj, client in _read_log(path):
                    # crc32 is the same in every process. Python's hash() of a
                    # string is not, so it cannot decide the part across machines.
                    part = zlib.crc32(obj.encode("utf-8")) % parts
                    files[part].write(f"{obj},{client}\n")
            finally:
                for file in files:
                    file.close()
        for part in range(parts):
            with open(os.path.join(folder, f"a{part}"), encoding="utf-8") as a:
                with open(os.path.join(folder, f"b{part}"), encoding="utf-8") as b:
                    rows_a = ((None, obj, client) for obj, client in _read_pairs(a))
                    rows_b = ((None, obj, client) for obj, client in _read_pairs(b))
                    result += shared_objects(rows_a, rows_b)
    return sorted(result)
