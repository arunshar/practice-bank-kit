"""Wait or go at the lights of a grid: values, decisions, a driver and two variants."""
from __future__ import annotations

import math
from typing import Optional, Sequence

GREEN = "green"
RED = "red"


def _check_size(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1, got {value!r}")


def _check_light(color: str, time_left: float) -> None:
    if color not in (GREEN, RED):
        raise ValueError(f"unknown color {color!r}")
    if not 0 <= time_left <= 1:            # This also rejects NaN.
        raise ValueError(f"time left must be in [0, 1], got {time_left!r}")


def _expected_best(go_now: float, other_way: float) -> float:
    """E[min(go_now, t + other_way)] for t uniform on (0, 1).

    A direction that leaves the grid has the value math.inf. At most one of the two
    values may be infinite, which holds everywhere except at the target.
    """
    gap = go_now - other_way
    if gap <= 0:
        return go_now                      # The open direction is already the better one.
    if gap < 1:
        # Waiting saves (gap - t) when t < gap, and nothing otherwise.
        return go_now - gap * gap / 2
    return other_way + 0.5                 # Always wait. Walls land here, with an infinite gap.


def expected_waits(n: int) -> list[list[float]]:
    """Return an n by n table of the smallest expected remaining waits.

    Entry [i][j] is the value on arrival at (i, j), before the light there is seen.
    The entry of the target (n-1, n-1) is 0.0. Raise ValueError unless n is an
    integer of at least 1.
    """
    _check_size("n", n)
    # One extra row and column of math.inf stand for the moves that leave the grid.
    value = [[math.inf] * (n + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(n - 1, -1, -1):
            if i == n - 1 and j == n - 1:
                value[i][j] = 0.0
                continue
            down, right = value[i + 1][j], value[i][j + 1]
            value[i][j] = 0.5 * (
                _expected_best(down, right) + _expected_best(right, down)
            )
    return [row[:n] for row in value[:n]]


def _wait_thresholds(n: int) -> list[list[Optional[tuple[float, float]]]]:
    """Return an n by n table of pairs (green_threshold, red_threshold).

    At (i, j), wait exactly when the time left is strictly below the threshold of
    the light's color. A threshold of 0.0 means that you never wait. A threshold of
    math.inf means that you must wait, because the open direction leaves the grid.
    The target entry is None.
    """
    value = expected_waits(n)
    table: list[list[Optional[tuple[float, float]]]] = [[None] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i == n - 1 and j == n - 1:
                continue
            down = value[i + 1][j] if i + 1 < n else math.inf
            right = value[i][j + 1] if j + 1 < n else math.inf
            table[i][j] = (max(0.0, down - right), max(0.0, right - down))
    return table


def should_wait(n: int, row: int, col: int, color: str, time_left: float) -> bool:
    """Return True when the best plan at (row, col) waits for the light to switch.

    The light shows color (GREEN or RED) with 0 <= time_left <= 1 to go. Return False
    when going now is at least as good. Raise ValueError for a bad n, for a position
    that is outside the grid or is the target, or for a bad color or time.
    """
    _check_size("n", n)
    for index in (row, col):
        if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < n:
            raise ValueError(f"({row!r}, {col!r}) is not an intersection of the grid")
    _check_light(color, time_left)
    pair = _wait_thresholds(n)[row][col]
    if pair is None:
        raise ValueError("the trip is over at the target")
    return time_left < pair[0 if color == GREEN else 1]


def drive(n: int, lights: Sequence[tuple[str, float]]) -> tuple[float, list[tuple[int, int]]]:
    """Follow the best policy and return (total_wait, path).

    lights[k] is the pair (color, time_left) seen at the k-th intersection reached,
    with color GREEN or RED and 0 <= time_left <= 1. The path lists every (row, col)
    from (0, 0) to (n-1, n-1). The drive uses the first 2(n-1) lights and ignores
    any others. Raise ValueError for a bad n, for too few lights, or for a used
    light with an unknown color or a time outside [0, 1].
    """
    thresholds = _wait_thresholds(n)
    steps = 2 * (n - 1)
    if len(lights) < steps:
        raise ValueError(f"need {steps} lights, got {len(lights)}")
    row = col = 0
    total = 0.0
    path = [(0, 0)]
    for color, time_left in lights[:steps]:
        _check_light(color, time_left)
        pair = thresholds[row][col]
        assert pair is not None            # The target is reached only after the last step.
        go_down = color == GREEN
        if time_left < pair[0 if go_down else 1]:
            total += time_left
            go_down = not go_down
        if go_down:
            row += 1
        else:
            col += 1
        path.append((row, col))
    return total, path


def start_wait(rows: int, cols: int, p_green: float = 0.5, max_time: float = 1.0) -> float:
    """Return the smallest expected total wait from (0, 0) to (rows-1, cols-1).

    Each light is green with probability p_green on arrival, and its time left is
    uniform on (0, max_time). Raise ValueError unless rows and cols are integers of
    at least 1, 0 <= p_green <= 1, and max_time is positive and finite.
    """
    _check_size("rows", rows)
    _check_size("cols", cols)
    if not 0 <= p_green <= 1:
        raise ValueError(f"p_green must be in [0, 1], got {p_green!r}")
    if not (max_time > 0 and math.isfinite(max_time)):
        raise ValueError(f"max_time must be positive and finite, got {max_time!r}")
    if cols > rows:                        # Mirror the grid so the stored row is the short side.
        rows, cols, p_green = cols, rows, 1 - p_green
    p_red = 1 - p_green
    # value[j] holds the row below until it is overwritten. value[cols] is the right wall.
    value = [math.inf] * (cols + 1)
    for i in range(rows - 1, -1, -1):
        for j in range(cols - 1, -1, -1):
            if i == rows - 1 and j == cols - 1:
                value[j] = 0.0
                continue
            down, right = value[j], value[j + 1]
            value[j] = (p_green * _expected_best(down, right)
                        + p_red * _expected_best(right, down))
    # All waits scale with max_time. Scaling last keeps the squares above in range.
    return value[0] * max_time


def hidden_timer_wait(n: int) -> float:
    """Return the smallest expected total wait when you see only the color.

    The grid is n by n, both colors are equally likely on arrival, and the unseen
    time left is uniform on (0, 1). Raise ValueError unless n is an integer of at
    least 1.
    """
    _check_size("n", n)
    m = n - 1
    # m * C(2m, m) / 2^(2m + 1), built as a product so that nothing overflows.
    central = 1.0
    for k in range(1, m + 1):
        central *= (2 * k - 1) / (2 * k)
    return m * central / 2
