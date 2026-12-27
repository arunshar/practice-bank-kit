"""Round decimal numbers that are held in strings, with no floating point."""

from __future__ import annotations

HALF_EVEN = "half_even"
HALF_UP = "half_up"

# The most digits that a result may hold. A larger result raises ValueError.
MAX_DIGITS = 1_000_000

_ASCII_DIGITS = frozenset("0123456789")
_MAX_EXPONENT_CHARS = 18  # keeps the exponent a small, ordinary integer


def round_string(s: str, mode: str = HALF_EVEN) -> str:
    """Return the integer nearest to the number written in `s`, as a string.

    `mode` settles ties. HALF_EVEN picks the even neighbor, and HALF_UP picks
    the neighbor farther from zero. Raise ValueError for a string that is not
    a decimal number, for an unknown mode, and for a result with more than
    MAX_DIGITS digits.
    """
    _check_mode(mode)
    negative, digits, exponent = _parse(s)
    return _round_to_place(negative, digits, exponent, 0, mode)


def round_to(s: str, p: str, mode: str = HALF_EVEN) -> str:
    """Return the multiple of `p` nearest to the number in `s`, as a string.

    `p` is a positive power of ten, such as "100", "1" or "0.1". When `p` is
    below 1, the result shows exactly as many decimals as `p` needs. Ties and
    errors follow `round_string`, and any other `p` raises ValueError.
    """
    _check_mode(mode)
    negative, digits, exponent = _parse(s)
    return _round_to_place(negative, digits, exponent, _power_of_ten(p), mode)


def round_last_digit(s: str, mode: str = HALF_EVEN) -> str:
    """Return `s` rounded so that its last written digit is rounded away.

    `s` is a non-negative decimal without a sign or an exponent. "1.26" gives
    "1.3", "1.6" gives "2" and "127" gives "130". Ties and errors follow
    `round_string`, and a sign or an exponent raises ValueError.
    """
    _check_mode(mode)
    _, digits, exponent = _parse(s)
    if any(ch in "+-eE" for ch in s):
        raise ValueError("a sign or an exponent is not allowed here")
    # `exponent` is the place of the last digit, so the next place is one up.
    return _round_to_place(False, digits, exponent, exponent + 1, mode)


def _check_mode(mode: str) -> None:
    if mode not in (HALF_EVEN, HALF_UP):
        raise ValueError(f"unknown rounding mode: {mode!r}")


def _digit_run(s: str, start: int) -> int:
    """Return the index just past the run of ASCII digits that starts at `start`."""
    i = start
    while i < len(s) and s[i] in _ASCII_DIGITS:
        i += 1
    return i


def _parse(s: str) -> tuple[bool, str, int]:
    """Read `s` as (negative, digits, exponent), worth digits * 10**exponent.

    The digits carry no leading zeros, so the number zero has no digits at all.
    """
    if not isinstance(s, str):
        raise ValueError("the number must be a string")
    i = 1 if s[:1] in ("+", "-") else 0
    negative = s[:1] == "-"

    end = _digit_run(s, i)
    whole, i = s[i:end], end
    fraction = ""
    if i < len(s) and s[i] == ".":
        end = _digit_run(s, i + 1)
        fraction, i = s[i + 1:end], end
    if not whole and not fraction:
        raise ValueError(f"no digits in {s[:40]!r}")

    shift = 0
    if i < len(s) and s[i] in "eE":
        i += 1
        shift_negative = s[i:i + 1] == "-"
        if s[i:i + 1] in ("+", "-"):
            i += 1
        end = _digit_run(s, i)
        if end == i:
            raise ValueError("the exponent has no digits")
        text = s[i:end].lstrip("0") or "0"
        if len(text) > _MAX_EXPONENT_CHARS:
            raise ValueError("the exponent is too long")
        shift = -int(text) if shift_negative else int(text)
        i = end
    if i != len(s):
        raise ValueError(f"unexpected character at position {i}")

    return negative, (whole + fraction).lstrip("0"), shift - len(fraction)


def _power_of_ten(p: str) -> int:
    """Return k when `p` is worth 10**k, and raise ValueError otherwise."""
    negative, digits, exponent = _parse(p)
    if negative or digits.rstrip("0") != "1":
        raise ValueError("the precision must be a positive power of ten")
    return exponent + len(digits) - 1


def _increment(digits: str) -> str:
    """Add 1 to a non-negative integer held as digits. "" counts as zero."""
    out = list(digits)
    i = len(out) - 1
    while i >= 0 and out[i] == "9":
        out[i] = "0"
        i -= 1
    if i < 0:
        return "1" + "".join(out)  # the carry ran off the front
    out[i] = str(int(out[i]) + 1)
    return "".join(out)


def _rounds_away(kept: str, dropped: str, mode: str) -> bool:
    """Say whether the kept digits must grow by 1. `dropped` starts right after them."""
    if not dropped or dropped[0] < "5":
        return False
    if dropped[0] > "5" or dropped[1:].strip("0"):
        return True
    # This is an exact tie. An empty `kept` is zero, which is even.
    return mode == HALF_UP or (kept != "" and kept[-1] in "13579")


def _round_to_place(negative: bool, digits: str, exponent: int,
                    place: int, mode: str) -> str:
    """Round digits * 10**exponent to a multiple of 10**place and format it."""
    cut = len(digits) + exponent - place  # how many leading digits survive
    if not digits or cut < 0:
        kept = ""  # the value is below a tenth of one unit, so it rounds to 0
    else:
        if cut > MAX_DIGITS:
            raise ValueError("the result has too many digits")
        kept = digits[:cut].ljust(cut, "0")
        if _rounds_away(kept, digits[cut:], mode):
            kept = _increment(kept)

    decimals = max(0, -place)
    zeros = max(0, place) if kept else 0
    if max(len(kept) + zeros, decimals + 1) > MAX_DIGITS:
        raise ValueError("the result has too many digits")
    body = (kept + "0" * zeros).rjust(decimals + 1, "0")
    if decimals:
        body = body[:-decimals] + "." + body[-decimals:]
    # A result of zero never shows a minus sign.
    return "-" + body if negative and kept else body
