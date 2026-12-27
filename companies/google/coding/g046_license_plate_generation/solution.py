"""g046: License plate generation.

Base problem: plates have a fixed length L (default 5). The sequence lists every
plate with 0 letters, then every plate with 1 letter, and so on up to L letters.
A plate with j letters is (L - j) digits followed by j letters. Inside one group,
the digit part changes fastest by default:
    00000 ... 99999, 0000A ... 9999A, 0000B ... 9999Z, 000AA ... ZZZZZ.

All functions use 0-based indices. Everything is standard library only.
"""

from __future__ import annotations

import string
from typing import Iterator, List, Sequence, Tuple

DIGITS = string.digits
LETTERS = string.ascii_uppercase


# ---------------------------------------------------------------------------
# Mixed-radix helpers
# ---------------------------------------------------------------------------

def _encode(value: int, width: int, alphabet: str) -> str:
    """Write value as a width-character number in base len(alphabet)."""
    base = len(alphabet)
    out: List[str] = []
    for _ in range(width):
        value, r = divmod(value, base)
        out.append(alphabet[r])
    return "".join(reversed(out))


def _decode(text: str, alphabet: str) -> int:
    """Inverse of _encode. Raises ValueError on a character outside alphabet."""
    base = len(alphabet)
    pos = {c: i for i, c in enumerate(alphabet)}
    value = 0
    for c in text:
        if c not in pos:
            raise ValueError(f"character {c!r} not in alphabet")
        value = value * base + pos[c]
    return value


def group_sizes(length: int = 5, digits: str = DIGITS,
                letters: str = LETTERS) -> List[int]:
    """Size of each group j = 0..length (j = number of letters)."""
    d, a = len(digits), len(letters)
    return [d ** (length - j) * a ** j for j in range(length + 1)]


def total_plates(length: int = 5, digits: str = DIGITS,
                 letters: str = LETTERS) -> int:
    """Total number of plates across all groups."""
    return sum(group_sizes(length, digits, letters))


# ---------------------------------------------------------------------------
# Base problem: k-th plate and its inverse
# ---------------------------------------------------------------------------

def plate_at(n: int, length: int = 5, digits_fast: bool = True,
             digits: str = DIGITS, letters: str = LETTERS) -> str:
    """Return the n-th plate (0-based).

    Time O(L) big-int steps, space O(L).
    digits_fast=True: digit part changes fastest inside a group (0000A, 0001A).
    digits_fast=False: letter part changes fastest (0000A, 0000B, ..., 0001A).
    """
    if length < 0:
        raise ValueError("length must be non-negative")
    if n < 0:
        raise IndexError("n must be non-negative")
    d, a = len(digits), len(letters)
    for j, size in enumerate(group_sizes(length, digits, letters)):
        if n < size:
            dig_count = d ** (length - j)
            let_count = a ** j
            if digits_fast:
                let_val, dig_val = divmod(n, dig_count)
            else:
                dig_val, let_val = divmod(n, let_count)
            return (_encode(dig_val, length - j, digits)
                    + _encode(let_val, j, letters))
        n -= size
    raise IndexError("n is past the last plate")


def index_of(plate: str, digits_fast: bool = True,
             digits: str = DIGITS, letters: str = LETTERS) -> int:
    """Return the 0-based index of plate. Inverse of plate_at."""
    length = len(plate)
    j = 0
    while j < length and plate[length - 1 - j] in letters:
        j += 1
    dig_part, let_part = plate[:length - j], plate[length - j:]
    if any(c not in digits for c in dig_part):
        raise ValueError("plate must be digits followed by letters")
    dig_val = _decode(dig_part, digits)
    let_val = _decode(let_part, letters)
    d, a = len(digits), len(letters)
    offset = sum(group_sizes(length, digits, letters)[:j])
    if digits_fast:
        inner = let_val * d ** (length - j) + dig_val
    else:
        inner = dig_val * a ** j + let_val
    return offset + inner


def next_plate(plate: str, digits_fast: bool = True,
               digits: str = DIGITS, letters: str = LETTERS) -> str:
    """Return the plate after this one. Raises IndexError at the last plate."""
    idx = index_of(plate, digits_fast, digits, letters)
    return plate_at(idx + 1, len(plate), digits_fast, digits, letters)


def plates_range(start: int, count: int, length: int = 5,
                 digits_fast: bool = True) -> List[str]:
    """Return count plates starting at index start (clipped at the end)."""
    end = min(start + count, total_plates(length))
    return [plate_at(i, length, digits_fast) for i in range(start, end)]


# ---------------------------------------------------------------------------
# Variant: pattern-based plates ("LLL-DDDD"), backtracking and k-th
# ---------------------------------------------------------------------------

def _slots(pattern: str, digits: str, letters: str) -> List[str]:
    """Map each pattern character to its allowed alphabet. D = digit,
    L = letter, any other character is a fixed literal."""
    out: List[str] = []
    for c in pattern:
        if c == "D":
            out.append(digits)
        elif c == "L":
            out.append(letters)
        else:
            out.append(c)
    return out


def generate_pattern(pattern: str, digits: str = DIGITS,
                     letters: str = LETTERS) -> Iterator[str]:
    """Yield every plate that matches pattern, in lexicographic order of the
    alphabets, using backtracking. Output-sensitive: O(N * L) time for N plates,
    O(L) extra space because it yields lazily."""
    slots = _slots(pattern, digits, letters)
    buf: List[str] = [""] * len(slots)

    def backtrack(i: int) -> Iterator[str]:
        if i == len(slots):
            yield "".join(buf)
            return
        for c in slots[i]:
            buf[i] = c
            yield from backtrack(i + 1)

    if not slots:
        yield ""
        return
    yield from backtrack(0)


def count_pattern(pattern: str, digits: str = DIGITS,
                  letters: str = LETTERS) -> int:
    """Number of plates that match pattern."""
    total = 1
    for s in _slots(pattern, digits, letters):
        total *= len(s)
    return total


def pattern_at(pattern: str, k: int, digits: str = DIGITS,
               letters: str = LETTERS) -> str:
    """Return the k-th (0-based) plate of generate_pattern without listing the
    earlier ones. Treat the pattern as a mixed-radix number. O(L) time."""
    slots = _slots(pattern, digits, letters)
    if not 0 <= k < count_pattern(pattern, digits, letters):
        raise IndexError("k out of range")
    out: List[str] = [""] * len(slots)
    for i in range(len(slots) - 1, -1, -1):
        k, r = divmod(k, len(slots[i]))
        out[i] = slots[i][r]
    return "".join(out)


# ---------------------------------------------------------------------------
# Variant: plates of every length up to max_len, shortest first
# ---------------------------------------------------------------------------

def plate_at_any_length(n: int, max_len: int, digits_fast: bool = True,
                        digits: str = DIGITS, letters: str = LETTERS) -> str:
    """Concatenate the sequences for length 1, 2, ..., max_len and return the
    n-th plate of that combined list."""
    if n < 0:
        raise IndexError("n must be non-negative")
    for length in range(1, max_len + 1):
        size = total_plates(length, digits, letters)
        if n < size:
            return plate_at(n, length, digits_fast, digits, letters)
        n -= size
    raise IndexError("n is past the last plate")


def plate_groups(length: int = 5) -> List[Tuple[int, int, int]]:
    """Return (letters_in_group, first_index, size) for each group. Handy for
    explaining the structure in an interview."""
    out: List[Tuple[int, int, int]] = []
    start = 0
    for j, size in enumerate(group_sizes(length)):
        out.append((j, start, size))
        start += size
    return out


__all__: Sequence[str] = (
    "DIGITS", "LETTERS", "group_sizes", "total_plates", "plate_at",
    "index_of", "next_plate", "plates_range", "generate_pattern",
    "count_pattern", "pattern_at", "plate_at_any_length", "plate_groups",
)
