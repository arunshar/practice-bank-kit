"""Run-length strings: reference code for p011 and its variants."""

from __future__ import annotations

import json
from typing import Iterable, Iterator

MAX_DECODED_LENGTH = 1_000_000  # longest text that decode_run_length may return
MAX_PIECE_LENGTH = 4_096  # longest piece that decode_stream may yield


def _is_letter(ch: str) -> bool:
    # str.isalpha would also accept letters outside ASCII.
    return "a" <= ch <= "z" or "A" <= ch <= "Z"


def _is_digit(ch: str) -> bool:
    # str.isdigit would also accept digits outside ASCII.
    return "0" <= ch <= "9"


def decode_run_length(s: str) -> str:
    """Return the full text for the encoded string s.

    Each letter may be followed by a decimal count, and a missing count means 1.
    Raise ValueError if s is malformed or if the text would be longer than
    MAX_DECODED_LENGTH characters.
    """
    parts: list[str] = []
    total = 0
    i = 0
    while i < len(s):
        # Invariant: s[:i] is fully decoded, and i is the start of a segment.
        letter = s[i]
        if not _is_letter(letter):
            raise ValueError(f"expected a letter at index {i}, got {letter!r}")
        i += 1

        digits_start = i
        count = 0
        while i < len(s) and _is_digit(s[i]):
            count = count * 10 + int(s[i])
            # Stopping here keeps count small even if the number has many digits.
            if count > MAX_DECODED_LENGTH:
                raise ValueError("the decoded text is too long")
            i += 1
        # Compare positions, because a count of 0 is not a missing count.
        if i == digits_start:
            count = 1

        # Check the size before building the run.
        total += count
        if total > MAX_DECODED_LENGTH:
            raise ValueError("the decoded text is too long")
        parts.append(letter * count)
    return "".join(parts)


def decode_json(text: str) -> str:
    """Return the decoded text as a JSON string.

    text is a JSON object whose key "s" holds the encoded string. Raise
    ValueError if text is not such an object or if the encoded string is bad.
    """
    try:
        # Numbers are never used, so parse_int skips Python's limit on long integers.
        data = json.loads(text, parse_int=lambda digits: 0)
    except RecursionError:  # JSONDecodeError is already a ValueError
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(data, dict) or not isinstance(data.get("s"), str):
        raise ValueError('expected a JSON object with a string under "s"')
    return json.dumps(decode_run_length(data["s"]))


def encode_run_length(text: str) -> str:
    """Return the encoded form of text, with one segment per run of a letter.

    A run is as long as possible, and the count is left out for a run of 1.
    Raise ValueError if text holds anything except ASCII letters.
    """
    parts: list[str] = []
    start = 0
    for i, ch in enumerate(text):
        if not _is_letter(ch):
            raise ValueError(f"expected a letter at index {i}, got {ch!r}")
        # The run that began at start ends at i when the next letter differs.
        if i + 1 == len(text) or text[i + 1] != ch:
            length = i + 1 - start
            parts.append(ch if length == 1 else f"{ch}{length}")
            start = i + 1
    return "".join(parts)


def _pieces(letter: str, count: int) -> Iterator[str]:
    while count > 0:
        size = min(count, MAX_PIECE_LENGTH)
        yield letter * size
        count -= size


def decode_stream(chunks: Iterable[str]) -> Iterator[str]:
    """Yield the decoded text in order, as non-empty pieces.

    The encoded string is the concatenation of chunks, which may be split at
    any position. No piece is longer than MAX_PIECE_LENGTH, and the total has
    no limit. Raise ValueError on reaching a character that is not allowed.
    """
    letter = ""  # the open segment, or "" before the first letter
    count: int | None = None  # None means that no digit has arrived yet
    for chunk in chunks:
        for ch in chunk:
            if _is_letter(ch):
                # A new letter is the proof that the previous count is complete.
                if letter:
                    yield from _pieces(letter, 1 if count is None else count)
                letter, count = ch, None
            elif _is_digit(ch) and letter:
                count = (count or 0) * 10 + int(ch)
            else:
                raise ValueError(f"unexpected character {ch!r}")
    if letter:
        yield from _pieces(letter, 1 if count is None else count)
