"""Smallest box id string under a remove, increment and reinsert operation."""

from __future__ import annotations

from itertools import combinations

DIGITS = "0123456789"
MAX_LIMITED_LENGTH = 16


def _parse(box_ids: str) -> list[int]:
    """Return the digit values, or raise ValueError for bad input."""
    if not isinstance(box_ids, str):
        raise ValueError("box_ids must be a string")
    # str.isdigit() accepts non-ASCII digits, so compare with the ten characters.
    if any(ch not in DIGITS for ch in box_ids):
        raise ValueError("box_ids must contain only the ASCII digits 0 to 9")
    return [ord(ch) - ord("0") for ch in box_ids]


def smallest_box_ids(box_ids: str) -> str:
    """Return the lexicographically smallest string that can be reached.

    One operation removes a digit d and inserts min(d + 1, 9) anywhere. Any
    number of operations is allowed, including zero.
    Raises ValueError unless box_ids is a string of ASCII digits.
    """
    counts = [0] * 10
    smallest_right = 9  # Smallest original digit strictly to the right.
    for digit in reversed(_parse(box_ids)):
        if digit > smallest_right:
            # A smaller digit must come before this one, so this one moves.
            counts[min(digit + 1, 9)] += 1
        else:
            # Nothing smaller follows, so this digit stays unchanged.
            counts[digit] += 1
            smallest_right = digit
    # Moved digits can go anywhere, so the final string is in sorted order.
    return "".join(ch * count for ch, count in zip(DIGITS, counts))


def fewest_operations(box_ids: str) -> int:
    """Return the fewest operations that reach the smallest reachable string.

    Moving a 9, which stays a 9, counts as one operation.
    Raises ValueError unless box_ids is a string of ASCII digits.
    """
    moves = 0
    smallest_right = 9
    for digit in reversed(_parse(box_ids)):
        if digit > smallest_right:
            moves += 1
        else:
            smallest_right = digit
    return moves


def smallest_within(box_ids: str, max_moves: int) -> str:
    """Return the smallest string reachable with at most max_moves operations.

    box_ids has at most 16 ASCII digits and max_moves is an int of at least 0.
    Raises ValueError for any other input.
    """
    digits = _parse(box_ids)
    if len(digits) > MAX_LIMITED_LENGTH:
        raise ValueError("box_ids is too long for a limited number of operations")
    if type(max_moves) is not int or max_moves < 0:
        raise ValueError("max_moves must be an int of at least 0")
    best = box_ids
    # Moving one digit twice is never better than moving it once, so it is
    # enough to try every set of at most max_moves positions.
    for size in range(1, min(max_moves, len(digits)) + 1):
        for chosen in combinations(range(len(digits)), size):
            moved = sorted(min(digits[i] + 1, 9) for i in chosen)
            kept = [d for i, d in enumerate(digits) if i not in chosen]
            best = min(best, _interleave(kept, moved))
    return best


def _interleave(kept: list[int], moved: list[int]) -> str:
    """Place the sorted moved digits into kept to make the smallest string."""
    result: list[int] = []
    used = 0
    for digit in kept:
        while used < len(moved) and moved[used] < digit:
            result.append(moved[used])
            used += 1
        result.append(digit)
    result.extend(moved[used:])
    return "".join(DIGITS[d] for d in result)


class BoxIdStream:
    """Digits arrive one at a time at the right end of a box id string."""

    def __init__(self) -> None:
        """Start with the empty string."""
        self._kept = [0] * 10  # Digits with nothing smaller after them.
        self._moved = [0] * 10  # Moved digits, stored at their new value.

    def append(self, digit: str) -> None:
        """Add one digit, given as a one-character string, at the right end.

        Raises ValueError, and changes nothing, for any other input.
        """
        values = _parse(digit)
        if len(values) != 1:
            raise ValueError("append takes exactly one digit")
        value = values[0]
        # Every kept digit above the new one now has a smaller digit after it.
        for larger in range(value + 1, 10):
            self._moved[min(larger + 1, 9)] += self._kept[larger]
            self._kept[larger] = 0
        self._kept[value] += 1

    def smallest(self) -> str:
        """Return the smallest reachable string for the digits added so far."""
        return "".join(
            ch * (kept + moved)
            for ch, kept, moved in zip(DIGITS, self._kept, self._moved)
        )
