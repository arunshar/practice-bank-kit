"""f066: Reverse a string in place, with three variants."""

import codecs
from typing import List, MutableSequence

# Size in bytes of each piece that the UTF-8 check decodes. It is a fixed
# number, so the check uses the same memory for every input length.
_CHECK_BLOCK = 1024


def _require_list(chars: List[str]) -> None:
    """Raise TypeError if chars is a str, which cannot change in place."""
    if isinstance(chars, str):
        raise TypeError("a str cannot change in place, so pass a list")


def _swap_inward(items: MutableSequence, left: int, right: int) -> None:
    """Reverse items[left..right], where both ends are included."""
    # Invariant: every position outside [left, right] already holds its final
    # item, and every position inside still holds its original item.
    while left < right:
        items[left], items[right] = items[right], items[left]
        left += 1
        right -= 1


def reverse_string(chars: List[str]) -> None:
    """Change chars so that its characters are in the opposite order.

    Return None. Raise TypeError if chars is a str.
    """
    _require_list(chars)
    _swap_inward(chars, 0, len(chars) - 1)


def reverse_range(chars: List[str], start: int, stop: int) -> None:
    """Reverse only the positions start, start + 1, ..., stop - 1 of chars.

    Return None. Raise ValueError unless 0 <= start <= stop <= len(chars), and
    TypeError if chars is a str.
    """
    _require_list(chars)
    if not 0 <= start <= stop <= len(chars):
        raise ValueError("need 0 <= start <= stop <= len(chars)")
    _swap_inward(chars, start, stop - 1)


def rotate_left(chars: List[str], k: int) -> None:
    """Move the first k characters of chars to its end, in the same order.

    A k larger than the length wraps around. Return None. Raise ValueError if
    k is negative, and TypeError if chars is a str.
    """
    _require_list(chars)
    if k < 0:
        raise ValueError("k must not be negative")
    n = len(chars)
    if n == 0:
        return
    k %= n
    # Write the list as A + B with len(A) == k. Reversing each part and then
    # the whole gives reverse(reverse(A) + reverse(B)) == B + A.
    _swap_inward(chars, 0, k - 1)
    _swap_inward(chars, k, n - 1)
    _swap_inward(chars, 0, n - 1)


def _check_utf8(data: bytearray) -> None:
    """Raise ValueError if data is not valid UTF-8, without changing data."""
    decoder = codecs.getincrementaldecoder("utf-8")("strict")
    for begin in range(0, len(data), _CHECK_BLOCK):
        # UnicodeDecodeError is a subclass of ValueError.
        decoder.decode(data[begin:begin + _CHECK_BLOCK])
    decoder.decode(b"", True)  # This rejects a character that is cut off.


def reverse_utf8(data: bytearray) -> None:
    """Reverse the order of the code points in the UTF-8 text in data.

    The result is valid UTF-8. Return None. Raise ValueError and leave data
    unchanged if data is not valid UTF-8. Raise TypeError if data is not a
    bytearray.
    """
    if not isinstance(data, bytearray):
        raise TypeError("data must be a bytearray, because it changes in place")
    _check_utf8(data)
    n = len(data)
    # After this step the characters are in the right order, but the bytes of
    # each one are backwards: continuation bytes first, then the lead byte.
    _swap_inward(data, 0, n - 1)
    begin = 0
    for i in range(n):
        is_continuation = data[i] & 0b1100_0000 == 0b1000_0000
        if not is_continuation:
            # Position i holds the lead byte, so the character ends here.
            _swap_inward(data, begin, i)
            begin = i + 1
