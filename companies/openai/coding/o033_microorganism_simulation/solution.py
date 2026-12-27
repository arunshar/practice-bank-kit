"""Microorganisms in a row that eat smaller neighbors from other families.

An organism is a pair (family, size). The family is one letter and the size
is a positive integer. A row is a list of organisms from left to right.
"""

from __future__ import annotations

Organism = tuple[str, int]


def _check(organisms: list[Organism]) -> None:
    """Raise ValueError unless the row is non-empty and every pair is valid."""
    if not organisms:
        raise ValueError("the row must hold at least one organism")
    for family, size in organisms:
        if not isinstance(family, str) or len(family) != 1 or not family.isalpha():
            raise ValueError(f"family must be one letter, got {family!r}")
        if not isinstance(size, int) or isinstance(size, bool) or size < 1:
            raise ValueError(f"size must be a positive integer, got {size!r}")


def _can_eat(eater: Organism, target: Organism) -> bool:
    """Return True when the families differ and the target is strictly smaller."""
    return eater[0] != target[0] and eater[1] > target[1]


def _play_round(row: list[Organism]) -> list[Organism]:
    """Return the row after one round. The input row is not changed.

    The loop never deletes anything while it runs. That is safe because an
    organism that has eaten is out of play until the next round. If the
    neighbor at index j was already eaten, the organism now standing next to i
    is the one that ate it, and that one can neither eat nor be eaten again.
    """
    n = len(row)
    busy = [False] * n      # True once the organism has eaten or been eaten
    eaten = [False] * n
    gain = [0] * n
    for i in range(n):
        if busy[i]:
            continue
        for j in (i - 1, i + 1):            # the left target comes first
            if 0 <= j < n and not busy[j] and _can_eat(row[i], row[j]):
                busy[i] = busy[j] = True
                eaten[j] = True
                gain[i] = row[j][1]
                break
    return [
        (family, size + gain[i])
        for i, (family, size) in enumerate(row)
        if not eaten[i]
    ]


def _play_round_fixed(row: list[Organism]) -> list[Organism]:
    """Return the row after one round in which each organism names one target."""
    n = len(row)
    choice = [-1] * n
    for i in range(n):
        for j in (i - 1, i + 1):
            if 0 <= j < n and _can_eat(row[i], row[j]):
                choice[i] = j
                break
    busy = [False] * n
    eaten = [False] * n
    gain = [0] * n
    for i, j in enumerate(choice):
        if j != -1 and not busy[i] and not busy[j]:
            busy[i] = busy[j] = True
            eaten[j] = True
            gain[i] = row[j][1]
    return [
        (family, size + gain[i])
        for i, (family, size) in enumerate(row)
        if not eaten[i]
    ]


def _format_largest(row: list[Organism]) -> str:
    """Return the largest organism as text. The leftmost one wins a tie."""
    family, size = max(row, key=lambda organism: organism[1])
    return f"{family} {size}"


def largest_organism(organisms: list[Organism]) -> str:
    """Return the largest organism of the final row as "<family> <size>".

    If several share the largest size, return the leftmost of them. Raise
    ValueError for the same invalid rows as round_history.
    """
    _check(organisms)
    row = list(organisms)
    while True:
        following = _play_round(row)
        if len(following) == len(row):
            return _format_largest(row)
        row = following


def round_history(organisms: list[Organism]) -> list[list[Organism]]:
    """Return the starting row and then the row after each round with a meal.

    The last entry is the final row, in which no organism can eat another.
    Raise ValueError for an empty row, a family that is not one letter, or a
    size that is not a positive integer. The input list is not changed.
    """
    _check(organisms)
    history = [list(organisms)]
    while True:
        following = _play_round(history[-1])
        if len(following) == len(history[-1]):   # nobody ate
            return history
        history.append(following)


def largest_organism_fixed_targets(organisms: list[Organism]) -> str:
    """Return the answer when each organism names one target per round.

    The target is named at the start of the round, and the left one is
    preferred. An organism whose named target is no longer available eats
    nothing in that round. The output and the errors match largest_organism.
    """
    _check(organisms)
    row = list(organisms)
    while True:
        following = _play_round_fixed(row)
        if len(following) == len(row):
            return _format_largest(row)
        row = following


def largest_family(organisms: list[Organism]) -> str:
    """Return the family with the largest total size in the final row.

    The text is "<family> <total>". If totals tie, return the family whose
    first member in the final row stands furthest left. The errors match
    largest_organism.
    """
    totals: dict[str, int] = {}
    for family, size in round_history(organisms)[-1]:
        totals[family] = totals.get(family, 0) + size
    best = max(totals, key=lambda family: totals[family])   # first one on a tie
    return f"{best} {totals[best]}"


def largest_organism_long_row(organisms: list[Organism]) -> str:
    """Return the same text as largest_organism, for rows of any length.

    The errors match largest_organism.
    """
    _check(organisms)
    n = len(organisms)
    family = [organism[0] for organism in organisms]
    size = [organism[1] for organism in organisms]
    left = list(range(-1, n - 1))           # -1 means no neighbor
    right = list(range(1, n)) + [-1]
    alive = [True] * n
    ate_in_round = [0] * n                  # 0 means never
    candidates = list(range(n))             # who might eat, left to right
    round_number = 0
    while candidates:
        round_number += 1
        eaters: list[int] = []
        for i in candidates:
            if not alive[i]:
                continue
            for j in (left[i], right[i]):
                if (
                    j != -1
                    and ate_in_round[j] != round_number
                    and family[i] != family[j]
                    and size[i] > size[j]
                ):
                    size[i] += size[j]
                    ate_in_round[i] = round_number
                    alive[j] = False
                    before, after = left[j], right[j]
                    if before != -1:
                        right[before] = after
                    if after != -1:
                        left[after] = before
                    eaters.append(i)
                    break
        # Only an eater, or an organism next to one, can have a meal next round.
        candidates = []
        for i in eaters:
            for k in (left[i], i, right[i]):
                if k != -1 and (not candidates or k > candidates[-1]):
                    candidates.append(k)
    return _format_largest([(family[i], size[i]) for i in range(n) if alive[i]])
