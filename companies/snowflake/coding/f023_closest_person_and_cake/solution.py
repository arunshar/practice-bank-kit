"""f023: the closest person and cake on a line, and matching people with cakes."""

from heapq import heapify, heappop, heappush
from typing import Dict, Iterator, List, Optional, Sequence, Tuple

EMPTY = 0
PERSON = 1
CAKE = 2


# ---------------------------------------------------------------------------
# Input check
# ---------------------------------------------------------------------------


def _check(cells: Sequence[int]) -> None:
    """Raise ValueError unless every value is the int 0, 1 or 2."""
    for value in cells:
        # The type is compared too, because True == 1 and 2.0 == 2.
        if type(value) is not int or value not in (EMPTY, PERSON, CAKE):
            raise ValueError(f"unexpected cell value: {value!r}")


# ---------------------------------------------------------------------------
# Base problem and the nearest-opposite variant
# ---------------------------------------------------------------------------


def closest_person_cake(cells: Sequence[int]) -> int:
    """Return the smallest index distance between any PERSON and any CAKE.

    Return -1 when there is no person or no cake.
    Raise ValueError when a value is not EMPTY, PERSON or CAKE.
    """
    _check(cells)
    best = -1
    last_person = last_cake = -1  # -1 means "not seen yet"
    for index, value in enumerate(cells):
        if value == EMPTY:
            continue
        if value == PERSON:
            last_person = index
            other = last_cake
        else:
            last_cake = index
            other = last_person
        if other != -1 and (best == -1 or index - other < best):
            best = index - other
    return best


def nearest_opposite_distances(cells: Sequence[int]) -> List[Optional[int]]:
    """Return, per index, the distance to the nearest cell of the other kind.

    A PERSON looks for a CAKE and a CAKE looks for a PERSON. An EMPTY cell
    gives None. A person or a cake with no opposite anywhere gives -1.
    Raise ValueError when a value is not EMPTY, PERSON or CAKE.
    """
    _check(cells)
    result: List[Optional[int]] = [
        None if value == EMPTY else -1 for value in cells
    ]
    n = len(cells)
    # The first pass finds the nearest opposite on the left, the second pass
    # finds the nearest opposite on the right.
    for order in (range(n), range(n - 1, -1, -1)):
        last = {PERSON: -1, CAKE: -1}
        for index in order:
            value = cells[index]
            if value == EMPTY:
                continue
            last[value] = index
            other = last[CAKE if value == PERSON else PERSON]
            if other != -1:
                distance = abs(index - other)
                if result[index] == -1 or distance < result[index]:
                    result[index] = distance
    return result


# ---------------------------------------------------------------------------
# Follow-up: match the closest remaining pair again and again
# ---------------------------------------------------------------------------


def _match_steps(cells: Sequence[int]) -> Iterator[Tuple[int, int, bool]]:
    """Yield (person, cake, tied) for each step of the matching.

    tied is true when another remaining pair had the same smallest distance.
    """
    spots = [i for i, value in enumerate(cells) if value != EMPTY]
    # before and after link each remaining spot to its remaining neighbors.
    # -1 marks an end of the line.
    before = dict(zip(spots, [-1] + spots[:-1]))
    after = dict(zip(spots, spots[1:] + [-1]))
    gone = set()

    def entry(a: int, b: int) -> Tuple[int, int, int]:
        person, cake = (a, b) if cells[a] == PERSON else (b, a)
        return b - a, person, cake

    # Only a person and a cake that are neighbors can be a closest pair.
    heap = [entry(a, b) for a, b in zip(spots, spots[1:]) if cells[a] != cells[b]]
    heapify(heap)

    def drop_old_entries() -> None:
        while heap and (heap[0][1] in gone or heap[0][2] in gone):
            heappop(heap)

    drop_old_entries()
    while heap:
        distance, person, cake = heappop(heap)
        drop_old_entries()  # These do not touch the pair that was just taken.
        tied = bool(heap) and heap[0][0] == distance
        yield person, cake, tied
        gone.update((person, cake))
        # The two outer neighbors now stand next to each other.
        left = before[min(person, cake)]
        right = after[max(person, cake)]
        if left != -1:
            after[left] = right
        if right != -1:
            before[right] = left
        if left != -1 and right != -1 and cells[left] != cells[right]:
            heappush(heap, entry(left, right))
        drop_old_entries()


def closest_pairs_first(cells: Sequence[int]) -> List[Tuple[int, int]]:
    """Return (person, cake) pairs, taking the closest remaining pair each time.

    Both members of a pair leave the line, and the rest keep their indices.
    Stop when no person or no cake is left. On a tie, take the smaller person
    index, then the smaller cake index.
    Raise ValueError when a value is not EMPTY, PERSON or CAKE.
    """
    _check(cells)
    return [(person, cake) for person, cake, _ in _match_steps(cells)]


def closest_pairs_total(cells: Sequence[int]) -> int:
    """Return the sum of the distances of the pairs in closest_pairs_first.

    Return 0 when there is no pair.
    Raise ValueError when a value is not EMPTY, PERSON or CAKE.
    """
    return sum(abs(p - c) for p, c in closest_pairs_first(cells))


def closest_pair_is_always_unique(cells: Sequence[int]) -> bool:
    """Return True when no step of the matching has a tie.

    A step has a tie when two or more remaining (person, cake) pairs share the
    smallest distance. Return True when there is no step at all.
    Raise ValueError when a value is not EMPTY, PERSON or CAKE.
    """
    _check(cells)
    return not any(tied for _, _, tied in _match_steps(cells))


# ---------------------------------------------------------------------------
# Variant: smallest total distance
# ---------------------------------------------------------------------------


def best_assignment(cells: Sequence[int]) -> Optional[Dict[int, int]]:
    """Return {person index: cake index} with the smallest total distance.

    Every person gets a different cake. Return None when there are more
    people than cakes. When several assignments have the same total, list the
    cakes in order of person index and choose the smallest list.
    Raise ValueError when a value is not EMPTY, PERSON or CAKE.
    """
    _check(cells)
    people = [i for i, value in enumerate(cells) if value == PERSON]
    cakes = [i for i, value in enumerate(cells) if value == CAKE]
    if len(people) > len(cakes):
        return None
    # cost[i][j] is the least total for the first i people and first j cakes.
    infinity = float("inf")
    cost: List[List[float]] = [[0] * (len(cakes) + 1)]
    for i, person in enumerate(people, start=1):
        line: List[float] = [infinity] * (len(cakes) + 1)
        for j in range(i, len(cakes) + 1):
            take = cost[i - 1][j - 1] + abs(person - cakes[j - 1])
            line[j] = min(line[j - 1], take)
        cost.append(line)
    # Walk back. Skipping a cake whenever that is free picks smaller indices.
    result: Dict[int, int] = {}
    j = len(cakes)
    for i in range(len(people), 0, -1):
        while cost[i][j] == cost[i][j - 1]:
            j -= 1
        result[people[i - 1]] = cakes[j - 1]
        j -= 1
    return dict(sorted(result.items()))


def assigned_cake(cells: Sequence[int], person: int) -> int:
    """Return the cake index that best_assignment gives to one person.

    person is an index into cells. Return -1 when there are more people than
    cakes. Raise ValueError when cells is not valid, or when person is out of
    range or does not hold a PERSON.
    """
    _check(cells)
    if not 0 <= person < len(cells) or cells[person] != PERSON:
        raise ValueError("person must be the index of a person")
    assignment = best_assignment(cells)
    return -1 if assignment is None else assignment[person]
