"""u122: number of ways to reach an exact exam score."""

from math import comb
from typing import List, Sequence

MODULUS = 1_000_000_007


def _check_int(value: object, lowest: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < lowest:
        raise ValueError(f"{name} must be an integer of at least {lowest}")


def _check_input(target: int, types: Sequence[Sequence[int]]) -> None:
    _check_int(target, 0, "target")
    for pair in types:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError("every type must be a pair [count, marks]")
        _check_int(pair[0], 1, "count")
        _check_int(pair[1], 1, "marks")


def _fill_table(target: int, types: Sequence[Sequence[int]]) -> List[int]:
    """Entry s counts the plans that reach exactly s points, for s from 0 to target."""
    ways = [0] * (target + 1)
    ways[0] = 1  # Answering nothing is the one way to score 0.
    for count, marks in types:
        # Going up, ways[s] becomes old[s] + old[s - marks] + old[s - 2*marks] + ...
        for s in range(marks, target + 1):
            ways[s] = (ways[s] + ways[s - marks]) % MODULUS
        # Keep only the first count + 1 terms of that sum. Going down means that
        # the entry we subtract still holds its full sum.
        too_many = (count + 1) * marks
        for s in range(target, too_many - 1, -1):
            ways[s] = (ways[s] - ways[s - too_many]) % MODULUS
    return ways


def count_ways(target: int, types: Sequence[Sequence[int]]) -> int:
    """Return the number of ways to score exactly `target`, modulo MODULUS.

    Each type is a pair [count, marks]. Two ways are the same when they answer
    the same number of questions of every type. Raise ValueError for bad input.
    """
    _check_input(target, types)
    if target > sum(count * marks for count, marks in types):
        return 0  # Full marks are not enough, so no table is needed.
    return _fill_table(target, types)[target]


def count_ways_up_to(target: int, types: Sequence[Sequence[int]]) -> List[int]:
    """Return a list whose entry s is count_ways(s, types), for s from 0 to target.

    Raise ValueError for the same bad input as count_ways.
    """
    _check_input(target, types)
    return _fill_table(target, types)


def count_ways_distinct_questions(
    target: int, types: Sequence[Sequence[int]]
) -> int:
    """Return the number of sets of questions worth exactly `target`, modulo MODULUS.

    Every question is different here, even when two questions have the same type.
    Raise ValueError for the same bad input as count_ways.
    """
    _check_input(target, types)
    if target > sum(count * marks for count, marks in types):
        return 0
    ways = [0] * (target + 1)
    ways[0] = 1
    for count, marks in types:
        most = min(count, target // marks)
        choose = [comb(count, j) % MODULUS for j in range(most + 1)]
        for s in range(target, marks - 1, -1):
            # choose[0] is 1, so the term for j = 0 is the old ways[s].
            ways[s] = sum(
                choose[j] * ways[s - j * marks]
                for j in range(min(most, s // marks) + 1)
            ) % MODULUS
    return ways[target]
