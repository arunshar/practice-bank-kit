"""Run-length encodings of a digit string.

An encoded string is a sequence of (count, digit) pairs, read left to right.
In the base form a count is a single character from "1" to "9".
"""
from itertools import product
from typing import Iterator, List, Tuple

DIGITS = "0123456789"
MAX_COUNT = 9


def _check_digits(text: str) -> None:
    if any(ch not in DIGITS for ch in text):
        raise ValueError("only the ten ASCII digits are allowed")


def _stretch_lengths(text: str) -> List[int]:
    """left[i] is how many equal characters start at position i."""
    left = [1] * len(text)
    for i in range(len(text) - 2, -1, -1):
        if text[i] == text[i + 1]:
            left[i] = left[i + 1] + 1
    return left


def decode(encoded: str) -> str:
    """Return the string that `encoded` stands for, or raise ValueError."""
    _check_digits(encoded)
    if len(encoded) % 2:
        raise ValueError("the length must be even")
    pieces = []
    for i in range(0, len(encoded), 2):
        if encoded[i] == "0":
            raise ValueError("a count must be from 1 to 9")
        pieces.append(encoded[i + 1] * int(encoded[i]))
    return "".join(pieces)


def iter_encodings(text: str) -> Iterator[str]:
    """Yield every encoding of `text` once, in ascending string order.

    Raise ValueError at the call if `text` is not a digit string.
    """
    _check_digits(text)  # outside the generator, so bad input fails at once
    return _walk(text)


def _walk(text: str) -> Iterator[str]:
    n = len(text)
    left = _stretch_lengths(text)
    counts: List[int] = []  # the count of each pair chosen so far
    pos = 0                 # characters of text covered by those pairs
    while True:
        while pos < n:      # finish with the smallest choice everywhere
            counts.append(1)
            pos += 1
        parts = []
        start = 0
        for count in counts:
            parts.append(f"{count}{text[start]}")
            start += count
        yield "".join(parts)
        # Drop pairs from the end until one of them can take one more digit.
        while counts:
            count = counts.pop()
            pos -= count
            if count < min(MAX_COUNT, left[pos]):
                counts.append(count + 1)
                pos += count + 1
                break
        else:
            return


def all_encodings(text: str) -> List[str]:
    """Return every encoding of `text`, in ascending string order."""
    return list(iter_encodings(text))


def equivalent_encodings(encoded: str) -> List[str]:
    """Return every encoded string that stands for the same content as `encoded`."""
    return all_encodings(decode(encoded))


def _suffix_totals(text: str) -> Tuple[List[int], List[int]]:
    """Return (left, ways), where ways[i] counts the encodings of text[i:]."""
    n = len(text)
    left = _stretch_lengths(text)
    ways = [0] * n + [1]
    for i in range(n - 1, -1, -1):
        ways[i] = sum(ways[i + c] for c in range(1, min(MAX_COUNT, left[i]) + 1))
    return left, ways


def count_encodings(text: str) -> int:
    """Return how many different encodings `text` has."""
    _check_digits(text)
    return _suffix_totals(text)[1][0]


def encoding_at(text: str, index: int) -> str:
    """Return the encoding at 0-based `index` in ascending string order.

    Raise ValueError if there is no encoding at that position.
    """
    _check_digits(text)
    left, ways = _suffix_totals(text)
    if not 0 <= index < ways[0]:
        raise ValueError("index out of range")
    parts = []
    pos = 0
    while pos < len(text):
        for count in range(1, min(MAX_COUNT, left[pos]) + 1):
            if index < ways[pos + count]:
                break
            index -= ways[pos + count]
        parts.append(f"{count}{text[pos]}")
        pos += count
    return "".join(parts)


def shortest_encoding(text: str) -> str:
    """Return the encoding with the fewest pairs, first in string order on ties."""
    _check_digits(text)
    left = _stretch_lengths(text)
    parts = []
    pos = 0
    while pos < len(text):
        # The first pair takes the remainder, so it is as small as it can be.
        count = (left[pos] - 1) % MAX_COUNT + 1
        parts.append(f"{count}{text[pos]}")
        pos += count
    return "".join(parts)


def encodings_without_splits(text: str) -> List[str]:
    """Return the encodings in which neighboring pairs use different digits."""
    _check_digits(text)
    left = _stretch_lengths(text)
    parts = []
    pos = 0
    while pos < len(text):
        if left[pos] > MAX_COUNT:
            return []
        parts.append(f"{left[pos]}{text[pos]}")
        pos += left[pos]
    return ["".join(parts)]


def pair_encodings(text: str) -> List[List[Tuple[int, str]]]:
    """Return every encoding as (count, digit) pairs, with counts of any size.

    The result is in ascending order of these lists.
    """
    _check_digits(text)
    left = _stretch_lengths(text)
    per_stretch = []
    pos = 0
    while pos < len(text):
        length, digit = left[pos], text[pos]
        choices = []
        # Each gap is cut (True) or joined (False). Trying True first keeps the order.
        for cuts in product((True, False), repeat=length - 1):
            pairs, size = [], 1
            for cut in cuts:
                if cut:
                    pairs.append((size, digit))
                    size = 1
                else:
                    size += 1
            pairs.append((size, digit))
            choices.append(pairs)
        per_stretch.append(choices)
        pos += length
    return [[pair for part in combo for pair in part] for combo in product(*per_stretch)]
