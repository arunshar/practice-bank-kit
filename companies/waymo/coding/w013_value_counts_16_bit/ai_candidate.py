"""Count 16-bit values with a direct-address table, plus prefix and 32-bit variants.

Every 16-bit value has its own slot in a table of 65536 counts, so no hashing is
needed and an ascending scan of the table gives the output order. The 32-bit variant
uses a radix sort with two passes of 16 bits and then measures runs of equal values.
"""

from typing import List, Sequence, Tuple

VALUE_LIMIT = 65536
VALUE_LIMIT_32_BIT = 4294967296

_ASCII_DIGITS = "0123456789"

# One table serves every call, which avoids allocating 65536 slots each time.
_COUNTS = [0] * VALUE_LIMIT


def _check_value(value: int, limit: int) -> None:
    """Raise ValueError unless value is a plain int in [0, limit)."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"not an integer: {value!r}")
    if not 0 <= value < limit:
        raise ValueError(f"value out of range: {value}")


def count_values(values: Sequence[int]) -> List[Tuple[int, int]]:
    """Return (value, count) for each value that occurs, in ascending order of value.

    Raise ValueError if an item is not an int from 0 to 65535.
    """
    return count_values_prefix(values, len(values))


def count_values_prefix(buffer: Sequence[int], length: int) -> List[Tuple[int, int]]:
    """Return the (value, count) pairs of the first `length` items of `buffer`.

    Raise ValueError if `length` is negative or larger than the buffer, or if a
    counted item is not an int from 0 to 65535. Later items are ignored.
    """
    if not isinstance(length, int) or isinstance(length, bool):
        raise ValueError(f"length is not an integer: {length!r}")
    if not 0 <= length <= len(buffer):
        raise ValueError(f"length out of range: {length}")

    for index in range(length):
        value = buffer[index]
        _check_value(value, VALUE_LIMIT)
        _COUNTS[value] += 1

    pairs: List[Tuple[int, int]] = []
    for value, count in enumerate(_COUNTS):
        if count:
            pairs.append((value, count))
            _COUNTS[value] = 0
    return pairs


def _counting_sort_by_half(values: Sequence[int], shift: int) -> List[int]:
    """Counting sort of values by the 16-bit half that starts at bit `shift`."""
    mask = VALUE_LIMIT - 1
    slot_end = [0] * VALUE_LIMIT
    for value in values:
        slot_end[(value >> shift) & mask] += 1

    # Prefix sums give the end position of each key's block in the output.
    for key in range(1, VALUE_LIMIT):
        slot_end[key] += slot_end[key - 1]

    result = [0] * len(values)
    for value in values:
        key = (value >> shift) & mask
        slot_end[key] -= 1
        result[slot_end[key]] = value
    return result


def count_values_32_bit(values: Sequence[int]) -> List[Tuple[int, int]]:
    """Return (value, count) for each value that occurs, in ascending order of value.

    Raise ValueError if an item is not an int from 0 to 4294967295.
    """
    for value in values:
        _check_value(value, VALUE_LIMIT_32_BIT)

    ordered = _counting_sort_by_half(values, 0)
    ordered = _counting_sort_by_half(ordered, 16)

    pairs: List[Tuple[int, int]] = []
    run_start = 0
    for index in range(1, len(ordered) + 1):
        if index == len(ordered) or ordered[index] != ordered[run_start]:
            pairs.append((ordered[run_start], index - run_start))
            run_start = index
    return pairs


def _parse_number(token: str) -> int:
    """Read a run of ASCII digits as an int."""
    if any(character not in _ASCII_DIGITS for character in token):
        raise ValueError(f"not a number: {token!r}")
    return int(token)


def render_input(text: str) -> str:
    """Return the output text for an input text that holds n and then n values.

    Each output line is "value count", and the lines are joined by newlines. Raise
    ValueError if the text is malformed or if a value is out of range.
    """
    tokens = text.split()
    if not tokens:
        raise ValueError("the input has no n")
    n = _parse_number(tokens[0])
    if n == 0:
        return ""

    values = [_parse_number(token) for token in tokens[1:]]
    if len(values) != n:
        raise ValueError(f"expected {n} values, found {len(values)}")
    return "\n".join(f"{value} {count}" for value, count in count_values(values))


if __name__ == "__main__":
    print(render_input("8\n5 1 5 65535 1 0 5 65535\n"))
