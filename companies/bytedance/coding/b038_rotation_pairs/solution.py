"""b038: count index pairs whose numbers are digit rotations of each other.

Main idea: all rotations of a number share one smallest rotation, so that
smallest rotation is a group key. A running count per key gives the pairs.

Rotations stay as fixed-width text. Converting one to an integer would drop
its leading zeros and would mix up numbers of different lengths.
"""

from __future__ import annotations

from collections.abc import Iterable

ASCII_DIGITS = frozenset("0123456789")


def _check_positive_int(value: object) -> int:
    """Return value unchanged, or raise ValueError if it is not a positive int."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"expected an integer, got {value!r}")
    if value < 1:
        raise ValueError("every number must be at least 1")
    return value


def _check_numeral(text: object) -> str:
    """Return text unchanged, or raise ValueError if it is not a positive numeral."""
    # str.isdigit accepts digits outside ASCII, so test the ten digits directly.
    if not isinstance(text, str) or not text or not ASCII_DIGITS.issuperset(text):
        raise ValueError("expected a non-empty string of the digits 0 to 9")
    if text[0] == "0":
        raise ValueError("a positive number must not start with 0")
    return text


def smallest_rotation(value: int) -> str:
    """Return the smallest rotation of value as text. O(d^2) for d digits."""
    text = str(_check_positive_int(value))
    return min(text[cut:] + text[:cut] for cut in range(len(text)))


def count_rotation_pairs(numbers: Iterable[int]) -> int:
    """Base problem: O(n d^2) expected time for n numbers of at most d digits."""
    seen: dict[str, int] = {}
    pairs = 0
    for value in numbers:
        key = smallest_rotation(value)
        earlier = seen.get(key, 0)
        pairs += earlier  # this position pairs with every earlier match
        seen[key] = earlier + 1
    return pairs


# ---------------------------------------------------------------- variant 1
def rotation_groups(numbers: Iterable[int]) -> list[list[int]]:
    """Return the positions of each rotation group that has two or more members."""
    groups: dict[str, list[int]] = {}
    for position, value in enumerate(numbers):
        groups.setdefault(smallest_rotation(value), []).append(position)
    # A dict keeps insertion order, so groups are ordered by first position.
    return [positions for positions in groups.values() if len(positions) >= 2]


# ---------------------------------------------------------------- variant 2
def count_distinct_value_pairs(numbers: Iterable[int]) -> int:
    """Count pairs of different values that are rotations, each pair once."""
    # Check before building the set, because True and 1 are equal in a set.
    return count_rotation_pairs({_check_positive_int(value) for value in numbers})


# ---------------------------------------------------------------- variant 3
def least_rotation_start(text: str) -> int:
    """Return a start index of the smallest rotation of text in O(len(text)).

    first and second are two candidate starts, and matched is the number of
    equal characters so far. After a mismatch, the losing start and the next
    matched starts all lose to a rotation of the other side, so skip them.
    """
    size = len(text)
    first, second, matched = 0, 1, 0
    while first < size and second < size and matched < size:
        left = text[(first + matched) % size]
        right = text[(second + matched) % size]
        if left == right:
            matched += 1
            continue
        if left > right:
            first += matched + 1
        else:
            second += matched + 1
        if first == second:
            second += 1
        matched = 0
    return min(first, second)


def count_rotation_pairs_long(numerals: Iterable[str]) -> int:
    """Same count for decimal strings, in expected time linear in all digits."""
    seen: dict[str, int] = {}
    pairs = 0
    for numeral in numerals:
        text = _check_numeral(numeral)
        start = least_rotation_start(text)
        key = text[start:] + text[:start]
        earlier = seen.get(key, 0)
        pairs += earlier
        seen[key] = earlier + 1
    return pairs


# ------------------------------------------------------- follow-ups 2 and 3
def integer_rotation_key(value: int) -> tuple[int, int]:
    """Return (digit count, smallest rotation) using integer arithmetic only.

    The digit count must stay in the key: 1 and 10 both have the smallest
    rotation value 1 once leading zeros are ignored.
    """
    _check_positive_int(value)
    digits, top_power = 1, 1
    while value // top_power >= 10:
        digits += 1
        top_power *= 10
    best = current = value
    for _ in range(digits - 1):
        # Move the last digit to the front. top_power keeps the width fixed.
        current = (current % 10) * top_power + current // 10
        best = min(best, current)
    return digits, best


class RotationPairCounter:
    """Keep the pair count up to date while numbers arrive one at a time."""

    def __init__(self) -> None:
        self._seen: dict[tuple[int, int], int] = {}
        self.pairs = 0

    def add(self, value: int) -> int:
        """Add one number and return the total number of pairs so far."""
        key = integer_rotation_key(value)
        earlier = self._seen.get(key, 0)
        self.pairs += earlier
        self._seen[key] = earlier + 1
        return self.pairs


if __name__ == "__main__":
    print(count_rotation_pairs([13, 5604, 31, 2, 13, 4560, 546, 654, 456]))  # 5
