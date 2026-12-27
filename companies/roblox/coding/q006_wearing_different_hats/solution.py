"""Give every person one accepted hat, with no hat used twice.

A preference list holds, for each person, the hat numbers that the person accepts.
Hats are numbered from 1, and points[h - 1] is the value of hat h.
"""

from __future__ import annotations

from collections import deque
from typing import Optional, Sequence

MODULUS = 1_000_000_007
_ASCII_DIGITS = frozenset("0123456789")


# ---------------------------------------------------------------- validation

def _check_hat_lists(
    hat_lists: Sequence[Sequence[int]], hat_count: Optional[int]
) -> list[set[int]]:
    """Return one set of hats per person, or raise ValueError on a bad number."""
    accepted: list[set[int]] = []
    for person, hats in enumerate(hat_lists):
        for hat in hats:
            # type() also turns away True and False, which are ints in Python.
            if type(hat) is not int or hat < 1:
                raise ValueError(f"person {person} has a bad hat number: {hat!r}")
            if hat_count is not None and hat > hat_count:
                raise ValueError(f"person {person} lists unknown hat {hat}")
        accepted.append(set(hats))  # a repeated number means the same hat
    return accepted


def _check_points(points: Sequence[int]) -> None:
    for value in points:
        if type(value) is not int or value < 0:
            raise ValueError(f"bad hat value: {value!r}")


def _people_by_hat(accepted: list[set[int]]) -> dict[int, list[int]]:
    """Turn the lists around: for each hat, the people who accept it."""
    people_by_hat: dict[int, list[int]] = {}
    for person, hats in enumerate(accepted):
        for hat in hats:
            people_by_hat.setdefault(hat, []).append(person)
    return people_by_hat


# -------------------------------------------------- score form and count form

def assignments_and_best(
    preferences: Sequence[Sequence[int]], points: Sequence[int]
) -> tuple[int, int]:
    """Return (number of valid assignments, largest total value).

    The count is exact. Return (0, 0) when no valid assignment exists.
    Raise ValueError for a hat number outside 1..len(points) or a negative value.
    """
    accepted = _check_hat_lists(preferences, len(points))
    _check_points(points)
    people_by_hat = _people_by_hat(accepted)
    n = len(accepted)
    if len(people_by_hat) < n:
        return 0, 0  # there are fewer usable hats than people

    # ways[mask] counts the ways to give hats seen so far to exactly the people
    # in mask. best[mask] is the top total, and it has meaning only if ways > 0.
    size = 1 << n
    ways = [0] * size
    best = [0] * size
    ways[0] = 1
    for hat, people in people_by_hat.items():
        value = points[hat - 1]
        # Every target mask is larger than its source. Going downward means that
        # each source is read before this hat can change it, so no hat is reused.
        for mask in range(size - 1, -1, -1):
            if ways[mask] == 0:
                continue
            for person in people:
                bit = 1 << person
                if mask & bit:
                    continue
                target = mask | bit
                total = best[mask] + value
                if ways[target] == 0 or total > best[target]:
                    best[target] = total
                ways[target] += ways[mask]
    if ways[-1] == 0:
        return 0, 0
    return ways[-1], best[-1]


def count_assignments(hats: Sequence[Sequence[int]]) -> int:
    """Return the number of valid assignments modulo MODULUS.

    Hat numbers may be any positive integers. Raise ValueError for other labels.
    """
    accepted = _check_hat_lists(hats, None)
    people_by_hat = _people_by_hat(accepted)
    n = len(accepted)
    if len(people_by_hat) < n:
        return 0
    size = 1 << n
    ways = [0] * size
    ways[0] = 1
    for people in people_by_hat.values():
        for mask in range(size - 1, -1, -1):
            # A stored 0 may be a multiple of MODULUS. Skipping it adds 0 anyway.
            if ways[mask] == 0:
                continue
            for person in people:
                bit = 1 << person
                if not mask & bit:
                    ways[mask | bit] = (ways[mask | bit] + ways[mask]) % MODULUS
    return ways[-1]


# ------------------------------------------------------------------ text forms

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


# ------------------------------------------------------------------ follow-ups

def _best_total(accepted: Sequence[set[int]], points: Sequence[int]) -> Optional[int]:
    """Offer hats from most to least valuable, and keep each one that fits.

    A hat fits when the hats kept so far plus this one can all be worn at once.
    An augmenting path search decides that, and it may move earlier hats around.
    """
    people_by_hat = _people_by_hat(list(accepted))
    hat_of: list[Optional[int]] = [None] * len(accepted)
    kept = 0
    total = 0
    for new_hat in sorted(people_by_hat, key=lambda hat: -points[hat - 1]):
        if kept == len(accepted):
            break
        offered_by: dict[int, int] = {}  # person -> hat that reached the person
        queue = deque([new_hat])
        free_person: Optional[int] = None
        while queue and free_person is None:
            hat = queue.popleft()
            for person in people_by_hat[hat]:
                if person in offered_by:
                    continue
                offered_by[person] = hat
                current = hat_of[person]
                if current is None:
                    free_person = person
                    break
                queue.append(current)
        if free_person is None:
            continue  # this hat can never fit later either
        # Walk back along the path. Each person takes the hat that reached them.
        wearer = {hat: person for person, hat in enumerate(hat_of) if hat is not None}
        person = free_person
        while True:
            hat = offered_by[person]
            hat_of[person] = hat
            if hat == new_hat:
                break
            person = wearer[hat]
        kept += 1
        total += points[new_hat - 1]
    return total if kept == len(accepted) else None


def best_total(
    preferences: Sequence[Sequence[int]], points: Sequence[int]
) -> Optional[int]:
    """Return the largest total value, or None when no valid assignment exists.

    This must also work for a few hundred people and a few hundred hats.
    Raise ValueError for the same bad input as assignments_and_best.
    """
    accepted = _check_hat_lists(preferences, len(points))
    _check_points(points)
    return _best_total(accepted, points)


def one_best_assignment(
    preferences: Sequence[Sequence[int]], points: Sequence[int]
) -> Optional[list[int]]:
    """Return a list whose entry i is the hat of person i, with the largest total.

    Among equal totals, return the lexicographically smallest list.
    Return None when no valid assignment exists. Raise ValueError for bad input.
    """
    accepted = _check_hat_lists(preferences, len(points))
    _check_points(points)
    needed = _best_total(accepted, points)
    if needed is None:
        return None
    chosen: list[int] = []
    rest = accepted
    while rest:
        for hat in sorted(rest[0]):
            others = [hats - {hat} for hats in rest[1:]]
            remaining = _best_total(others, points)
            if remaining is not None and remaining + points[hat - 1] == needed:
                chosen.append(hat)
                needed = remaining
                rest = others
                break
        else:
            raise AssertionError("an optimal assignment must have a first hat")
    return chosen


if __name__ == "__main__":
    import sys

    print(solve_score_text(sys.stdin.read()))
