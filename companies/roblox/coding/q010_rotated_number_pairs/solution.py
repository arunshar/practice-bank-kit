"""q010: count index pairs whose numbers are digit rotations of each other."""

# Main idea: all rotations of a number share one smallest rotation, so that
# smallest rotation is a group key. A running count per key gives the pairs.
#
# Rotations stay as fixed-width text. Converting one to an integer would drop
# its leading zeros and would mix up numbers of different lengths.

from __future__ import annotations

from collections.abc import Iterable

_ASCII_DIGITS = frozenset("0123456789")


def _check_number(value: object) -> int:
    """Return value unchanged, or raise ValueError if it is not an int >= 0."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"expected an integer, got {value!r}")
    if value < 0:
        raise ValueError("negative numbers are not allowed")
    return value


def _check_numeral(text: object) -> str:
    """Return text unchanged, or raise ValueError if it is not a plain numeral."""
    # str.isdigit accepts digits outside ASCII, so test the ten digits directly.
    if not isinstance(text, str) or not text or not _ASCII_DIGITS.issuperset(text):
        raise ValueError("expected a non-empty string of the digits 0 to 9")
    if text[0] == "0" and text != "0":
        raise ValueError("a number must not start with an extra 0")
    return text


def _least_rotation(text: str) -> str:
    """Return the smallest rotation of text in O(len(text)) time.

    first and second are two candidate starts, and matched is the number of
    equal characters so far. After a mismatch, the losing start and the next
    matched starts all lose to a rotation of the other side, so skip them.

    The short O(d^2) version is:
        min(text[cut:] + text[:cut] for cut in range(len(text)))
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
    start = min(first, second)
    return text[start:] + text[:start]


def _count_equal_pairs(keys: Iterable[object]) -> int:
    """Return the number of position pairs that hold equal keys."""
    seen: dict[object, int] = {}
    pairs = 0
    for key in keys:
        earlier = seen.get(key, 0)
        pairs += earlier  # this position pairs with every earlier match
        seen[key] = earlier + 1
    return pairs


def count_rotation_pairs(numbers: Iterable[int]) -> int:
    """Return how many index pairs i < j hold numbers that form a cyclic pair.

    Raise ValueError for a negative number or a value that is not an integer.
    """
    return _count_equal_pairs(
        _least_rotation(str(_check_number(value))) for value in numbers
    )


# ---------------------------------------------------------------- variant 1
def count_distinct_value_pairs(numbers: Iterable[int]) -> int:
    """Return how many pairs of two different values form a cyclic pair.

    Each pair of values counts once. Raise ValueError for a bad value.
    """
    # Check before building the set, because True and 1 are equal in a set.
    return count_rotation_pairs({_check_number(value) for value in numbers})


# ---------------------------------------------------------------- variant 2
def rotation_groups(numbers: Iterable[int]) -> list[list[int]]:
    """Return the positions of each rotation group with two or more members.

    Positions increase inside a group, and groups are ordered by their first
    position. Raise ValueError for a bad value.
    """
    groups: dict[str, list[int]] = {}
    for position, value in enumerate(numbers):
        key = _least_rotation(str(_check_number(value)))
        groups.setdefault(key, []).append(position)
    # A dict keeps insertion order, so groups are ordered by first position.
    return [positions for positions in groups.values() if len(positions) >= 2]


# ---------------------------------------------------------------- variant 3
def count_rotation_pairs_long(numerals: Iterable[str]) -> int:
    """Return the same count as count_rotation_pairs for decimal strings.

    Raise ValueError for a string that is not a plain decimal number.
    """
    return _count_equal_pairs(
        _least_rotation(_check_numeral(numeral)) for numeral in numerals
    )


# ------------------------------------------------------- follow-ups 2 and 3
def _integer_key(value: int) -> tuple[int, int]:
    """Return (digit count, smallest rotation) with integer arithmetic only.

    The digit count must stay in the key: 1 and 10 both have the smallest
    rotation value 1 once leading zeros are ignored.
    """
    _check_number(value)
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


def count_rotation_pairs_no_text(numbers: Iterable[int]) -> int:
    """Return the same count as count_rotation_pairs without using strings.

    Raise ValueError for a bad value.
    """
    return _count_equal_pairs(_integer_key(value) for value in numbers)


class RotationPairCounter:
    """Keep the number of cyclic pairs up to date while numbers arrive.

    The attribute pairs holds the total for the numbers added so far.
    """

    def __init__(self) -> None:
        self._seen: dict[str, int] = {}
        self.pairs = 0

    def add(self, value: int) -> int:
        """Add one number and return the total number of pairs so far.

        Raise ValueError for a bad value and leave the total unchanged.
        """
        key = _least_rotation(str(_check_number(value)))
        earlier = self._seen.get(key, 0)
        self.pairs += earlier
        self._seen[key] = earlier + 1
        return self.pairs


if __name__ == "__main__":
    print(count_rotation_pairs([1001, 1100, 110, 11]))  # 1
