"""b043: add two signed decimal integers stored as character arrays.

Base problem:  add_signed(a, b)
Variants:      subtract_signed(a, b)        flips one sign and reuses the addition
               add_signed_blocks(a, b, k)   works on blocks of k digits
               sum_signed(numbers)          adds a whole list of numbers

No function turns a long input into one built-in number. The base solution handles
single digits only. In add_signed_blocks, an input of at most k digits fits in one
block, so ask whether that is allowed.

Inside this module a magnitude (a number without its sign) is a list of digits
with the ones digit first and no zeros at the high end. Zero is the empty list.
"""

from typing import Iterable, List, Sequence, Tuple

DIGITS = "0123456789"
# A dict lookup needs a full match. The test `ch in DIGITS` would be a substring
# test, so it would wrongly accept "" and "12" as elements of a character array.
DIGIT_VALUE = {ch: value for value, ch in enumerate(DIGITS)}

Magnitude = List[int]


def parse_signed(chars: Sequence[str]) -> Tuple[bool, Magnitude]:
    """Return (has_minus, magnitude). "-0" gives (True, []), which is still zero.

    Raises ValueError when there is no digit, or when anything other than an
    ASCII digit follows the optional leading minus sign.
    """
    has_minus = len(chars) > 0 and chars[0] == "-"
    first_digit = 1 if has_minus else 0
    if len(chars) == first_digit:
        raise ValueError("the number has no digits")

    magnitude: Magnitude = []
    for index in range(len(chars) - 1, first_digit - 1, -1):
        value = DIGIT_VALUE.get(chars[index])
        if value is None:
            raise ValueError(f"invalid character {chars[index]!r} at index {index}")
        magnitude.append(value)
    drop_high_zeros(magnitude)
    return has_minus, magnitude


def format_signed(negative: bool, magnitude: Magnitude) -> str:
    """Turn a sign and a magnitude back into text. Zero is always "0"."""
    if not magnitude:
        return "0"
    text = "".join(DIGITS[digit] for digit in reversed(magnitude))
    return "-" + text if negative else text


def drop_high_zeros(magnitude: Magnitude) -> None:
    """Remove zeros at the high end, in place."""
    while magnitude and magnitude[-1] == 0:
        magnitude.pop()


def is_smaller(a: Magnitude, b: Magnitude) -> bool:
    """Return True when a < b. Neither list may have high zeros."""
    if len(a) != len(b):
        return len(a) < len(b)
    for i in range(len(a) - 1, -1, -1):  # start at the most significant digit
        if a[i] != b[i]:
            return a[i] < b[i]
    return False


def add_into(total: Magnitude, extra: Magnitude, base: int = 10) -> None:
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


def subtract_magnitudes(big: Magnitude, small: Magnitude, base: int = 10) -> Magnitude:
    """Return big - small. The caller guarantees big >= small."""
    result: Magnitude = []
    borrow = 0
    for i in range(len(big)):
        value = big[i] - borrow - (small[i] if i < len(small) else 0)
        borrow = 1 if value < 0 else 0
        result.append(value + base * borrow)
    drop_high_zeros(result)
    return result


def add_parsed(
    neg_a: bool, a: Magnitude, neg_b: bool, b: Magnitude, base: int = 10
) -> Tuple[bool, Magnitude]:
    """Add two parsed numbers. This function holds the whole sign rule."""
    if neg_a == neg_b:
        total = list(a)
        add_into(total, b, base)
        return neg_a, total
    if is_smaller(a, b):
        neg_a, a, b = neg_b, b, a
    # Now a is the larger magnitude, or the two are equal and the result is zero.
    return neg_a, subtract_magnitudes(a, b, base)


def add_signed(a: Sequence[str], b: Sequence[str]) -> str:
    """Base problem. O(n + m) time and space."""
    neg_a, mag_a = parse_signed(a)
    neg_b, mag_b = parse_signed(b)
    return format_signed(*add_parsed(neg_a, mag_a, neg_b, mag_b))


def subtract_signed(a: Sequence[str], b: Sequence[str]) -> str:
    """Variant 1: a - b, computed as a + (-b)."""
    neg_a, mag_a = parse_signed(a)
    neg_b, mag_b = parse_signed(b)
    return format_signed(*add_parsed(neg_a, mag_a, not neg_b, mag_b))


def add_signed_blocks(a: Sequence[str], b: Sequence[str], block_digits: int = 9) -> str:
    """Variant 2: the same algorithm in base 10**block_digits.

    Blocks of 9 digits keep every column sum below 2**31, and blocks of 18
    keep it below 2**63, so 18 is the largest size allowed here.
    """
    if type(block_digits) is not int or not 1 <= block_digits <= 18:
        raise ValueError("block_digits must be an integer from 1 to 18")

    def pack(digits: Magnitude) -> Magnitude:
        blocks = []
        for start in range(0, len(digits), block_digits):
            block = 0
            for digit in reversed(digits[start:start + block_digits]):
                block = block * 10 + digit
            blocks.append(block)
        return blocks

    neg_a, mag_a = parse_signed(a)
    neg_b, mag_b = parse_signed(b)
    negative, blocks = add_parsed(
        neg_a, pack(mag_a), neg_b, pack(mag_b), 10 ** block_digits
    )
    if not blocks:
        return "0"
    # Only the top block drops its leading zeros. Every other block is padded.
    pieces = [str(blocks[-1])]
    pieces.extend(str(block).zfill(block_digits) for block in reversed(blocks[:-1]))
    return ("-" if negative else "") + "".join(pieces)


def sum_signed(numbers: Iterable[Sequence[str]]) -> str:
    """Variant 3: add many numbers in time linear in the total input length.

    Positive and negative inputs go into two separate totals, and one
    subtraction at the end joins them. An empty list gives "0".
    """
    positive_total: Magnitude = []
    negative_total: Magnitude = []
    for number in numbers:
        negative, magnitude = parse_signed(number)
        add_into(negative_total if negative else positive_total, magnitude)
    return format_signed(*add_parsed(False, positive_total, True, negative_total))
