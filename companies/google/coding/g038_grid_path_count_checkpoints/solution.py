"""g038: Grid path count with diagonal moves and checkpoints.

A walker starts at the bottom-left cell (n-1, 0) of an n by m grid and must reach the
bottom-right cell (n-1, m-1). Each move goes to the next column and changes the row by
-1, 0 or +1 while staying inside the grid. Every move advances the column by exactly one,
so a path visits each column exactly once. That fact drives every solution below.

Public API:
    count_paths(n, m, mod=None)
    count_paths_with_checkpoints(n, m, checkpoints, mod=None)          # any order
    count_paths_ordered_checkpoints(n, m, checkpoints, mod=None)       # given order
    count_paths_general(n, m, start_row, end_row, blocked=(), checkpoints=(), mod=None)
    count_paths_matrix_power(n, m, mod=None)                           # huge m, small n
"""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

Cell = Tuple[int, int]


def _validate_grid(n: int, m: int) -> None:
    """Reject non-positive grid sizes."""
    if n <= 0 or m <= 0:
        raise ValueError("grid dimensions must be positive")


def _validate_cell(n: int, m: int, cell: Cell) -> None:
    """Reject a cell that lies outside the grid."""
    r, c = cell
    if not (0 <= r < n and 0 <= c < m):
        raise ValueError(f"cell {cell} is outside the {n} x {m} grid")


def _sweep(
    n: int,
    m: int,
    start_row: int,
    end_row: int,
    forced: Dict[int, int],
    blocked: Set[Cell],
    mod: Optional[int],
) -> int:
    """Core column-by-column DP with one rolling column.

    forced maps a column to the only row a path may occupy in that column (a checkpoint).
    blocked holds cells a path may never enter. Time O(n * m), space O(n).
    """
    cur = [0] * n
    if (start_row, 0) not in blocked and forced.get(0, start_row) == start_row:
        cur[start_row] = 1
    for c in range(1, m):
        nxt = [0] * n
        for r in range(n):
            # Paths into (r, c) come from (r-1, c-1), (r, c-1) and (r+1, c-1).
            total = cur[r]
            if r > 0:
                total += cur[r - 1]
            if r + 1 < n:
                total += cur[r + 1]
            if mod is not None:
                total %= mod
            nxt[r] = total
        # A checkpoint in this column keeps only its own row alive.
        if c in forced:
            keep = forced[c]
            nxt = [v if r == keep else 0 for r, v in enumerate(nxt)]
        for r in range(n):
            if (r, c) in blocked:
                nxt[r] = 0
        cur = nxt
    return cur[end_row] % mod if mod is not None else cur[end_row]


def count_paths(n: int, m: int, mod: Optional[int] = None) -> int:
    """Base problem: number of paths from (n-1, 0) to (n-1, m-1)."""
    _validate_grid(n, m)
    return _sweep(n, m, n - 1, n - 1, {}, set(), mod)


def _forced_map(n: int, m: int, cells: Iterable[Cell]) -> Optional[Dict[int, int]]:
    """Build column -> row map. Return None if two distinct cells share a column.

    Every cell is validated before the result is returned, so an out-of-grid cell raises
    ValueError wherever it sits in the input, even after a column clash.
    """
    forced: Dict[int, int] = {}
    clash = False
    for cell in cells:
        _validate_cell(n, m, cell)
        r, c = cell
        if c in forced and forced[c] != r:
            clash = True  # no path can visit two rows of one column
        else:
            forced[c] = r
    return None if clash else forced


def count_paths_with_checkpoints(
    n: int, m: int, checkpoints: Iterable[Cell], mod: Optional[int] = None
) -> int:
    """Follow-up 1: paths that visit every checkpoint, in any order.

    Columns only increase, so the visiting order is forced to be the column order.
    Duplicate cells count once. Two different cells in one column give 0.
    """
    _validate_grid(n, m)
    forced = _forced_map(n, m, checkpoints)
    if forced is None:
        return 0
    return _sweep(n, m, n - 1, n - 1, forced, set(), mod)


def count_paths_ordered_checkpoints(
    n: int, m: int, checkpoints: Sequence[Cell], mod: Optional[int] = None
) -> int:
    """Follow-up 2: paths that visit the checkpoints in the given list order.

    A path visits columns left to right once each, so the list order must have strictly
    increasing columns. Otherwise the answer is 0. A repeated cell breaks strict increase
    and also gives 0, because a path cannot be at the same cell at two different times.
    Space stays O(n): one rolling column plus the checkpoint list itself.
    """
    _validate_grid(n, m)
    for cell in checkpoints:
        _validate_cell(n, m, cell)
    for a, b in zip(checkpoints, checkpoints[1:]):
        if b[1] <= a[1]:
            return 0
    forced = {c: r for r, c in checkpoints}
    return _sweep(n, m, n - 1, n - 1, forced, set(), mod)


def count_paths_general(
    n: int,
    m: int,
    start_row: int,
    end_row: int,
    blocked: Iterable[Cell] = (),
    checkpoints: Iterable[Cell] = (),
    mod: Optional[int] = None,
) -> int:
    """Variant: any start row in column 0, any end row in column m-1, blocked cells,
    and unordered checkpoints. A checkpoint on a blocked cell gives 0."""
    _validate_grid(n, m)
    _validate_cell(n, m, (start_row, 0))
    _validate_cell(n, m, (end_row, m - 1))
    blocked_set: Set[Cell] = set()
    for cell in blocked:
        _validate_cell(n, m, cell)
        blocked_set.add(cell)
    forced = _forced_map(n, m, checkpoints)
    if forced is None:
        return 0
    return _sweep(n, m, start_row, end_row, forced, blocked_set, mod)


def _mat_mul(a: List[List[int]], b: List[List[int]], mod: Optional[int]) -> List[List[int]]:
    """Plain square matrix product, reduced by mod when given."""
    size = len(a)
    out = [[0] * size for _ in range(size)]
    for i in range(size):
        ai = a[i]
        oi = out[i]
        for k in range(size):
            if ai[k]:
                aik = ai[k]
                bk = b[k]
                for j in range(size):
                    oi[j] += aik * bk[j]
        if mod is not None:
            out[i] = [v % mod for v in oi]
    return out


def count_paths_matrix_power(n: int, m: int, mod: Optional[int] = None) -> int:
    """Follow-up for huge m and small n: one column step is a tridiagonal n x n
    transition matrix T, so the answer is entry (n-1, n-1) of T^(m-1).
    Time O(n^3 log m), space O(n^2)."""
    _validate_grid(n, m)
    t = [[1 if abs(i - j) <= 1 else 0 for j in range(n)] for i in range(n)]
    result = [[1 if i == j else 0 for j in range(n)] for i in range(n)]
    e = m - 1
    while e:
        if e & 1:
            result = _mat_mul(result, t, mod)
        t = _mat_mul(t, t, mod)
        e >>= 1
    val = result[n - 1][n - 1]
    return val % mod if mod is not None else val
