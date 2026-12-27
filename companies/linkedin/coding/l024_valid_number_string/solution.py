"""Solutions for l024: validate a numeric string."""

from typing import Iterable

# str.isdigit() also accepts characters such as "²" and "٣", so the code
# compares against the ten ASCII digits.
_DIGITS = frozenset("0123456789")


def _require_text(value: object) -> None:
    if not isinstance(value, str):
        raise ValueError(f"expected a string, got {type(value).__name__}")


def _skip_digits(text: str, start: int) -> int:
    """Return the first index at or after start that does not hold a digit."""
    i = start
    while i < len(text) and text[i] in _DIGITS:
        i += 1
    return i


def is_number(to_test: str) -> bool:
    """Return True if the whole string is a plain decimal number.

    The form is an optional minus sign and at least one digit, optionally
    followed by a decimal point and at least one more digit.
    Raise ValueError if the argument is not a string.
    """
    _require_text(to_test)
    whole_start = 1 if to_test[:1] == "-" else 0
    whole_end = _skip_digits(to_test, whole_start)
    if whole_end == whole_start:
        return False  # No digit before the point, or no digit at all.
    if whole_end == len(to_test):
        return True  # An integer.
    if to_test[whole_end] != ".":
        return False

    fraction_start = whole_end + 1
    fraction_end = _skip_digits(to_test, fraction_start)
    # There must be a fraction digit, and nothing may follow the digits.
    return fraction_end > fraction_start and fraction_end == len(to_test)


def is_number_relaxed(to_test: str) -> bool:
    """Return True if the whole string fits the relaxed grammar.

    A leading plus or minus sign is allowed. A decimal point needs a digit on
    at least one side. An exponent may follow: "e" or "E", an optional sign,
    and at least one digit.
    Raise ValueError if the argument is not a string.
    """
    _require_text(to_test)
    n = len(to_test)

    i = 1 if to_test[:1] in ("+", "-") else 0
    end = _skip_digits(to_test, i)
    digit_count = end - i
    i = end
    if i < n and to_test[i] == ".":
        end = _skip_digits(to_test, i + 1)
        digit_count += end - (i + 1)
        i = end
    if digit_count == 0:
        return False

    if i < n and to_test[i] in ("e", "E"):
        i += 1
        if i < n and to_test[i] in ("+", "-"):
            i += 1
        end = _skip_digits(to_test, i)
        if end == i:
            return False  # The exponent has no digit.
        i = end
    return i == n


# The states of the chunked version. Each one says what has been read so far.
_START, _SIGN, _WHOLE, _POINT, _FRACTION = range(5)


def is_number_in_chunks(chunks: Iterable[str]) -> bool:
    """Return is_number of the joined chunks without joining them.

    The function may stop reading once the answer must be False.
    Raise ValueError if a chunk that it reads is not a string.
    """
    state = _START
    for chunk in chunks:
        _require_text(chunk)
        for char in chunk:
            if char in _DIGITS:
                # Digits after the point stay in the fraction.
                state = _FRACTION if state in (_POINT, _FRACTION) else _WHOLE
            elif char == "-" and state == _START:
                state = _SIGN
            elif char == "." and state == _WHOLE:
                state = _POINT
            else:
                return False
    return state in (_WHOLE, _FRACTION)
