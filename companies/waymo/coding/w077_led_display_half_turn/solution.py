"""w077: digit display that reads the same after a half turn."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

# What each printed digit looks like after a half turn. Other digits have no match.
_PRINTED = {0: 0, 1: 1, 6: 9, 8: 8, 9: 6}

# Lit segments of a standard seven-segment display:
#   a top, b upper right, c lower right, d bottom, e lower left, f upper left, g middle
STANDARD_GLYPHS: dict[int, str] = {
    0: "abcdef", 1: "bc", 2: "abdeg", 3: "abcdg", 4: "bcfg",
    5: "acdfg", 6: "acdefg", 7: "abc", 8: "abcdefg", 9: "abcdfg",
}
_TURNED_SEGMENT = dict(zip("abcdefg", "defabcg"))


def _parse(digits: Sequence[int] | str) -> list[int]:
    """Return the digits as integers. Raise ValueError for anything but 0 to 9."""
    result: list[int] = []
    for item in digits:
        if isinstance(item, str):
            # str.isdigit also accepts other scripts, so look for the exact characters.
            if len(item) != 1 or item not in "0123456789":
                raise ValueError(f"expected a digit, got {item!r}")
            item = int(item)
        if isinstance(item, bool) or not isinstance(item, int) or not 0 <= item <= 9:
            raise ValueError(f"expected a digit, got {item!r}")
        result.append(item)
    return result


def turned_digits(glyphs: Mapping[int, str] = STANDARD_GLYPHS) -> dict[int, int]:
    """Return each digit that looks like a digit after a half turn, with that digit.

    glyphs maps a digit to the letters of its lit segments, a to g. Raise
    ValueError for an unknown segment and for two digits that look the same.
    """
    digit_of: dict[frozenset[str], int] = {}
    for digit, segments in glyphs.items():
        if not set(segments) <= set(_TURNED_SEGMENT):
            raise ValueError(f"unknown segment in {segments!r}")
        shape = frozenset(segments)
        if shape in digit_of:
            raise ValueError(f"digits {digit_of[shape]} and {digit} look the same")
        digit_of[shape] = digit
    turned: dict[int, int] = {}
    for shape, digit in digit_of.items():
        other = frozenset(_TURNED_SEGMENT[segment] for segment in shape)
        if other in digit_of:
            turned[digit] = digit_of[other]
    return turned


def _same(digits: Sequence[int] | str, turned: Mapping[int, int]) -> bool:
    numbers = _parse(digits)
    left, right = 0, len(numbers) - 1
    while left <= right:  # the middle digit is compared with itself
        if turned.get(numbers[left]) != numbers[right]:
            return False
        left += 1
        right -= 1
    return True


def reads_same(digits: Sequence[int] | str) -> bool:
    """Return True when the printed digits read the same after a half turn.

    Raise ValueError when an item is not a digit from 0 to 9.
    """
    return _same(digits, _PRINTED)


def reads_same_on_segments(
    digits: Sequence[int] | str, glyphs: Mapping[int, str] = STANDARD_GLYPHS
) -> bool:
    """Variant 1: return True when exactly the same segments are lit after a half turn.

    Raise ValueError when an item is not a digit from 0 to 9 and when glyphs is
    not valid. A digit that glyphs does not hold makes the answer False.
    """
    return _same(digits, turned_digits(glyphs))


def numbers_of_length(n: int) -> list[str]:
    """Variant 2: return all n-digit numbers that read the same, in increasing order.

    Printed digits are used. A number has no leading zero, except for "0".
    Raise ValueError unless n is an integer of at least 1.
    """
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError(f"n must be an integer of at least 1, got {n!r}")
    if n % 2:
        found = [str(d) for d, other in sorted(_PRINTED.items()) if d == other]
    else:
        found = [""]
    for length in range(2 + n % 2, n + 1, 2):
        # Put one matching pair around every shorter string. 0 may not come first.
        found = [
            f"{d}{inner}{other}"
            for d, other in sorted(_PRINTED.items())
            if d != 0 or length < n
            for inner in found
        ]
    return found


def count_up_to(limit: int) -> int:
    """Variant 3: return how many numbers from 0 to limit read the same.

    Raise ValueError unless limit is an integer of at least 0.
    """
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError(f"limit must be an integer of at least 0, got {limit!r}")
    bound = [int(char) for char in str(limit)]
    n = len(bound)
    half = (n + 1) // 2

    def choices(position: int, length: int) -> list[int]:
        """Return the digits allowed at a position in the first half of a number."""
        if length % 2 and position == length // 2:
            return [d for d, other in _PRINTED.items() if d == other]
        return [d for d in _PRINTED if d != 0 or position > 0]

    def ways(first: int, length: int) -> int:
        """Count the ways to fill the first half from position first onward."""
        total = 1
        for position in range(first, (length + 1) // 2):
            total *= len(choices(position, length))
        return total

    total = sum(ways(0, length) for length in range(1, n))
    for position in range(half):
        allowed = choices(position, n)
        smaller = sum(digit < bound[position] for digit in allowed)
        total += smaller * ways(position + 1, n)
        if bound[position] not in allowed:
            return total
    # The first half of limit is allowed, so exactly one candidate shares it.
    first = bound[:half]
    second = [_PRINTED[digit] for digit in reversed(first[: n // 2])]
    return total + (first + second <= bound)
