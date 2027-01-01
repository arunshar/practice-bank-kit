"""g148: jump game where each index can be taken for profit with a fixed jump, or skipped."""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Sequence

Cell = tuple[int, int]  # (jump_length, profit)


def _require_forward_jumps(cells: Sequence[Cell]) -> None:
    """Raise ValueError when a jump length is negative."""
    if any(jump < 0 for jump, _ in cells):
        raise ValueError("a jump length must not be negative")


def _best_from(cells: Sequence[Cell]) -> list[int]:
    """best[i] is the largest profit from index i on, and best[len(cells)] is 0."""
    _require_forward_jumps(cells)
    n = len(cells)
    best = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        jump, profit = cells[i]
        landing = min(n, i + 1 + jump)  # every position past the end is worth 0
        best[i] = max(best[i + 1], profit + best[landing])
    return best


def max_profit(cells: Sequence[Cell]) -> int:
    """Return the largest total profit on a path from index 0 to past the last index.

    Raise ValueError when a jump length is negative.
    """
    return _best_from(cells)[0]


def max_profit_choices(cells: Sequence[Cell]) -> tuple[int, list[int]]:
    """Return (total, taken) for one best path, with the taken indexes in order.

    An index is skipped when taking it does not give a larger total.
    Raise ValueError when a jump length is negative.
    """
    best = _best_from(cells)
    taken = []
    i = 0
    while i < len(cells):
        if best[i] == best[i + 1]:
            i += 1
        else:
            taken.append(i)
            i += 1 + cells[i][0]
    return best[0], taken


def max_profit_with_skip_limit(cells: Sequence[Cell], max_skips: int) -> int:
    """Return the largest total profit when the path may use at most max_skips skips.

    Raise ValueError when max_skips or a jump length is negative.
    """
    _require_forward_jumps(cells)
    if max_skips < 0:
        raise ValueError("max_skips must not be negative")
    n = len(cells)
    fewer: list[int] = []  # the same row for one skip less
    for allowed in range(min(max_skips, n) + 1):
        row = [0] * (n + 1)
        for i in range(n - 1, -1, -1):
            jump, profit = cells[i]
            row[i] = profit + row[min(n, i + 1 + jump)]
            if allowed > 0:
                row[i] = max(row[i], fewer[i + 1])
        fewer = row
    return fewer[0]


def max_profit_flexible_jump(cells: Sequence[Cell]) -> int:
    """Return the largest total when each visited index must be taken and jumps can be shorter.

    From index i the path moves to any position from i + 1 to i + 1 + jump_length.
    Raise ValueError when a jump length is negative.
    """
    _require_forward_jumps(cells)
    n = len(cells)
    if n == 0:
        return 0
    # Candidates for the next stop, from far to near. A far stop stays only while it
    # beats every nearer stop. Positions are stored as negative numbers, so that the
    # list is sorted for the binary search.
    stops, totals = [-n], [0]
    total = 0
    for i in range(n - 1, -1, -1):
        jump, profit = cells[i]
        farthest = min(n, i + 1 + jump)
        total = profit + totals[bisect_left(stops, -farthest)]
        while totals and totals[-1] <= total:
            stops.pop()
            totals.pop()
        stops.append(-i)
        totals.append(total)
    return total
