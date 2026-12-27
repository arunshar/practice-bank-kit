"""g113: group piano notes into hand placements, with variants and follow-ups.

One placement covers a set of notes when highest - lowest <= k.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Sequence
from fractions import Fraction
from math import floor

Note = int | float | Fraction

FIVE_FINGER_SPAN = 4  # five adjacent keys: the outer two differ by 4


def _check_span(k: Note) -> None:
    # bool is a subclass of int, so it needs its own test. "not k >= 0"
    # also rejects a float NaN.
    if isinstance(k, bool) or not isinstance(k, (int, float, Fraction)):
        raise ValueError("k must be a number")
    if not k >= 0:
        raise ValueError("k must be at least 0")


# ------------------------------------------------------------- base question


def count_moves(notes: Iterable[Note], k: Note) -> int:
    """Return the fewest hand moves. The first placement is free."""
    _check_span(k)
    moves = 0
    low = high = None
    for note in notes:
        if low is None:
            low = high = note
            continue
        new_low, new_high = min(low, note), max(high, note)
        if new_high - new_low > k:
            moves += 1
            low = high = note  # the new group holds only this note
        else:
            low, high = new_low, new_high
    return moves


def count_moves_covered_keys(notes: Iterable[int], keys: int) -> int:
    """Same question when the hand covers `keys` adjacent integer keys."""
    if isinstance(keys, bool) or not isinstance(keys, int) or keys < 1:
        raise ValueError("keys must be an integer of at least 1")
    return count_moves(notes, keys - 1)


# ------------------------------------------------- groups, fingers, printing


def stream_groups(notes: Iterable[Note], k: Note) -> Iterator[list[Note]]:
    """Yield each group when the move that ends it occurs, then the last one."""
    _check_span(k)

    def generate() -> Iterator[list[Note]]:
        group: list[Note] = []
        low = high = None
        for note in notes:
            if group and max(high, note) - min(low, note) > k:
                yield group
                group = []
            if group:
                low, high = min(low, note), max(high, note)
            else:
                low = high = note
            group.append(note)
        if group:
            yield group

    return generate()


def assign_fingers(notes: Iterable[Note]) -> tuple[int, list[int]]:
    """Return (moves, fingers) for a five-finger hand.

    Finger 0 is the thumb, on the lowest note of the group, and 4 is the
    little finger. A note between two keys gets the finger of the key below.
    """
    fingers: list[int] = []
    groups = 0
    for group in stream_groups(notes, FIVE_FINGER_SPAN):
        groups += 1
        low = min(group)  # known only now, because the group is closed
        fingers.extend(floor(note - low) for note in group)
    return max(groups - 1, 0), fingers


def print_groups(
    notes: Iterable[Note],
    k: Note = FIVE_FINGER_SPAN,
    emit: Callable[[list[Note]], object] = print,
) -> int:
    """Emit each group as it closes and return the number of moves."""
    groups = 0
    for group in stream_groups(notes, k):
        emit(group)
        groups += 1
    return max(groups - 1, 0)


# --------------------------------------- other readings of "one placement"


def count_lifts_when_sliding_is_free(notes: Sequence[Note], k: Note) -> int:
    """Count lifts if the hand may slide freely while a finger stays down.

    A slide must keep the last key covered, so a lift is needed only when
    two neighboring notes are more than k apart.
    """
    _check_span(k)
    return sum(abs(b - a) > k for a, b in zip(notes, notes[1:]))


# ---------------------------------------------------------------- follow-ups


def count_moves_two_hands(notes: Sequence[Note], k: Note) -> int:
    """Return the fewest moves when either of two hands may play each note.

    Both first placements are free, and the hands may overlap or cross.
    """
    _check_span(k)
    keys = sorted(set(notes))
    # A hand is written as the lowest key it covers, or None before its first
    # note. States map an unordered pair of hands to the fewest moves so far.
    states: dict[tuple, int] = {(None, None): 0}

    def covers(low: Note | None, note: Note) -> bool:
        return low is not None and low <= note and note - low <= k

    for note in notes:
        lows = [key for key in keys if covers(key, note)]
        after: dict[tuple, int] = {}
        for (a, b), moves in states.items():
            if covers(a, note) or covers(b, note):
                options = [((a, b), moves)]  # moving early never helps
            else:
                options = [
                    ((low, other), moves + (moved is not None))
                    for moved, other in ((a, b), (b, a))
                    for low in lows
                ]
            for (x, y), cost in options:
                if y is None or (x is not None and y < x):
                    x, y = y, x  # the two hands are interchangeable
                if cost < after.get((x, y), cost + 1):
                    after[x, y] = cost
        states = after
    return min(states.values())


def least_travel(notes: Iterable[Note], k: Note) -> tuple[int, Note]:
    """Return (moves, distance) with both as small as possible at once.

    A hand position is the low end p of the covered range [p, p + k], and p
    may be any number. The distance is the sum of the changes of p.
    """
    moves = 0
    distance: Note = 0
    first = last = None  # the best positions so far form [first, last]
    for group in stream_groups(notes, k):
        low, high = max(group) - k, min(group)  # positions that fit the group
        if first is None:
            first, last = low, high
            continue
        moves += 1
        if low > last:
            distance += low - last
            first = last = low
        else:  # neighboring greedy groups never share a position
            distance += first - high
            first = last = high
    return moves, distance
