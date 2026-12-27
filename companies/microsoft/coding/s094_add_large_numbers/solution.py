"""s094: add two large decimal numbers given as strings.

Base problem:  add_large(a, b)
Variants:      add_signed(a, b)
               subtract_signed(a, b)
               add_signed_blocks(a, b, block_digits)
               sum_signed(numbers)
"""

from typing import Iterable, List, Tuple

_DIGITS = "0123456789"
_DIGIT_VALUE = {ch: value for value, ch in enumerate(_DIGITS)}


# ---------------------------------------------------------------- base problem

def add_large(a: str, b: str) -> str:
    """Return the sum of two non-negative decimal integers as a decimal string.

    The result has no extra leading zeros, and zero is "0". Raise ValueError
    when an argument is not a string, is empty, or holds any character other
    than the ten ASCII digits.
    """
    _check_digits(a)
    _check_digits(b)
    i, j = len(a) - 1, len(b) - 1
    carry = 0
    columns: List[str] = []  # ones digit first
    while i >= 0 or j >= 0 or carry:
        total = carry
        if i >= 0:
            total += _DIGIT_VALUE[a[i]]
            i -= 1
        if j >= 0:
            total += _DIGIT_VALUE[b[j]]
            j -= 1
        carry, digit = divmod(total, 10)
        columns.append(_DIGITS[digit])
    # Extra zeros in the inputs end up on the left after the reversal.
    return "".join(reversed(columns)).lstrip("0") or "0"


def _check_digits(text: str) -> None:
    """Raise ValueError unless text is a non-empty string of ASCII digits."""
    if not isinstance(text, str):
        raise ValueError("the number must be a string")
    if not text:
        raise ValueError("the number has no digits")
    for index, ch in enumerate(text):
        if ch not in _DIGIT_VALUE:
            raise ValueError(f"invalid character {ch!r} at index {index}")


# -------------------------------------------------------------------- variants
#
# The variants share the helpers below. A magnitude is a number without its
# sign, stored as a list of digits with the ones digit first and no zeros at the
# high end. Zero is the empty list.

_Magnitude = List[int]


def add_signed(a: str, b: str) -> str:
    """Return a + b, where each input may start with one "-".

    The result is never "-0" and has no extra leading zeros. Raise ValueError
    for an input that is not an optional "-" followed by ASCII digits.
    """
    neg_a, mag_a = _parse_signed(a)
    neg_b, mag_b = _parse_signed(b)
    return _format_signed(*_add_parsed(neg_a, mag_a, neg_b, mag_b))


def subtract_signed(a: str, b: str) -> str:
    """Return a - b under the same input and output rules as add_signed."""
    neg_a, mag_a = _parse_signed(a)
    neg_b, mag_b = _parse_signed(b)
    return _format_signed(*_add_parsed(neg_a, mag_a, not neg_b, mag_b))


def add_signed_blocks(a: str, b: str, block_digits: int = 9) -> str:
    """Return a + b, handling block_digits decimal digits per step.

    The rules are those of add_signed. Raise ValueError as well when
    block_digits is not an integer from 1 to 18.
    """
    # Blocks of 9 digits keep each column sum below 2**31, and blocks of 18
    # keep it below 2**63.
    if type(block_digits) is not int or not 1 <= block_digits <= 18:
        raise ValueError("block_digits must be an integer from 1 to 18")

    def pack(digits: _Magnitude) -> _Magnitude:
        blocks = []
        for start in range(0, len(digits), block_digits):
            block = 0
            for digit in reversed(digits[start:start + block_digits]):
                block = block * 10 + digit
            blocks.append(block)
        return blocks

    neg_a, mag_a = _parse_signed(a)
    neg_b, mag_b = _parse_signed(b)
    negative, blocks = _add_parsed(
        neg_a, pack(mag_a), neg_b, pack(mag_b), 10 ** block_digits
    )
    if not blocks:
        return "0"
    # Only the top block drops its leading zeros. Every other block is padded.
    pieces = [str(blocks[-1])]
    pieces.extend(str(block).zfill(block_digits) for block in reversed(blocks[:-1]))
    return ("-" if negative else "") + "".join(pieces)


def sum_signed(numbers: Iterable[str]) -> str:
    """Return the sum of all the numbers, or "0" when there are none.

    Each number follows the input rules of add_signed.
    """
    # Two totals, one per sign, are joined by a single subtraction at the end.
    positive_total: _Magnitude = []
    negative_total: _Magnitude = []
    for number in numbers:
        negative, magnitude = _parse_signed(number)
        _add_into(negative_total if negative else positive_total, magnitude)
    return _format_signed(*_add_parsed(False, positive_total, True, negative_total))


def _parse_signed(text: str) -> Tuple[bool, _Magnitude]:
    """Return (has_minus, magnitude). "-0" gives (True, []), which is still zero."""
    has_minus = isinstance(text, str) and text.startswith("-")
    digits = text[1:] if has_minus else text
    _check_digits(digits)
    magnitude = [_DIGIT_VALUE[ch] for ch in reversed(digits)]
    _drop_high_zeros(magnitude)
    return has_minus, magnitude


def _format_signed(negative: bool, magnitude: _Magnitude) -> str:
    """Turn a sign and a magnitude back into text. Zero never gets a sign."""
    if not magnitude:
        return "0"
    text = "".join(_DIGITS[digit] for digit in reversed(magnitude))
    return "-" + text if negative else text


def _drop_high_zeros(magnitude: _Magnitude) -> None:
    """Remove zeros at the high end, in place."""
    while magnitude and magnitude[-1] == 0:
        magnitude.pop()


def _is_smaller(a: _Magnitude, b: _Magnitude) -> bool:
    """Return True when a < b. Neither list may have high zeros."""
    if len(a) != len(b):
        return len(a) < len(b)
    for i in range(len(a) - 1, -1, -1):  # start at the most significant digit
        if a[i] != b[i]:
            return a[i] < b[i]
    return False


def _add_into(total: _Magnitude, extra: _Magnitude, base: int = 10) -> None:
    """Do total += extra in place, one column at a time."""
    carry = 0
    i = 0
    while i < len(extra) or carry:
        if i == len(total):
            total.append(0)
        value = total[i] + carry + (extra[i] if i < len(extra) else 0)
        carry = 1 if value >= base else 0
        total[i] = value - base * carry
        i += 1


def _subtract_magnitudes(
    big: _Magnitude, small: _Magnitude, base: int = 10
) -> _Magnitude:
    """Return big - small. The caller guarantees big >= small."""
    result: _Magnitude = []
    borrow = 0
    for i in range(len(big)):
        value = big[i] - borrow - (small[i] if i < len(small) else 0)
        borrow = 1 if value < 0 else 0
        result.append(value + base * borrow)
    _drop_high_zeros(result)
    return result


def _add_parsed(
    neg_a: bool, a: _Magnitude, neg_b: bool, b: _Magnitude, base: int = 10
) -> Tuple[bool, _Magnitude]:
    """Add two parsed numbers. This function holds the whole sign rule."""
    if neg_a == neg_b:
        total = list(a)
        _add_into(total, b, base)
        return neg_a, total
    if _is_smaller(a, b):
        neg_a, a, b = neg_b, b, a
    # Now a is the larger magnitude, or the two are equal and the result is zero.
    return neg_a, _subtract_magnitudes(a, b, base)
