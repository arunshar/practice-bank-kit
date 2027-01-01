"""p109: chance that a diagonal walker is still inside a cube.

Path counts are kept as whole numbers. The only rounding happens in the last
division, and Python rounds the quotient of two integers correctly.
"""

from __future__ import annotations

from itertools import product
from math import comb, prod
from typing import Collection, Sequence

SIDE = 8

Cell = tuple[int, int, int]


def _check_int(name: str, value: object, low: int) -> None:
    """Raise ValueError unless value is an integer (not a bool) of at least low."""
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise ValueError(f"{name} must be an integer of at least {low}, got {value!r}")


def _check_box(start: Sequence[int], sizes: Sequence[int], steps: int) -> None:
    if len(sizes) == 0 or len(start) != len(sizes):
        raise ValueError("start and sizes need the same length, which is at least 1")
    for size in sizes:
        _check_int("size", size, 1)
    for value, size in zip(start, sizes):
        _check_int("coordinate", value, 0)
        if value >= size:
            raise ValueError(f"coordinate {value} is outside 0..{size - 1}")
    _check_int("steps", steps, 0)


def _staying_paths(position: int, size: int, steps: int) -> int:
    """Count the +1/-1 sequences that never leave 0..size-1 on one axis."""
    ways = [0] * size  # ways[i]: sequences so far that stand on i
    ways[position] = 1
    for _ in range(steps):
        following = [0] * size
        for i, count in enumerate(ways):
            if i > 0:
                following[i - 1] += count
            if i + 1 < size:
                following[i + 1] += count
        ways = following
    return sum(ways)


def probability_inside_box(
    start: Sequence[int], sizes: Sequence[int], steps: int
) -> float:
    """Return the probability that the walker never leaves a box of any dimension.

    Coordinate i must stay in 0..sizes[i]-1, and every step changes every
    coordinate by +1 or -1. Raise ValueError for bad input.
    """
    _check_box(start, sizes, steps)
    # A random corner direction is one fair coin per axis, so the axes are
    # independent and their counts multiply.
    staying = prod(_staying_paths(p, size, steps) for p, size in zip(start, sizes))
    return staying / 2 ** (steps * len(sizes))


def probability_inside(x: int, y: int, z: int, steps: int) -> float:
    """Return the probability that the walker stays in the 8 x 8 x 8 cube.

    A walker that leaves the cube is gone for good. Raise ValueError for a
    start outside the cube or for a step count that is not an integer >= 0.
    """
    return probability_inside_box((x, y, z), (SIDE,) * 3, steps)


def probability_ends_inside(x: int, y: int, z: int, steps: int) -> float:
    """Return the probability that the last position lies in the 8 x 8 x 8 cube.

    The walker may leave and come back. Raise ValueError as in the base problem.
    """
    _check_box((x, y, z), (SIDE,) * 3, steps)
    ending = 1
    for p in (x, y, z):
        # With `up` steps of +1 the coordinate ends at p + up - (steps - up).
        ending *= sum(
            comb(steps, up)
            for up in range(steps + 1)
            if 0 <= p + 2 * up - steps < SIDE
        )
    return ending / 8**steps


def probability_inside_with_traps(
    x: int, y: int, z: int, steps: int, traps: Collection[Cell]
) -> float:
    """Return the probability that the walker stays in the cube and off the traps.

    Each trap is a cell of the cube that ends the walk, and a start on a trap
    gives 0. Raise ValueError for bad input.
    """
    _check_box((x, y, z), (SIDE,) * 3, steps)
    blocked = set()
    for trap in traps:
        _check_box(trap, (SIDE,) * 3, 0)
        blocked.add(tuple(trap))

    ways: dict[Cell, int] = {} if (x, y, z) in blocked else {(x, y, z): 1}
    for _ in range(steps):
        following: dict[Cell, int] = {}
        for (a, b, c), count in ways.items():
            for da, db, dc in product((-1, 1), repeat=3):
                cell = (a + da, b + db, c + dc)
                if cell not in blocked and all(0 <= v < SIDE for v in cell):
                    following[cell] = following.get(cell, 0) + count
        ways = following
    return sum(ways.values()) / 8**steps
