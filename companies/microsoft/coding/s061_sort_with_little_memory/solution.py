"""s061: Sort distinct integers from 0 to 32000 with very little memory."""

from __future__ import annotations

from typing import Callable, Iterator, Optional

GetNum = Callable[[], Optional[int]]
PutNum = Callable[[int], None]

MAX_VALUE = 32000  # largest value in the input file, included


def _check_int(value: object, what: str, minimum: Optional[int] = None) -> None:
    """Reject anything that is not a plain integer, or that is below minimum."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{what} must be an integer, got {value!r}")
    if minimum is not None and value < minimum:
        raise ValueError(f"{what} must be at least {minimum}, got {value}")


def _read_values(get_num: GetNum, low: int, high: int) -> Iterator[int]:
    """Yield the checked values one at a time until the input ends."""
    while True:
        value = get_num()
        if value is None:  # do not test truthiness here, because 0 is a value
            return
        _check_int(value, "every value")
        if not low <= value <= high:
            raise ValueError(f"value {value} is outside {low} to {high}")
        yield value


def _bytes_for(bits: int) -> int:
    """Return how many bytes hold this many bits."""
    return (bits + 7) // 8


def _mark(seen: bytearray, index: int, value: int) -> None:
    """Set bit number index, and reject a value whose bit is already set."""
    byte, mask = index >> 3, 1 << (index & 7)
    if seen[byte] & mask:
        raise ValueError(f"value {value} appears more than once")
    seen[byte] |= mask


def _write_marked(seen: bytearray, size: int, low: int, put_num: PutNum) -> None:
    """Write low + index for every set bit, in increasing order."""
    for index in range(size):
        if seen[index >> 3] & (1 << (index & 7)):
            put_num(low + index)


def sort_distinct(get_num: GetNum, put_num: PutNum) -> None:
    """Write the integers of the input in increasing order.

    get_num() returns the next integer, or None at the end of the input.
    put_num(x) writes one integer. The values are distinct and lie from 0 to
    MAX_VALUE, with both ends included. Raise ValueError, and write nothing,
    when a value repeats, is out of range or is not an integer.
    """
    sort_range(get_num, put_num, 0, MAX_VALUE)


def sort_range(get_num: GetNum, put_num: PutNum, low: int, high: int) -> None:
    """Write distinct integers from low to high (both included) in increasing order.

    Either end may be negative. Raise ValueError when low or high is not an
    integer or when low is above high. Raise ValueError, and write nothing,
    when a value repeats, is out of range or is not an integer.
    """
    _check_int(low, "low")
    _check_int(high, "high", low)
    size = high - low + 1
    seen = bytearray(_bytes_for(size))  # one bit for each possible value
    for value in _read_values(get_num, low, high):
        _mark(seen, value - low, value)
    _write_marked(seen, size, low, put_num)


def sort_in_passes(
    open_input: Callable[[], GetNum], put_num: PutNum, max_bytes: int
) -> int:
    """Write distinct integers from 0 to MAX_VALUE in increasing order, and
    return the number of passes over the input.

    Each call to open_input() starts a new pass and returns a fresh get_num.
    The storage that remembers values takes at most max_bytes bytes. Raise
    ValueError when max_bytes is not an integer of at least 1, or when a value
    repeats, is out of range or is not an integer.
    """
    _check_int(max_bytes, "max_bytes", 1)
    seen = bytearray(min(max_bytes, _bytes_for(MAX_VALUE + 1)))
    window = 8 * len(seen)  # how many consecutive values one pass covers
    passes = 0
    for start in range(0, MAX_VALUE + 1, window):
        passes += 1
        size = min(window, MAX_VALUE + 1 - start)
        for index in range(len(seen)):  # clear in place, so no second buffer exists
            seen[index] = 0
        # The first pass checks every value before anything is written.
        for value in _read_values(open_input(), 0, MAX_VALUE):
            if start <= value < start + size:
                _mark(seen, value - start, value)
        _write_marked(seen, size, start, put_num)
    return passes


def sort_with_repeats(get_num: GetNum, put_num: PutNum, max_repeats: int) -> None:
    """Write integers from 0 to MAX_VALUE in increasing order, with every copy.

    Each value may appear up to max_repeats times. Raise ValueError when
    max_repeats is not an integer of at least 1. Raise ValueError, and write
    nothing, when a value appears too often, is out of range or is not an
    integer.
    """
    _check_int(max_repeats, "max_repeats", 1)
    width = max_repeats.bit_length()  # bits in one counter
    counters = bytearray(_bytes_for((MAX_VALUE + 1) * width))

    def count_of(value: int) -> int:
        total = 0
        for offset in range(width):
            index = value * width + offset
            if counters[index >> 3] & (1 << (index & 7)):
                total |= 1 << offset
        return total

    for value in _read_values(get_num, 0, MAX_VALUE):
        if count_of(value) == max_repeats:
            raise ValueError(f"value {value} appears more than {max_repeats} times")
        # Add 1 in binary: clear the low ones, then set the first zero.
        index = value * width
        while counters[index >> 3] & (1 << (index & 7)):
            counters[index >> 3] ^= 1 << (index & 7)
            index += 1
        counters[index >> 3] |= 1 << (index & 7)

    for value in range(MAX_VALUE + 1):
        for _ in range(count_of(value)):
            put_num(value)
