"""w013: Count 16-bit values without a hash table."""

from typing import List, Sequence, Tuple

VALUE_LIMIT = 65536  # Valid values are 0 to VALUE_LIMIT - 1.
VALUE_LIMIT_32_BIT = 4294967296  # The same limit for the 32-bit variant.

_ASCII_DIGITS = "0123456789"


def _check_value(value: int, limit: int) -> None:
    """Raise ValueError unless value is a plain int in [0, limit)."""
    # A negative value would silently index from the end of a Python list.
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

    The pairs are in ascending order of value. Raise ValueError if `length` is
    negative or larger than the buffer, or if a counted item is not an int from
    0 to 65535. Items after the first `length` are ignored.
    """
    if not isinstance(length, int) or isinstance(length, bool):
        raise ValueError(f"length is not an integer: {length!r}")
    if not 0 <= length <= len(buffer):
        raise ValueError(f"length out of range: {length}")

    # counts[v] holds the number of times that v has been seen so far.
    counts = [0] * VALUE_LIMIT
    for index in range(length):
        value = buffer[index]
        _check_value(value, VALUE_LIMIT)
        counts[value] += 1

    # The index is the value, so this scan is already in ascending order.
    return [(value, count) for value, count in enumerate(counts) if count]


def _stable_sort_by_half(values: Sequence[int], shift: int) -> List[int]:
    """Sort values by the 16 bits that start at bit `shift`, keeping ties in order."""
    mask = VALUE_LIMIT - 1
    next_slot = [0] * VALUE_LIMIT
    for value in values:
        next_slot[(value >> shift) & mask] += 1

    # Turn each count into the first output position for that 16-bit key.
    start = 0
    for key, count in enumerate(next_slot):
        next_slot[key] = start
        start += count

    result = [0] * len(values)
    for value in values:
        key = (value >> shift) & mask
        result[next_slot[key]] = value
        next_slot[key] += 1
    return result


def count_values_32_bit(values: Sequence[int]) -> List[Tuple[int, int]]:
    """Return (value, count) for each value that occurs, in ascending order of value.

    Raise ValueError if an item is not an int from 0 to 4294967295.
    """
    for value in values:
        _check_value(value, VALUE_LIMIT_32_BIT)

    # The second pass is stable, so it keeps the order of the low halves.
    ordered = _stable_sort_by_half(values, 0)
    ordered = _stable_sort_by_half(ordered, 16)

    # Equal values are now neighbors, so each run gives one pair.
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

    Each output line is "value count". The lines are joined by newlines, with no
    newline at the end. Raise ValueError if the text is malformed, if it does not
    hold exactly n values, or if a value is out of range.
    """
    tokens = text.split()
    if not tokens:
        raise ValueError("the input has no n")
    n = _parse_number(tokens[0])
    if len(tokens) - 1 != n:
        raise ValueError(f"expected {n} values, found {len(tokens) - 1}")
    values = [_parse_number(token) for token in tokens[1:]]
    return "\n".join(f"{value} {count}" for value, count in count_values(values))


if __name__ == "__main__":
    print(render_input("8\n5 1 5 65535 1 0 5 65535\n"))
