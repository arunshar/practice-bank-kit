"""Roman numerals: the base conversion and three variants."""

from __future__ import annotations

from collections.abc import Iterable

_SYMBOL_VALUES: dict[str, int] = {
    "I": 1,
    "V": 5,
    "X": 10,
    "L": 50,
    "C": 100,
    "D": 500,
    "M": 1000,
}

# Every building block of a standard numeral, from largest to smallest.
_BLOCKS: tuple[tuple[int, str], ...] = (
    (1000, "M"),
    (900, "CM"),
    (500, "D"),
    (400, "CD"),
    (100, "C"),
    (90, "XC"),
    (50, "L"),
    (40, "XL"),
    (10, "X"),
    (9, "IX"),
    (5, "V"),
    (4, "IV"),
    (1, "I"),
)

_LARGEST = 3999


def _value_of(symbol: str) -> int:
    """Return the value of one symbol, or raise ValueError."""
    # The type test also covers items such as lists, which cannot be dict keys.
    if not isinstance(symbol, str) or symbol not in _SYMBOL_VALUES:
        raise ValueError(f"unknown Roman symbol: {symbol!r}")
    return _SYMBOL_VALUES[symbol]


def roman_to_int(numeral: str) -> int:
    """Return the integer value of a Roman numeral.

    Raise ValueError for an empty string or an unknown symbol.
    """
    if not numeral:
        raise ValueError("the numeral is empty")
    values = [_value_of(symbol) for symbol in numeral]
    total = 0
    for i, value in enumerate(values):
        # The last symbol has no neighbor on its right, so it is added.
        if i + 1 < len(values) and value < values[i + 1]:
            total -= value
        else:
            total += value
    return total


def parse_strict_roman(text: str) -> int:
    """Return the value of a standard Roman numeral from 1 to 3999.

    Raise ValueError for any other string.
    """
    value = roman_to_int(text)  # rejects empty input and unknown symbols
    # Each value has one standard spelling, so the text must match it.
    # int_to_roman raises ValueError when the value is above the range.
    if int_to_roman(value) != text:
        raise ValueError(f"not a standard Roman numeral: {text!r}")
    return value


def int_to_roman(number: int) -> str:
    """Return the standard Roman numeral for an integer from 1 to 3999.

    Raise ValueError for any other value.
    """
    if isinstance(number, bool) or not isinstance(number, int):
        raise ValueError("the number must be an int")
    if not 1 <= number <= _LARGEST:
        raise ValueError(f"the number must be from 1 to {_LARGEST}")
    parts: list[str] = []
    for block_value, block in _BLOCKS:
        count, number = divmod(number, block_value)
        parts.append(block * count)
    return "".join(parts)


def roman_stream_to_int(symbols: Iterable[str]) -> int:
    """Return the value of a Roman numeral given as single symbols in order.

    The input may be readable only once. Raise ValueError if it is empty or
    if an item is not exactly one known symbol.
    """
    total = 0
    pending = 0  # the latest value, whose sign is not known yet
    for symbol in symbols:
        value = _value_of(symbol)
        total += -pending if pending < value else pending
        pending = value
    if pending == 0:
        raise ValueError("the numeral is empty")
    return total + pending
