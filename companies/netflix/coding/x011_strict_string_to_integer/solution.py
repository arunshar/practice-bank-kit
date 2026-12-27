"""x011: strict string to integer parser, plus its variants.

No function here calls int(), float() or any other built-in text parser.
"""

from typing import Iterable, Iterator

INT_BITS = 32


class IntegerRangeError(ValueError):
    """Raised when the text is a number that does not fit the allowed range."""


def parse_int(s: str) -> int:
    """Return the 32-bit signed integer that s spells under the strict rules.

    Raise IntegerRangeError when the value does not fit, and ValueError for any
    other broken rule. The first problem met from left to right decides which
    one. Raise TypeError when s is not a string.
    """
    _require_text(s)
    return _scan(s, INT_BITS, allow_spare_zero=False)


def parse_int_spare_zero(s: str) -> int:
    """Return the same as parse_int, but accept one extra zero in front.

    "012" gives 12 and "-01" gives -1. A digit part that starts with "00" still
    raises ValueError.
    """
    _require_text(s)
    return _scan(s, INT_BITS, allow_spare_zero=True)


def parse_int_bits(s: str, bits: int) -> int:
    """Return the same as parse_int, for a signed integer that is bits wide.

    The allowed range is -2**(bits - 1) to 2**(bits - 1) - 1. Raise ValueError
    when bits is not an integer of at least 1.
    """
    _require_text(s)
    # bool is a subclass of int, so it needs its own check.
    if not isinstance(bits, int) or isinstance(bits, bool) or bits < 1:
        raise ValueError("bits must be an integer of at least 1")
    return _scan(s, bits, allow_spare_zero=False)


def parse_int_chunks(chunks: Iterable[str]) -> int:
    """Return parse_int of the joined chunks, which arrive in order.

    A chunk may be empty. Raise the error for the first problem without asking
    for any later chunk.
    """
    return _scan(_characters(chunks), INT_BITS, allow_spare_zero=False)


def parse_int_lenient(s: str) -> int:
    """Return the integer at the front of s under the lenient public rules.

    Skip leading spaces, accept one optional '+' or '-', then read digits up to
    the first other character. Return 0 when there are no digits. Return the
    nearest 32-bit limit when the value does not fit.
    """
    _require_text(s)
    position = 0
    while position < len(s) and s[position] == " ":
        position += 1

    negative = False
    if position < len(s) and s[position] in "+-":
        negative = s[position] == "-"
        position += 1

    cutoff, last_digit = _limits(INT_BITS, negative)
    total = 0  # Zero or negative at every step, as in _scan.
    while position < len(s):
        digit = _digit_value(s[position])
        if digit < 0:
            break
        if total < cutoff or (total == cutoff and digit > last_digit):
            return -(2 ** (INT_BITS - 1)) if negative else 2 ** (INT_BITS - 1) - 1
        total = total * 10 - digit
        position += 1
    return total if negative else -total


# ---------------------------------------------------------------- helpers


def _require_text(s: str) -> None:
    if not isinstance(s, str):
        raise TypeError("the input must be a string")


def _characters(chunks: Iterable[str]) -> Iterator[str]:
    """Yield the characters one at a time, pulling a chunk only when needed."""
    for chunk in chunks:
        _require_text(chunk)
        yield from chunk


def _digit_value(ch: str) -> int:
    """Return 0 to 9 for an ASCII digit, and -1 for every other character."""
    value = ord(ch) - ord("0")
    return value if 0 <= value <= 9 else -1


def _limits(bits: int, negative: bool) -> tuple[int, int]:
    """Split the largest legal magnitude into (-(all but last digit), last digit).

    For 32 bits this is (-214748364, 8) for negatives and (-214748364, 7)
    otherwise. In a fixed-width language, write these two pairs as constants.
    """
    magnitude = 2 ** (bits - 1) if negative else 2 ** (bits - 1) - 1
    return -(magnitude // 10), magnitude % 10


def _scan(chars: Iterable[str], bits: int, allow_spare_zero: bool) -> int:
    """Check and convert in one pass, and raise at the first problem."""
    negative = False
    cutoff, last_digit = _limits(bits, negative)
    total = 0  # Zero or negative at every step, so the lowest value fits.
    digit_count = 0

    for position, ch in enumerate(chars):
        if position == 0 and ch == "-":
            negative = True
            cutoff, last_digit = _limits(bits, negative)
            continue

        digit = _digit_value(ch)
        if digit < 0:
            raise ValueError(f"unexpected character at index {position}")

        # total is 0 after exactly one digit only when that digit was '0'.
        if digit_count == 1 and total == 0 and (digit == 0 or not allow_spare_zero):
            raise ValueError("too many leading zeros")

        # Test before the update, so total never leaves the range.
        if total < cutoff or (total == cutoff and digit > last_digit):
            raise IntegerRangeError(f"the value does not fit in {bits} bits")
        total = total * 10 - digit
        digit_count += 1

    if digit_count == 0:
        raise ValueError("there is no digit")
    return total if negative else -total
