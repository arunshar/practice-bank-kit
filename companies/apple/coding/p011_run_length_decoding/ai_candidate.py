"""Run-length string decoding, with JSON, encoder and streaming variants.

A letter may be followed by a decimal count, and a missing count means one copy.
Every function validates its input and raises ValueError when it is malformed.
"""

from __future__ import annotations

import json
import string
from typing import Iterable, Iterator

MAX_DECODED_LENGTH = 1_000_000
MAX_PIECE_LENGTH = 4_096

_LETTERS = frozenset(string.ascii_letters)
_DIGITS = frozenset(string.digits)


def decode_run_length(s: str) -> str:
    """Decode s and return the full text.

    Raise ValueError if s is malformed or if the decoded text would be longer
    than MAX_DECODED_LENGTH characters.
    """
    parts: list[str] = []
    total = 0
    i = 0
    n = len(s)
    while i < n:
        letter = s[i]
        if letter not in _LETTERS:
            raise ValueError(f"expected a letter at index {i}, got {letter!r}")
        i += 1

        count = 0
        while i < n and s[i] in _DIGITS:
            count = count * 10 + int(s[i])
            if count > MAX_DECODED_LENGTH:
                raise ValueError("decoded text exceeds the length limit")
            i += 1
        count = count or 1

        total += count
        if total > MAX_DECODED_LENGTH:
            raise ValueError("decoded text exceeds the length limit")
        parts.append(letter * count)
    return "".join(parts)


def decode_json(text: str) -> str:
    """Decode the string under key "s" of a JSON object and return a JSON string.

    Raise ValueError if text is not a JSON object with a string under "s".
    """
    try:
        # Numeric values are never used, so there is no need to build them.
        payload = json.loads(text, parse_int=lambda _: 0)
    except RecursionError:
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(payload, dict):
        raise ValueError("expected a JSON object")
    encoded = payload.get("s")
    if not isinstance(encoded, str):
        raise ValueError('expected a string under the key "s"')
    return json.dumps(decode_run_length(encoded))


def encode_run_length(text: str) -> str:
    """Encode text as maximal runs, leaving out the count for a single copy.

    Raise ValueError if text contains anything except ASCII letters.
    """
    parts: list[str] = []
    remaining = text
    while remaining:
        letter = remaining[0]
        if letter not in _LETTERS:
            index = len(text) - len(remaining)
            raise ValueError(f"expected a letter at index {index}, got {letter!r}")
        rest = remaining.lstrip(letter)
        run = len(remaining) - len(rest)
        parts.append(letter if run == 1 else f"{letter}{run}")
        remaining = rest
    return "".join(parts)


def _emit(letter: str, count: int) -> Iterator[str]:
    """Yield count copies of letter in pieces of at most MAX_PIECE_LENGTH."""
    full, extra = divmod(count, MAX_PIECE_LENGTH)
    for _ in range(full):
        yield letter * MAX_PIECE_LENGTH
    if extra:
        yield letter * extra


def decode_stream(chunks: Iterable[str]) -> Iterator[str]:
    """Lazily decode an encoded string that arrives in chunks.

    The open letter is carried from one chunk to the next, so memory stays
    bounded by the current chunk and one output piece. Raise ValueError on
    reaching a character that is not allowed.
    """
    letter = ""
    for chunk in chunks:
        count: int | None = None
        for ch in chunk:
            if ch in _LETTERS:
                if letter:
                    yield from _emit(letter, 1 if count is None else count)
                letter = ch
                count = None
            elif ch in _DIGITS and letter:
                count = (count or 0) * 10 + int(ch)
            else:
                raise ValueError(f"unexpected character {ch!r}")
    if letter:
        yield from _emit(letter, 1 if count is None else count)
