"""a079: matrix multiplication, a tiled version, and two small GPU models.

The Python code checks correctness and access counts. It says nothing about
real GPU speed.
"""

from __future__ import annotations

import json
import math
from typing import Generator, List, NamedTuple, Sequence, Tuple, Union

Number = Union[int, float]
Matrix = List[List[Number]]


class KernelRun(NamedTuple):
    """The product, plus the number of global memory reads and writes."""

    product: Matrix
    global_loads: int
    global_stores: int


# ---------------------------------------------------------------- validation


def _shape(matrix: Sequence[Sequence[Number]], name: str) -> Tuple[int, int]:
    """Check one matrix and return (rows, columns)."""
    if not isinstance(matrix, (list, tuple)) or not matrix:
        raise ValueError(f"{name} must be a nonempty list of rows")
    for row in matrix:
        if not isinstance(row, (list, tuple)) or not row:
            raise ValueError(f"{name} must have nonempty rows")
        if len(row) != len(matrix[0]):
            raise ValueError(f"{name} must be rectangular")
        for value in row:
            # bool is a subclass of int, so it needs its own check.
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{name} must hold only numbers")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError(f"{name} must hold only finite numbers")
    return len(matrix), len(matrix[0])


def _shapes(a: Matrix, b: Matrix) -> Tuple[int, int, int]:
    """Check both matrices and return (M, K, N)."""
    rows, inner = _shape(a, "A")
    inner_b, cols = _shape(b, "B")
    if inner != inner_b:
        raise ValueError("the columns of A must match the rows of B")
    return rows, inner, cols


def _check_positive_int(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer")


# ---------------------------------------------------------------- base problem


def multiply(a: Matrix, b: Matrix) -> Matrix:
    """Return the product of a and b as a new list of rows.

    Raise ValueError when the input is not a valid, compatible pair.
    """
    rows, inner, cols = _shapes(a, b)
    c: Matrix = [[0] * cols for _ in range(rows)]
    for i in range(rows):
        for j in range(cols):
            total: Number = 0
            for k in range(inner):
                total += a[i][k] * b[k][j]
            c[i][j] = total
    return c


def tile_ranges(length: int, tile: int) -> List[Tuple[int, int]]:
    """Return the half-open (start, end) pieces that split a length.

    Every piece has size tile, except that the last one may be shorter.
    Raise ValueError for a negative length or a tile below 1.
    """
    _check_positive_int(tile, "tile")
    if isinstance(length, bool) or not isinstance(length, int) or length < 0:
        raise ValueError("length must be a nonnegative integer")
    # min() clamps the last piece to the real dimension.
    return [(s, min(s + tile, length)) for s in range(0, length, tile)]


def multiply_tiled(a: Matrix, b: Matrix, tile: int = 32) -> Matrix:
    """Return the same product as multiply, for any positive tile size.

    Raise ValueError for invalid matrices or an invalid tile size.
    """
    rows, inner, cols = _shapes(a, b)
    row_tiles = tile_ranges(rows, tile)
    inner_tiles = tile_ranges(inner, tile)
    col_tiles = tile_ranges(cols, tile)

    c: Matrix = [[0] * cols for _ in range(rows)]
    for i0, i1 in row_tiles:
        for k0, k1 in inner_tiles:
            for j0, j1 in col_tiles:
                # This block touches one tile each of A, B and C.
                for i in range(i0, i1):
                    a_row, c_row = a[i], c[i]
                    for k in range(k0, k1):
                        a_ik, b_row = a_row[k], b[k]
                        # Both rows are walked left to right (stride 1).
                        for j in range(j0, j1):
                            c_row[j] += a_ik * b_row[j]
    return c


def solve_json(text: str) -> str:
    """Return the product as JSON text, for a JSON object with keys A and B.

    Raise ValueError when the text or the matrices are invalid.
    """
    try:
        data = json.loads(text)  # JSONDecodeError is a kind of ValueError.
    except RecursionError:
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(data, dict) or "A" not in data or "B" not in data:
        raise ValueError("input must be a JSON object with keys A and B")
    return json.dumps(multiply_tiled(data["A"], data["B"]))


# ------------------------------------------------- variant 1: thread blocks


def _run_block(threads: List[Generator[None, None, None]]) -> None:
    """Run every thread to its next barrier, again and again, until all end.

    Each `yield` in a thread is a block-wide barrier. One thread runs all the
    way to its barrier before the next one starts, so a missing barrier can
    make a thread read shared memory that is empty or already overwritten.
    """
    while True:
        waiting = 0
        for thread in threads:
            try:
                next(thread)
                waiting += 1
            except StopIteration:
                pass
        if waiting == 0:
            return
        if waiting != len(threads):
            raise RuntimeError("some threads skipped a block-wide barrier")


def run_block_kernel(a: Matrix, b: Matrix, tile: int) -> KernelRun:
    """Return the product and the global memory counts of the block model.

    Each block has tile x tile threads and computes one tile x tile piece of
    the product. Raise ValueError for invalid matrices or tile size.
    """
    rows, inner, cols = _shapes(a, b)
    _check_positive_int(tile, "tile")
    c: Matrix = [[0] * cols for _ in range(rows)]
    loads = 0
    stores = 0

    def thread(
        block_y: int, block_x: int, ty: int, tx: int,
        shared_a: List[List], shared_b: List[List],
    ) -> Generator[None, None, None]:
        nonlocal loads, stores
        row = block_y * tile + ty  # the output element of this thread
        col = block_x * tile + tx
        total: Number = 0  # this lives in a register
        for k0 in range(0, inner, tile):
            # Cooperative load: tx always moves along a row of A or B.
            a_col, b_row = k0 + tx, k0 + ty
            if row < rows and a_col < inner:
                shared_a[ty][tx] = a[row][a_col]
                loads += 1
            else:
                shared_a[ty][tx] = 0
            if b_row < inner and col < cols:
                shared_b[ty][tx] = b[b_row][col]
                loads += 1
            else:
                shared_b[ty][tx] = 0
            yield  # barrier 1: both shared tiles are complete
            for t in range(tile):
                total += shared_a[ty][t] * shared_b[t][tx]
            yield  # barrier 2: everybody finished reading them
        if row < rows and col < cols:  # guarded store
            c[row][col] = total
            stores += 1

    for block_y in range(len(tile_ranges(rows, tile))):
        for block_x in range(len(tile_ranges(cols, tile))):
            # None marks shared memory that nobody has written yet.
            shared_a: List[List] = [[None] * tile for _ in range(tile)]
            shared_b: List[List] = [[None] * tile for _ in range(tile)]
            _run_block([
                thread(block_y, block_x, ty, tx, shared_a, shared_b)
                for ty in range(tile)
                for tx in range(tile)
            ])
    return KernelRun(c, loads, stores)


# ---------------------------------------------------- variant 2: coalescing


def coalesced_requests(
    addresses: Sequence[int], access_bytes: int = 4, segment_bytes: int = 128
) -> int:
    """Return how many aligned memory segments the accesses touch.

    Each address is the first byte that one active lane reads. Raise
    ValueError for a negative address or a size below 1.
    """
    _check_positive_int(access_bytes, "access_bytes")
    _check_positive_int(segment_bytes, "segment_bytes")
    segments = set()
    for address in addresses:
        if isinstance(address, bool) or not isinstance(address, int) or address < 0:
            raise ValueError("addresses must be nonnegative integers")
        first = address // segment_bytes
        last = (address + access_bytes - 1) // segment_bytes
        segments.update(range(first, last + 1))
    return len(segments)


if __name__ == "__main__":
    import sys

    print(solve_json(sys.stdin.read()))
