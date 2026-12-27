"""v001: in-place matrix transpose, alone, across threads and across machines."""
from __future__ import annotations

import threading
from typing import Any

Matrix = list[list[Any]]


def _require_square(matrix: Matrix) -> int:
    """Return the side length, or raise ValueError if the matrix is not square."""
    n = len(matrix)
    if any(len(row) != n for row in matrix):
        raise ValueError("matrix must be square")
    return n


def _require_worker(num_workers: int, worker_index: int) -> None:
    if num_workers < 1:
        raise ValueError("num_workers must be at least 1")
    # A negative index would silently give a wrong share in Python.
    if not 0 <= worker_index < num_workers:
        raise ValueError("worker_index is out of range")


def _require_size(n: int) -> None:
    if n < 0:
        raise ValueError("size must not be negative")


def _swap(matrix: Matrix, i: int, j: int) -> None:
    matrix[i][j], matrix[j][i] = matrix[j][i], matrix[i][j]


def transpose_in_place(matrix: Matrix) -> None:
    """Return None after transposing the square matrix in place."""
    n = _require_square(matrix)
    for i in range(n):
        for j in range(i + 1, n):  # j > i, so each pair is swapped once
            _swap(matrix, i, j)


def assigned_pairs(n: int, num_workers: int, worker_index: int) -> list[tuple[int, int]]:
    """Return the pairs (i, j) with i < j that this worker handles."""
    _require_size(n)
    _require_worker(num_workers, worker_index)
    # Upper-triangle row i belongs to worker i mod num_workers.
    return [(i, j) for i in range(worker_index, n, num_workers) for j in range(i + 1, n)]


def transpose_share(matrix: Matrix, num_workers: int, worker_index: int) -> None:
    """Return None after changing only this worker's pairs, in place."""
    n = _require_square(matrix)
    _require_worker(num_workers, worker_index)
    # Same rule as assigned_pairs, but without building the list.
    for i in range(worker_index, n, num_workers):
        for j in range(i + 1, n):
            _swap(matrix, i, j)


# Variant 1
def transpose_threaded(matrix: Matrix, num_workers: int) -> None:
    """Return None after the threads have transposed the matrix in place."""
    n = _require_square(matrix)
    _require_worker(num_workers, 0)
    # A thread beyond the row count would have nothing to do.
    count = min(num_workers, max(n, 1))
    threads = [
        threading.Thread(target=transpose_share, args=(matrix, count, k))
        for k in range(count)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()  # no lock is needed because no two threads share a cell


# Variant 2
def row_range(n: int, num_workers: int, worker_index: int) -> tuple[int, int]:
    """Return the half-open range of rows that this worker holds."""
    _require_size(n)
    _require_worker(num_workers, worker_index)
    return worker_index * n // num_workers, (worker_index + 1) * n // num_workers


def _require_band(local_rows: Matrix, n: int, num_workers: int, worker_index: int) -> None:
    start, stop = row_range(n, num_workers, worker_index)
    if len(local_rows) != stop - start or any(len(row) != n for row in local_rows):
        raise ValueError("local_rows does not match this worker's band")


def blocks_to_send(
    local_rows: Matrix, n: int, num_workers: int, worker_index: int
) -> dict[int, Matrix]:
    """Return copies of the values that each other worker needs from this one."""
    _require_band(local_rows, n, num_workers, worker_index)
    outgoing: dict[int, Matrix] = {}
    if not local_rows:
        return outgoing
    for peer in range(num_workers):
        start, stop = row_range(n, num_workers, peer)
        if peer != worker_index and start < stop:
            # The peer's rows name the columns that it needs. Slicing copies.
            outgoing[peer] = [row[start:stop] for row in local_rows]
    return outgoing


def finish_transpose(
    local_rows: Matrix,
    inbox: dict[int, Matrix],
    n: int,
    num_workers: int,
    worker_index: int,
) -> None:
    """Return None after local_rows holds this worker's rows of the transpose."""
    _require_band(local_rows, n, num_workers, worker_index)
    low, high = row_range(n, num_workers, worker_index)
    expected: dict[int, tuple[int, int]] = {}
    for peer in range(num_workers):
        start, stop = row_range(n, num_workers, peer)
        if peer != worker_index and start < stop and low < high:
            expected[peer] = (start, stop)
    if set(inbox) != set(expected):
        raise ValueError("inbox must hold one block from each expected sender")
    for peer, (start, stop) in expected.items():
        block = inbox[peer]
        if len(block) != stop - start or any(len(row) != high - low for row in block):
            raise ValueError("block has the wrong shape")

    # The square on the diagonal stays on this machine.
    for i in range(high - low):
        for j in range(i + 1, high - low):
            here, there = local_rows[i], local_rows[j]
            here[low + j], there[low + i] = there[low + i], here[low + j]
    # A received block is indexed [sender row][my row], so flip it while writing.
    for peer, (start, _stop) in expected.items():
        for r, sent_row in enumerate(inbox[peer]):
            for c, value in enumerate(sent_row):
                local_rows[c][start + r] = value


# Variant 3
def balanced_pairs(n: int, num_workers: int, worker_index: int) -> list[tuple[int, int]]:
    """Return this worker's pairs, with worker totals differing by at most one."""
    _require_size(n)
    _require_worker(num_workers, worker_index)
    total = n * (n - 1) // 2
    first = worker_index * total // num_workers
    count = (worker_index + 1) * total // num_workers - first
    if count == 0:
        return []
    # Number the pairs row by row, then find where number `first` sits.
    i, offset = 0, first
    while offset >= n - 1 - i:
        offset -= n - 1 - i
        i += 1
    j = i + 1 + offset
    pairs = []
    for _ in range(count):
        pairs.append((i, j))
        j += 1
        if j == n:
            i += 1
            j = i + 1
    return pairs


# Variant 4
def transpose_rectangular(values: list[Any], rows: int, cols: int) -> None:
    """Return None after rearranging the row-major list into its transpose."""
    if rows < 0 or cols < 0 or len(values) != rows * cols:
        raise ValueError("values must have length rows * cols")
    moved = bytearray(len(values))
    for first in range(len(values)):
        if moved[first]:
            continue
        # Carry one value to its new place, pick up the value found there,
        # and go on until the cycle returns to where it began.
        carried, index = values[first], first
        while True:
            row, col = divmod(index, cols)
            index = col * rows + row
            values[index], carried = carried, values[index]
            moved[index] = 1
            if index == first:
                break
