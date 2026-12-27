"""Decide whether text spells a number, and read its exact value."""

from typing import Dict, Iterable, Optional, Tuple

# The scan is always in one of these states. Each name says what was just read.
_START = 0        # nothing yet
_SIGN = 1         # the leading sign
_INTEGER = 2      # mantissa digits, no point yet
_BARE_POINT = 3   # a point with no digit before it
_FRACTION = 4     # a point, with at least one mantissa digit on some side
_EXP_MARK = 5     # the letter e or E
_EXP_SIGN = 6     # the sign of the exponent
_EXP_DIGITS = 7   # digits of the exponent

# A missing entry means that the text can no longer become a number.
_NEXT_STATE: Dict[int, Dict[str, int]] = {
    _START: {"sign": _SIGN, "digit": _INTEGER, "point": _BARE_POINT},
    _SIGN: {"digit": _INTEGER, "point": _BARE_POINT},
    _INTEGER: {"digit": _INTEGER, "point": _FRACTION, "exp": _EXP_MARK},
    _BARE_POINT: {"digit": _FRACTION},
    _FRACTION: {"digit": _FRACTION, "exp": _EXP_MARK},
    _EXP_MARK: {"sign": _EXP_SIGN, "digit": _EXP_DIGITS},
    _EXP_SIGN: {"digit": _EXP_DIGITS},
    _EXP_DIGITS: {"digit": _EXP_DIGITS},
}

# The text may end only in these states.
_ACCEPTING = frozenset({_INTEGER, _FRACTION, _EXP_DIGITS})

# Listing the ten ASCII digits avoids str.isdigit, which accepts other scripts.
_CHAR_KIND: Dict[str, str] = {
    **{digit: "digit" for digit in "0123456789"},
    "+": "sign",
    "-": "sign",
    ".": "point",
    "e": "exp",
    "E": "exp",
}

# Python can refuse int(text) for long text. The cap is never set below 640
# digits, so blocks of 500 digits are safe under every setting.
_BLOCK = 500


def is_valid_number(s: str) -> bool:
    """Return True if the whole string spells one number, else False."""
    return is_valid_number_chunks((s,))


def is_valid_padded_number(s: str) -> bool:
    """Return True if s is one number with optional spaces around it.

    Only the space character counts as padding. Spaces inside the number, and
    a string with nothing but spaces, give False.
    """
    # strip() without an argument would also remove tabs and newlines.
    return is_valid_number(s.strip(" "))


def parse_number(s: str) -> Optional[Tuple[int, int]]:
    """Return (coefficient, power) for a valid number, or None.

    The exact value is coefficient * 10 ** power. The coefficient holds every
    mantissa digit and the sign, and the pair is not reduced.
    """
    if not is_valid_number(s):
        return None
    # The text is valid from here on, so plain splitting is safe.
    mantissa, _, exponent = s.replace("E", "e").partition("e")
    whole, _, fraction = mantissa.lstrip("+-").partition(".")
    coefficient = _digits_to_int(whole + fraction)
    if mantissa.startswith("-"):
        coefficient = -coefficient
    power = _digits_to_int(exponent.lstrip("+-"))
    if exponent.startswith("-"):
        power = -power
    # Each fraction digit moved into the coefficient costs one power of ten.
    return coefficient, power - len(fraction)


def is_valid_number_chunks(chunks: Iterable[str]) -> bool:
    """Return True if the chunks, joined in order, spell one number.

    Chunks may be empty, and a border may fall anywhere. No further chunk is
    requested after a character that makes the text invalid.
    """
    state = _START
    for chunk in chunks:
        for char in chunk:
            kind = _CHAR_KIND.get(char)
            if kind is None:
                return False
            following = _NEXT_STATE[state].get(kind)
            if following is None:
                return False
            state = following
    return state in _ACCEPTING


def _digits_to_int(digits: str) -> int:
    """Return the integer spelled by ASCII digits, or 0 for an empty string."""
    value = 0
    for start in range(0, len(digits), _BLOCK):
        block = digits[start:start + _BLOCK]
        value = value * 10 ** len(block) + int(block)
    return value
