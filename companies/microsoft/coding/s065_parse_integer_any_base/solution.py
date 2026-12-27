"""Reference solution for s065: parse a string to a 32-bit integer in any base."""
from __future__ import annotations

from typing import Iterable, Iterator

INT_MIN = -(2**31)
INT_MAX = 2**31 - 1

_WHITESPACE = " \t\n\r\f\v"
_NOT_A_DIGIT = 36  # larger than every digit, so it is invalid in every base


def _check_base(base: int) -> None:
    # bool is a subclass of int, so reject it by name.
    if isinstance(base, bool) or not isinstance(base, int) or not 2 <= base <= 36:
        raise ValueError(f"base must be an integer from 2 to 36, got {base!r}")


def _check_text(text: str) -> None:
    if not isinstance(text, str):
        raise ValueError(f"expected a str, got {type(text).__name__}")


def _digit_value(character: str) -> int:
    """Return 0 to 35 for an ASCII digit or letter, else _NOT_A_DIGIT."""
    # Range checks avoid str.isdigit and str.lower, which accept other scripts.
    if "0" <= character <= "9":
        return ord(character) - ord("0")
    if "a" <= character <= "z":
        return ord(character) - ord("a") + 10
    if "A" <= character <= "Z":
        return ord(character) - ord("A") + 10
    return _NOT_A_DIGIT


def _parse(characters: Iterator[str], base: int) -> int:
    """Parse from an iterator, reading no further than the answer needs."""
    current = next(characters, None)
    while current is not None and current in _WHITESPACE:
        current = next(characters, None)

    negative = current == "-"
    if current == "-" or current == "+":
        current = next(characters, None)

    # The negative side holds one more value, so the limit depends on the sign.
    limit = -INT_MIN if negative else INT_MAX
    magnitude = 0
    while current is not None:
        digit = _digit_value(current)
        if digit >= base:
            break
        # Same as magnitude * base + digit > limit, but nothing exceeds limit.
        if magnitude > (limit - digit) // base:
            return INT_MIN if negative else INT_MAX
        magnitude = magnitude * base + digit
        if magnitude == limit:
            break  # any further digit would clamp to this same number
        current = next(characters, None)
    return -magnitude if negative else magnitude


def parse_int(text: str, base: int) -> int:
    """Return the signed integer written in `base` at the front of text.

    Leading whitespace is skipped, one sign is allowed, and reading stops at the
    first character that is not a digit in this base. Return 0 when there are no
    digits. Return INT_MIN or INT_MAX when the number is outside that range.
    Raise ValueError when text is not a str or base is not an int from 2 to 36.
    """
    _check_text(text)
    _check_base(base)
    return _parse(iter(text), base)


def parse_int_strict(text: str, base: int) -> int:
    """Return the integer when the whole text is one number in `base`.

    Whitespace is allowed on both sides, and one sign is allowed. Raise
    ValueError for any other text and for a bad base. Raise OverflowError when
    the text is a valid number outside INT_MIN to INT_MAX.
    """
    _check_text(text)
    _check_base(base)
    body = text.strip(_WHITESPACE)
    negative = body.startswith("-")
    digits = body[1:] if body.startswith(("+", "-")) else body
    # Check the whole shape first, so malformed text never reports overflow.
    if not digits or any(_digit_value(character) >= base for character in digits):
        raise ValueError(f"not a base {base} integer")

    limit = -INT_MIN if negative else INT_MAX
    magnitude = 0
    for character in digits:
        digit = _digit_value(character)
        if magnitude > (limit - digit) // base:
            raise OverflowError("number does not fit in a signed 32-bit integer")
        magnitude = magnitude * base + digit
    return -magnitude if negative else magnitude


def parse_int_chunks(chunks: Iterable[str], base: int) -> int:
    """Return what parse_int returns for the joined chunks.

    No further chunk is requested once the answer cannot change. Raise
    ValueError for a bad base or for a requested chunk that is not a str.
    """
    _check_base(base)

    def characters() -> Iterator[str]:
        for chunk in chunks:
            _check_text(chunk)
            yield from chunk

    return _parse(characters(), base)
