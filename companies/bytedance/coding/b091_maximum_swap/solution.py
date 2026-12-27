"""Maximum swap: the largest number reachable by swapping at most two digits.

The base problem and most variants share one right-to-left scan, find_best_swap.
Every function uses loops, so Python's recursion limit does not matter.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

ASCII_DIGITS = frozenset("0123456789")
Swap = Tuple[int, int]


def _check_whole_number(value: int, name: str) -> None:
    """Raise ValueError unless value is an integer that is at least 0."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be an integer that is at least 0")


def _check_numeral(numeral: str) -> None:
    """Raise ValueError unless numeral is a plain decimal string."""
    if not isinstance(numeral, str) or not numeral:
        raise ValueError("numeral must be a non-empty string")
    # str.isdigit would also accept digits from other scripts.
    if not ASCII_DIGITS.issuperset(numeral):
        raise ValueError("numeral may hold only the ASCII digits 0 to 9")
    if len(numeral) > 1 and numeral[0] == "0":
        raise ValueError("numeral must not start with an extra 0")


def _swap_characters(text: str, i: int, j: int) -> str:
    """Return text with the characters at positions i < j exchanged."""
    return text[:i] + text[j] + text[i + 1:j] + text[i] + text[j + 1:]


def find_best_swap(numeral: str) -> Optional[Swap]:
    """Return the positions (i, j), i < j, of the best swap, or None.

    Position 0 is the leftmost digit. None means that no swap makes the number
    larger. When a swap helps, exactly one pair gives the largest result.
    """
    _check_numeral(numeral)
    best: Optional[Swap] = None
    largest_at = len(numeral) - 1  # rightmost copy of the largest digit so far
    for i in range(len(numeral) - 2, -1, -1):
        if numeral[i] > numeral[largest_at]:
            # The test is strict, so an equal digit keeps the copy further right.
            largest_at = i
        elif numeral[i] < numeral[largest_at]:
            # This position is further left than any earlier find, so it wins.
            best = (i, largest_at)
    return best


def maximum_swap(num: int) -> int:
    """Base problem: the largest value after at most one swap of two digits."""
    _check_whole_number(num, "num")
    return int(maximum_swap_numeral(str(num)))


def maximum_swap_numeral(numeral: str) -> str:
    """Variant 1: the same task for a decimal string of any length."""
    best = find_best_swap(numeral)
    return numeral if best is None else _swap_characters(numeral, *best)


def minimum_swap(num: int) -> int:
    """Variant 3: the smallest value after at most one swap.

    A swap that would put 0 in front of a longer number is not allowed.
    """
    _check_whole_number(num, "num")
    text = str(num)

    # First choice: a smaller nonzero digit for the leading position.
    front_at = 0
    for j in range(1, len(text)):
        # "<=" moves to the rightmost copy, but never to a copy of text[0].
        if text[j] != "0" and text[j] < text[0] and (
            front_at == 0 or text[j] <= text[front_at]
        ):
            front_at = j
    if front_at:
        return int(_swap_characters(text, 0, front_at))

    # Otherwise improve the leftmost later position, where 0 is allowed.
    best: Optional[Swap] = None
    smallest_at = len(text) - 1
    for i in range(len(text) - 2, 0, -1):
        if text[i] < text[smallest_at]:
            smallest_at = i
        elif text[i] > text[smallest_at]:
            best = (i, smallest_at)
    return num if best is None else int(_swap_characters(text, *best))


def maximum_swap_signed(num: int) -> int:
    """Variant 4: num may be negative, and the sign stays in place."""
    if isinstance(num, bool) or not isinstance(num, int):
        raise ValueError("num must be an integer")
    return maximum_swap(num) if num >= 0 else -minimum_swap(-num)


def maximum_k_swaps(num: int, k: int) -> int:
    """Variant 5: the largest value after at most k swaps.

    The search fixes digits from left to right. It keeps every arrangement that
    has the best possible prefix, with the most swaps left for that arrangement.
    """
    _check_whole_number(num, "num")
    _check_whole_number(k, "k")
    text = str(num)
    if k >= len(text) - 1:
        # Each swap can fix one position for good, so a full sort is reachable.
        return int("".join(sorted(text, reverse=True)))

    states: Dict[str, int] = {text: k}
    for i in range(len(text) - 1):
        # All states share the prefix before i, so they share this maximum.
        target = max(next(iter(states))[i:])
        next_states: Dict[str, int] = {}
        for digits, left in states.items():
            if digits[i] == target:
                next_states[digits] = max(left, next_states.get(digits, 0))
            elif left > 0:
                for j in range(i + 1, len(digits)):
                    if digits[j] == target:
                        moved = _swap_characters(digits, i, j)
                        next_states[moved] = max(left - 1, next_states.get(moved, 0))
        if not next_states:
            break  # No state has a swap left, so the arrangements are final.
        states = next_states
    # Equal-length digit strings compare in the same order as their values.
    return int(max(states))


def maximum_swap_arithmetic(num: int) -> int:
    """Follow-up 1: the base problem with integer arithmetic and no strings."""
    _check_whole_number(num, "num")
    largest_digit, largest_place = -1, 1
    best_gain = 0
    rest, place = num, 1
    while rest:
        rest, digit = divmod(rest, 10)
        if digit > largest_digit:
            largest_digit, largest_place = digit, place
        elif digit < largest_digit:
            # The larger digit moves up to place, and this digit moves down.
            best_gain = (largest_digit - digit) * (place - largest_place)
        place *= 10
    return num + best_gain


def maximum_swap_exactly_one(num: int) -> int:
    """Follow-up 3: the largest value when one swap must be made."""
    _check_whole_number(num, "num")
    text = str(num)
    if len(text) < 2:
        raise ValueError("a swap needs at least two digits")
    if find_best_swap(text) is not None or len(set(text)) < len(text):
        # A swap helps, or two equal digits can be swapped without any change.
        return maximum_swap(num)
    # The digits strictly fall, so the last two positions cost the least.
    return int(_swap_characters(text, len(text) - 2, len(text) - 1))


class MaximumSwapStream:
    """Follow-up 2: digits arrive from left to right, one at a time."""

    def __init__(self) -> None:
        self._length = 0
        self._last_digit = 9
        self._falling = True  # True while no digit is above the one before it.
        # first_below[x] is the first position in the opening non-increasing
        # run whose digit is less than x.
        self._first_below: List[Optional[int]] = [None] * 10
        self._largest_digit = -1  # largest digit after the opening run
        self._largest_at = -1  # its rightmost position

    def append(self, digit: int) -> Optional[Swap]:
        """Add a digit and return the best swap for the digits read so far."""
        if isinstance(digit, bool) or not isinstance(digit, int) or not 0 <= digit <= 9:
            raise ValueError("digit must be an integer from 0 to 9")
        if self._length == 1 and self._first_below[1] == 0:
            raise ValueError("a number with several digits must not start with 0")
        position = self._length
        self._length += 1
        if self._falling and digit <= self._last_digit:
            for x in range(digit + 1, 10):
                if self._first_below[x] is None:
                    self._first_below[x] = position
            self._last_digit = digit
            return None
        self._falling = False
        if digit >= self._largest_digit:
            self._largest_digit, self._largest_at = digit, position
        left = self._first_below[self._largest_digit]
        assert left is not None  # The run ended at a digit below the largest.
        return left, self._largest_at
