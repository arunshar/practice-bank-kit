"""u123: number of ways to give each person a different hat."""

from collections import deque
from typing import Dict, List, Optional, Sequence, Set, Tuple

MODULUS = 1_000_000_007


def _check_hats(
    hats: Sequence[Sequence[int]], highest: Optional[int] = None
) -> List[Set[int]]:
    """Return one set of hats per person, or raise ValueError on a bad number."""
    accepted: List[Set[int]] = []
    for person, liked in enumerate(hats):
        for hat in liked:
            # type() also turns away True and False, which are ints in Python.
            if type(hat) is not int or hat < 1:
                raise ValueError(f"person {person} has a bad hat number: {hat!r}")
            if highest is not None and hat > highest:
                raise ValueError(f"person {person} lists unknown hat {hat}")
        accepted.append(set(liked))  # A repeated number means the same hat.
    return accepted


def _people_by_hat(accepted: Sequence[Set[int]]) -> Dict[int, List[int]]:
    """Turn the lists around: for each hat, the people who like it."""
    people_by_hat: Dict[int, List[int]] = {}
    for person, liked in enumerate(accepted):
        for hat in liked:
            people_by_hat.setdefault(hat, []).append(person)
    return people_by_hat


def count_assignments(hats: Sequence[Sequence[int]]) -> int:
    """Return the number of valid assignments, modulo MODULUS.

    hats[i] lists the hats that person i likes. Hat numbers may be any positive
    integers. Raise ValueError for any other hat number.
    """
    accepted = _check_hats(hats)
    people_by_hat = _people_by_hat(accepted)
    n = len(accepted)
    if len(people_by_hat) < n:
        return 0  # There are fewer different hats than people.

    # ways[mask] counts the partial assignments of the hats seen so far in which the
    # people in mask, and nobody else, have a hat.
    size = 1 << n
    ways = [0] * size
    ways[0] = 1
    for people in people_by_hat.values():
        # Every target mask is larger than its source. Going downward means that
        # each source is read before this hat can change it, so no hat is reused.
        for mask in range(size - 1, -1, -1):
            if ways[mask] == 0:
                continue
            for person in people:
                bit = 1 << person
                if not mask & bit:
                    ways[mask | bit] = (ways[mask | bit] + ways[mask]) % MODULUS
    return ways[-1]


def assignments_and_best(
    hats: Sequence[Sequence[int]], points: Sequence[int]
) -> Tuple[int, int]:
    """Return (exact number of valid assignments, largest total value).

    Hat h is worth points[h - 1]. Return (0, 0) when no valid assignment exists.
    Raise ValueError for a hat number outside 1..len(points) or a bad value.
    """
    accepted = _check_hats(hats, len(points))
    for value in points:
        if type(value) is not int or value < 0:
            raise ValueError(f"bad hat value: {value!r}")
    people_by_hat = _people_by_hat(accepted)
    n = len(accepted)
    if len(people_by_hat) < n:
        return 0, 0

    size = 1 << n
    ways = [0] * size
    best = [0] * size  # best[mask] has a meaning only when ways[mask] > 0.
    ways[0] = 1
    for hat, people in people_by_hat.items():
        value = points[hat - 1]
        for mask in range(size - 1, -1, -1):
            if ways[mask] == 0:
                continue
            total = best[mask] + value
            for person in people:
                bit = 1 << person
                if mask & bit:
                    continue
                target = mask | bit
                if ways[target] == 0 or total > best[target]:
                    best[target] = total
                ways[target] += ways[mask]
    if ways[-1] == 0:
        return 0, 0
    return ways[-1], best[-1]


def one_assignment(hats: Sequence[Sequence[int]]) -> Optional[List[int]]:
    """Return a list whose entry i is a hat for person i, or None if none exists.

    Any valid assignment may be returned. This must also work for a few hundred
    people. Raise ValueError for the same bad input as count_assignments.
    """
    accepted = _check_hats(hats)
    hat_of: List[Optional[int]] = [None] * len(accepted)
    wearer: Dict[int, int] = {}
    for newcomer in range(len(accepted)):
        offered_to: Dict[int, int] = {}  # hat -> the person who would take it
        queue = deque([newcomer])
        free_hat: Optional[int] = None
        while queue and free_hat is None:
            person = queue.popleft()
            for hat in accepted[person]:
                if hat in offered_to:
                    continue
                offered_to[hat] = person
                if hat not in wearer:
                    free_hat = hat
                    break
                queue.append(wearer[hat])  # That person would need another hat.
        if free_hat is None:
            return None
        # Walk back. Each person takes the new hat and passes on the old one.
        hat = free_hat
        while hat is not None:
            person = offered_to[hat]
            old_hat = hat_of[person]
            hat_of[person] = hat
            wearer[hat] = person
            hat = old_hat
    return hat_of
