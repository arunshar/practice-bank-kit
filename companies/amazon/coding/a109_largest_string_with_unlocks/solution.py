"""Build the largest sequence from elements that unlock over time."""

from __future__ import annotations

import heapq


def _validate(length: int, state: str, m: int) -> None:
    """Raise ValueError when the input breaks the stated rules."""
    if length != len(state):
        raise ValueError("the elements and state must have the same length")
    if any(flag not in ("0", "1") for flag in state):
        raise ValueError("state may hold only the characters 0 and 1")
    if isinstance(m, bool) or not isinstance(m, int) or m < 0:
        raise ValueError("m must be a non-negative integer")


def _validate_values(values: list[int], state: str, m: int) -> None:
    """Raise ValueError unless every value is a positive integer and the rest is valid."""
    _validate(len(values), state, m)
    if any(isinstance(v, bool) or not isinstance(v, int) or v <= 0 for v in values):
        raise ValueError("every value must be a positive integer")


def _check_enough_positions(state: str, m: int) -> None:
    """Raise ValueError when fewer than m positions can ever open."""
    first_open = state.find("1")
    reachable = len(state) - first_open if first_open != -1 else 0
    if m > reachable:
        raise ValueError("m is larger than the number of positions that can open")


def _pick_positions(keys: list[int], state: str, m: int) -> list[int]:
    """Pick m positions, largest key first, on input that is already validated."""
    _check_enough_positions(state, m)

    # opens_after[t] lists the positions that become available after t updates.
    # That is the distance to the nearest 1 at or to the left of the position.
    # The last pick sees m - 1 updates, so later positions can be ignored.
    opens_after: list[list[int]] = [[] for _ in range(m)]
    last_one = -1
    for position, flag in enumerate(state):
        if flag == "1":
            last_one = position
        if last_one != -1 and position - last_one < m:
            opens_after[position - last_one].append(position)

    # heapq is a min-heap, so the negated key puts the largest first. A pop
    # removes the entry, so a used position cannot be picked again.
    available: list[tuple[int, int]] = []
    picked: list[int] = []
    for newly_open in opens_after:
        for position in newly_open:
            heapq.heappush(available, (-keys[position], position))
        picked.append(heapq.heappop(available)[1])
    return picked


def largest_sequence(values: list[int], state: str, m: int) -> list[int]:
    """Return the lexicographically largest list of m picked values.

    A value is available when its state character is 1, and each position is
    used at most once. After each pick, every 0 directly to the right of a 1
    becomes 1. Raise ValueError for invalid input, or when fewer than m
    positions can ever open.
    """
    _validate_values(values, state, m)
    return [values[i] for i in _pick_positions(values, state, m)]


def largest_sequence_positions(values: list[int], state: str, m: int) -> list[int]:
    """Return the m picked positions (0-based), first pick first.

    The values picked are those of largest_sequence. When equal values are
    available, the smallest position is picked. Raise ValueError for invalid
    input, or when fewer than m positions can ever open.
    """
    _validate_values(values, state, m)
    return _pick_positions(values, state, m)


def largest_string(elements: str, state: str, m: int) -> str:
    """Return the lexicographically largest string of m picked characters.

    The rules are those of largest_sequence, and characters are compared by
    Unicode code point. Raise ValueError for invalid input, or when fewer than
    m positions can ever open.
    """
    _validate(len(elements), state, m)
    keys = [ord(character) for character in elements]
    return "".join(elements[i] for i in _pick_positions(keys, state, m))


def largest_sequence_with_reuse(values: list[int], state: str, m: int) -> list[int]:
    """Return the largest list of m values when a picked position stays available.

    The unlock rule is the same as in largest_sequence, and m may be larger
    than the number of values. Raise ValueError for invalid input, or when
    m > 0 and state has no 1.
    """
    _validate_values(values, state, m)
    if m == 0:
        return []
    if "1" not in state:
        raise ValueError("no position can ever open")

    # best_opening[t] is the largest value that opens after exactly t updates.
    # Zero stands for "nothing opens", because every real value is positive.
    steps = min(m, len(state))
    best_opening = [0] * steps
    last_one = -1
    for position, flag in enumerate(state):
        if flag == "1":
            last_one = position
        if last_one != -1 and position - last_one < steps:
            wait = position - last_one
            best_opening[wait] = max(best_opening[wait], values[position])

    result: list[int] = []
    best = 0
    for opening in best_opening:
        best = max(best, opening)
        result.append(best)
    # Nothing new opens after len(state) - 1 updates, so the best stays fixed.
    return result + [best] * (m - steps)


def largest_sequence_picked_unlocks(values: list[int], state: str, m: int) -> list[int]:
    """Return the largest list of m values when only picks unlock.

    After position i is picked, position i + 1 becomes available and nothing
    else changes. Each position is used at most once. Raise ValueError for
    invalid input, or when fewer than m positions can ever open.
    """
    _validate_values(values, state, m)
    _check_enough_positions(state, m)

    # Each 1 starts a chain that runs up to the next 1. A chain can only be
    # consumed from its front, so the task is to merge the chains.
    starts = [i for i, flag in enumerate(state) if flag == "1"]
    ends = starts[1:] + [len(state)]
    chains = [list(values[start:end]) for start, end in zip(starts, ends)]

    result: list[int] = []
    for _ in range(m):
        # Compare whole remaining chains, because equal front values must be
        # separated by what they unlock later.
        best = max(range(len(chains)), key=chains.__getitem__)
        result.append(chains[best][0])
        chains[best] = chains[best][1:]
    return result
