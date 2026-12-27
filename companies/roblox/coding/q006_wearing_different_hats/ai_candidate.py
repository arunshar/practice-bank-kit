"""Assign each person one accepted hat, with every hat worn at most once.

The score form and the count form use a bitmask DP over the set of people who
already wear a hat. The large-input follow-up uses greedy selection with
augmenting paths.
"""

from __future__ import annotations

from collections import deque
from typing import Optional, Sequence

MODULUS = 1_000_000_007
_ASCII_DIGITS = frozenset("0123456789")


def _validate_hats(
    hat_lists: Sequence[Sequence[int]], hat_count: Optional[int] = None
) -> list[set[int]]:
    """Return one set of accepted hats per person, or raise ValueError."""
    accepted: list[set[int]] = []
    for person, hats in enumerate(hat_lists):
        for hat in hats:
            if type(hat) is not int or hat < 1:
                raise ValueError(f"person {person} has a bad hat number: {hat!r}")
            if hat_count is not None and hat > hat_count:
                raise ValueError(f"person {person} lists unknown hat {hat}")
        accepted.append(set(hats))
    return accepted


def _validate_points(points: Sequence[int]) -> None:
    for value in points:
        if type(value) is not int or value < 0:
            raise ValueError(f"bad hat value: {value!r}")


def _group_by_hat(accepted: Sequence[set[int]]) -> dict[int, list[int]]:
    """Map each hat to the people who accept it."""
    wearers: dict[int, list[int]] = {}
    for person, hats in enumerate(accepted):
        for hat in hats:
            wearers.setdefault(hat, []).append(person)
    return wearers


def assignments_and_best(
    preferences: Sequence[Sequence[int]], points: Sequence[int]
) -> tuple[int, int]:
    """Return (number of valid assignments, largest total value).

    Return (0, 0) when no valid assignment exists. Raise ValueError for a hat
    number outside 1..len(points) or a negative value.
    """
    n = len(preferences)
    if n == 0:
        _validate_points(points)
        return 1, 0
    if n > len(points):
        return 0, 0  # not enough hats for everyone

    accepted = _validate_hats(preferences, len(points))
    _validate_points(points)

    full = (1 << n) - 1
    ways = [0] * (full + 1)
    best = [0] * (full + 1)
    ways[0] = 1

    for hat, people in _group_by_hat(accepted).items():
        value = points[hat - 1]
        # Descending order keeps the current hat from being used twice.
        for mask in range(full, -1, -1):
            if ways[mask] == 0:
                continue
            for person in people:
                bit = 1 << person
                if mask & bit:
                    continue
                ways[mask | bit] += ways[mask]
                best[mask | bit] = max(best[mask | bit], best[mask] + value)

    if best[full] == 0:
        return 0, 0
    return ways[full], best[full]


def count_assignments(hats: Sequence[Sequence[int]]) -> int:
    """Return the number of valid assignments modulo MODULUS.

    Hat numbers may be any positive integers. Raise ValueError for other labels.
    """
    accepted = _validate_hats(hats)
    full = (1 << len(accepted)) - 1
    ways = [0] * (full + 1)
    ways[0] = 1
    for people in _group_by_hat(accepted).values():
        for mask in range(full, -1, -1):
            if ways[mask] == 0:
                continue
            for person in people:
                bit = 1 << person
                if not mask & bit:
                    ways[mask | bit] = (ways[mask | bit] + ways[mask]) % MODULUS
    return ways[full]


def _read_integers(text: str) -> list[int]:
    values = []
    for token in text.split():
        if not _ASCII_DIGITS.issuperset(token):
            raise ValueError(f"not a non-negative integer: {token!r}")
        values.append(int(token))
    return values


def _take(values: list[int], start: int, count: int) -> list[int]:
    chunk = values[start:start + count]
    if len(chunk) != count:
        raise ValueError("the input ends too early")
    return chunk


def _read_lists(values: list[int], start: int, n: int) -> tuple[list[list[int]], int]:
    lists = []
    for _ in range(n):
        (k,) = _take(values, start, 1)
        lists.append(_take(values, start + 1, k))
        start += 1 + k
    return lists, start


def solve_score_text(text: str) -> str:
    """Read "n m", n lines "k h1 .. hk" and m values. Return "count best".

    Raise ValueError when numbers are missing, left over or malformed.
    """
    values = _read_integers(text)
    n, m = _take(values, 0, 2)
    preferences, position = _read_lists(values, 2, n)
    points = _take(values, position, m)
    if position + m != len(values):
        raise ValueError("the input has extra numbers")
    count, best = assignments_and_best(preferences, points)
    return f"{count} {best}"


def solve_count_text(text: str) -> str:
    """Read "n" and n lines "k h1 .. hk". Return the count modulo MODULUS.

    Raise ValueError when numbers are missing, left over or malformed.
    """
    values = _read_integers(text)
    (n,) = _take(values, 0, 1)
    hats, position = _read_lists(values, 1, n)
    if position != len(values):
        raise ValueError("the input has extra numbers")
    return str(count_assignments(hats))


def _max_total(accepted: Sequence[set[int]], points: Sequence[int]) -> Optional[int]:
    """Take hats from most to least valuable, keeping each hat that still fits."""
    wearers = _group_by_hat(accepted)
    hat_of: list[Optional[int]] = [None] * len(accepted)
    placed = 0
    total = 0

    for new_hat in sorted(wearers, key=lambda hat: points[hat - 1], reverse=True):
        if placed == len(accepted):
            break
        # Each reached person maps to (hat offered, person who gives that hat up).
        reached: dict[int, tuple[int, Optional[int]]] = {}
        queue: deque[tuple[int, Optional[int]]] = deque([(new_hat, None)])
        end: Optional[int] = None
        while queue and end is None:
            hat, giver = queue.popleft()
            for person in wearers[hat]:
                if person in reached:
                    continue
                reached[person] = (hat, giver)
                current = hat_of[person]
                if current is None:
                    end = person
                    break
                queue.append((current, person))
        if end is None:
            continue
        person: Optional[int] = end
        while person is not None:
            hat_of[person], person = reached[person]
        placed += 1
        total += points[new_hat - 1]

    return total if placed == len(accepted) else None


def best_total(
    preferences: Sequence[Sequence[int]], points: Sequence[int]
) -> Optional[int]:
    """Return the largest total value, or None when no valid assignment exists.

    Runs in polynomial time, so a few hundred people and hats are fine.
    """
    accepted = _validate_hats(preferences, len(points))
    _validate_points(points)
    return _max_total(accepted, points)


def one_best_assignment(
    preferences: Sequence[Sequence[int]], points: Sequence[int]
) -> Optional[list[int]]:
    """Return a list whose entry i is the hat of person i, with the largest total.

    Among equal totals, return the lexicographically smallest list.
    Return None when no valid assignment exists.
    """
    accepted = _validate_hats(preferences, len(points))
    _validate_points(points)
    target = _max_total(accepted, points)
    if target is None:
        return None

    chosen: list[int] = []
    for person, hats in enumerate(preferences):
        for hat in hats:
            if hat in chosen:
                continue
            taken = {*chosen, hat}
            others = [options - taken for options in accepted[person + 1:]]
            remaining = _max_total(others, points)
            if remaining is not None and points[hat - 1] + remaining == target:
                chosen.append(hat)
                target = remaining
                break
    return chosen


if __name__ == "__main__":
    import sys

    print(solve_score_text(sys.stdin.read()))
