"""c026: Sort more numbers than memory can hold."""
from __future__ import annotations

import heapq
import os
import tempfile
from pathlib import Path
from typing import Iterable, Iterator, TextIO

_ASCII_DIGITS = frozenset("0123456789")


def _parse_int(token: str) -> int:
    """Parse an optional minus sign and ASCII digits. int() alone also takes '1_0' and '+1'."""
    digits = token[1:] if token.startswith("-") else token
    if not digits or not _ASCII_DIGITS.issuperset(digits):
        raise ValueError(f"not an integer: {token!r}")
    return int(token)


# ------------------------------------------------------- base: the simulation

def sort_with_limit(values: Iterable[int], m: int) -> list[int]:
    """Return all the integers in ascending order. Raise ValueError when m is below 1."""
    if m < 1:
        raise ValueError("m must be at least 1")

    # Phase 1: cut the input into runs of at most m values and sort each run.
    runs: list[list[int]] = []
    run: list[int] = []
    for value in values:
        run.append(value)
        if len(run) == m:
            run.sort()
            runs.append(run)
            run = []
    if run:  # the last run can be short
        run.sort()
        runs.append(run)

    # Phase 2: the heap holds the first unused value of every unfinished run.
    # An entry is (value, run index, position in that run).
    heap = [(run[0], index, 0) for index, run in enumerate(runs)]
    heapq.heapify(heap)
    result: list[int] = []
    while heap:
        value, index, position = heap[0]
        result.append(value)
        position += 1
        if position < len(runs[index]):
            heapq.heapreplace(heap, (runs[index][position], index, position))
        else:
            heapq.heappop(heap)
    return result


def sort_text(text: str) -> str:
    """Return the output line for an input of n, m and n integers. Raise ValueError on bad input."""
    numbers = [_parse_int(token) for token in text.split()]
    if len(numbers) < 2:
        raise ValueError("the input must start with n and m")
    n, m, *values = numbers
    if n < 0 or len(values) != n:
        raise ValueError(f"expected {n} integers, got {len(values)}")
    return " ".join(map(str, sort_with_limit(values, m)))


# ---------------------------------------------------- variant 1: real files

def _read_ints(file: TextIO) -> Iterator[int]:
    """Yield one integer per line and keep only the current line."""
    for line in file:
        yield _parse_int(line.rstrip("\n"))


def _write_run(path: Path, chunk: list[int]) -> None:
    chunk.sort()
    with open(path, "w", encoding="ascii") as out:
        out.writelines(f"{value}\n" for value in chunk)


def _write_runs(in_path: str | os.PathLike[str], work: Path, m: int) -> int:
    """Write sorted runs named 0.0, 0.1, ... and return how many there are (at least one)."""
    count = 0
    chunk: list[int] = []
    with open(in_path, encoding="utf-8") as source:
        for value in _read_ints(source):
            chunk.append(value)
            if len(chunk) == m:
                _write_run(work / f"0.{count}", chunk)
                count += 1
                chunk.clear()  # free the memory before the next read
    if chunk or count == 0:  # an empty input gives one empty run
        _write_run(work / f"0.{count}", chunk)
        count += 1
    return count


def _merge_files(paths: list[Path], target: Path) -> None:
    """Merge sorted files into target with one value per file in memory."""
    files: list[TextIO] = []
    try:
        for path in paths:
            files.append(open(path, encoding="ascii"))
        readers = [_read_ints(file) for file in files]
        heap = [(next(reader), index) for index, reader in enumerate(readers)]
        heapq.heapify(heap)
        with open(target, "w", encoding="ascii") as out:
            while heap:
                value, index = heap[0]
                out.write(f"{value}\n")
                following = next(readers[index], None)
                if following is None:
                    heapq.heappop(heap)
                else:
                    heapq.heapreplace(heap, (following, index))
    finally:
        for file in files:
            file.close()


def sort_file(
    in_path: str | os.PathLike[str],
    out_path: str | os.PathLike[str],
    m: int,
    max_open: int = 16,
) -> None:
    """Write the integers of in_path to out_path in ascending order, one per line.

    Hold at most m integers, read from at most m files at a time, and keep at most
    max_open files open. Raise ValueError when m is below 2, when max_open is below 3,
    or when a line is not an integer.
    """
    if m < 2:
        raise ValueError("m must be at least 2")
    if max_open < 3:
        raise ValueError("max_open must be at least 3")
    fan_in = min(m, max_open - 1)  # one open file is the output
    out_path = Path(out_path)

    # The work folder sits beside the output, so the last step is a cheap rename.
    with tempfile.TemporaryDirectory(dir=out_path.parent) as folder:
        work = Path(folder)
        count = _write_runs(in_path, work, m)
        level = 0
        while count > 1:
            merged = 0
            for start in range(0, count, fan_in):
                group = [work / f"{level}.{i}" for i in range(start, min(start + fan_in, count))]
                target = work / f"{level + 1}.{merged}"
                if len(group) == 1:
                    os.replace(group[0], target)  # nothing to merge, so do not copy
                else:
                    _merge_files(group, target)
                    for path in group:
                        path.unlink()  # give the disk space back early
                merged += 1
            count = merged
            level += 1
        os.replace(work / f"{level}.0", out_path)


if __name__ == "__main__":
    import sys

    print(sort_text(sys.stdin.read()))
