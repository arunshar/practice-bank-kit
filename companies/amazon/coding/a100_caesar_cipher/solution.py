"""Reference solution for a100: Caesar cipher that keeps letter case."""
from __future__ import annotations

from typing import Iterable, Iterator

_SIZE = 26  # number of letters in one circle
_UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
_LOWER = "abcdefghijklmnopqrstuvwxyz"


def _normalize(shift: int) -> int:
    """Check the shift and reduce it to the equal shift in 0..25."""
    if isinstance(shift, bool) or not isinstance(shift, int):
        raise ValueError(f"shift must be an integer, got {shift!r}")
    return shift % _SIZE  # Python's % is never negative for a positive divisor


def _build_table(shift: int) -> dict[int, int]:
    """Map the code of each of the 52 letters to the code of its shifted letter."""
    k = _normalize(shift)
    rotated = _UPPER[k:] + _UPPER[:k] + _LOWER[k:] + _LOWER[:k]
    return str.maketrans(_UPPER + _LOWER, rotated)


def caesar_shift(text: str, shift: int) -> str:
    """Return text with every ASCII letter moved shift places forward, wrapping within its own case.

    All other characters stay unchanged. Raise ValueError if shift is not an int.
    """
    k = _normalize(shift)
    result: list[str] = []
    for char in text:
        # Explicit ranges are used because str.isalpha also accepts letters such as 'é'.
        if "A" <= char <= "Z":
            base = ord("A")
        elif "a" <= char <= "z":
            base = ord("a")
        else:
            result.append(char)
            continue
        result.append(chr(base + (ord(char) - base + k) % _SIZE))
    return "".join(result)


def caesar_unshift(text: str, shift: int) -> str:
    """Return the original text, given the output of caesar_shift and the shift that was used.

    Raise ValueError if shift is not an int.
    """
    # Normalizing first makes sure that a bool is rejected before the minus sign turns it into an int.
    return caesar_shift(text, -_normalize(shift))


def caesar_shift_long(text: str, shift: int) -> str:
    """Return the same result as caesar_shift. This version is meant for long text.

    Raise ValueError if shift is not an int.
    """
    return text.translate(_build_table(shift))


def caesar_shift_chunks(chunks: Iterable[str], shift: int) -> Iterator[str]:
    """Return an iterator with one shifted piece for each input piece, in the same order.

    An input piece is read only when its output piece is requested.
    Raise ValueError at the time of the call if shift is not an int.
    """
    table = _build_table(shift)  # built here, so a bad shift fails before iteration starts
    return (chunk.translate(table) for chunk in chunks)
