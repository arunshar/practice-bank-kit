"""Run-length encoding and decoding: reference code for h045 and its variants."""

from __future__ import annotations

from typing import Iterable, Iterator

MAX_DECODED_LENGTH = 1_000_000  # longest text that a decoder may return as one string
MAX_PIECE_LENGTH = 4_096  # longest piece that decode_stream may yield


def _is_digit(ch: str) -> bool:
    # str.isdigit would also accept digits outside ASCII.
    return "0" <= ch <= "9"


def _runs(text: str, digits_allowed: bool = False) -> Iterator[tuple[int, str]]:
    """Yield (length, character) for each run of text, in order."""
    start = 0
    for i, ch in enumerate(text):
        if not digits_allowed and _is_digit(ch):
            raise ValueError(f"the text has a digit at index {i}")
        # The run that began at start ends here when the next character differs.
        if i + 1 == len(text) or text[i + 1] != ch:
            yield i + 1 - start, ch
            start = i + 1


def _read_count(s: str, i: int) -> tuple[int | None, int]:
    """Read the number at s[i:]. Return (value or None, index after it)."""
    start = i
    count = 0
    while i < len(s) and _is_digit(s[i]):
        count = count * 10 + int(s[i])
        # Stopping here keeps count small even if the number has many digits.
        if count > MAX_DECODED_LENGTH:
            raise ValueError("the decoded text is too long")
        i += 1
    if i == start:
        return None, i
    if count == 0:
        raise ValueError(f"the count at index {start} is zero")
    return count, i


class _Output:
    """Collect runs, and check the total before each run is built."""

    def __init__(self) -> None:
        self._parts: list[str] = []
        self._total = 0

    def add(self, count: int, ch: str) -> None:
        self._total += count
        if self._total > MAX_DECODED_LENGTH:
            raise ValueError("the decoded text is too long")
        self._parts.append(ch * count)

    def text(self) -> str:
        return "".join(self._parts)


# ----- Base problem: "aaaaabbbc" <-> "5a3b1c" -----


def encode(text: str) -> str:
    """Return the encoded form of text, with a count before every character.

    Raise ValueError if text holds an ASCII digit.
    """
    return "".join(f"{length}{ch}" for length, ch in _runs(text))


def decode(encoded: str) -> str:
    """Return the text whose runs are listed in encoded.

    Raise ValueError if a count or a character is missing, if a count is zero,
    or if the text would be longer than MAX_DECODED_LENGTH characters.
    """
    out = _Output()
    i = 0
    while i < len(encoded):
        # Invariant: encoded[:i] is fully decoded, and a segment starts at i.
        count, i = _read_count(encoded, i)
        if count is None:
            raise ValueError(f"expected a count at index {i}")
        if i == len(encoded):
            raise ValueError("the last count has no character")
        out.add(count, encoded[i])
        i += 1
    return out.text()


# ----- Variant 1: "aaaaabbbc" <-> "5a3bc" -----


def encode_short(text: str) -> str:
    """Return the encoded form with no count for a run of length 1.

    Raise ValueError if text holds an ASCII digit.
    """
    return "".join(ch if length == 1 else f"{length}{ch}" for length, ch in _runs(text))


def decode_short(encoded: str) -> str:
    """Return the decoded text, where a missing count before a character means 1.

    Raise ValueError if the last count has no character, if a count is zero,
    or if the text would be longer than MAX_DECODED_LENGTH characters.
    """
    out = _Output()
    i = 0
    while i < len(encoded):
        count, i = _read_count(encoded, i)
        if i == len(encoded):
            raise ValueError("the last count has no character")
        out.add(1 if count is None else count, encoded[i])
        i += 1
    return out.text()


# ----- Variant 2: "aaaaabbbc" <-> "a5b3c" -----


def encode_symbol_first(text: str) -> str:
    """Return the encoded form with each count after its character.

    A run of length 1 has no count. Raise ValueError if text holds an ASCII digit.
    """
    return "".join(ch if length == 1 else f"{ch}{length}" for length, ch in _runs(text))


def decode_symbol_first(encoded: str) -> str:
    """Return the decoded text, where a missing count after a character means 1.

    Raise ValueError if a count comes first, if a count is zero, or if the text
    would be longer than MAX_DECODED_LENGTH characters.
    """
    out = _Output()
    i = 0
    while i < len(encoded):
        ch = encoded[i]
        # A digit can stand here only at index 0, because counts are read whole.
        if _is_digit(ch):
            raise ValueError("the first count has no character before it")
        count, i = _read_count(encoded, i + 1)
        out.add(1 if count is None else count, ch)
    return out.text()


# ----- Variant 3: "aaa77" <-> "3:a2:7" -----


def encode_any(text: str) -> str:
    """Return the encoded form with a colon between each count and its character.

    Every text is accepted, including one with digits or colons.
    """
    return "".join(f"{length}:{ch}" for length, ch in _runs(text, digits_allowed=True))


def decode_any(encoded: str) -> str:
    """Return the text for an encoded form that has a colon after each count.

    Raise ValueError if a count, a colon or a character is missing, if a count
    is zero, or if the text would be longer than MAX_DECODED_LENGTH characters.
    """
    out = _Output()
    i = 0
    while i < len(encoded):
        count, i = _read_count(encoded, i)
        if count is None:
            raise ValueError(f"expected a count at index {i}")
        if encoded[i:i + 1] != ":":
            raise ValueError(f"expected a colon at index {i}")
        if i + 1 == len(encoded):
            raise ValueError("the last count has no character")
        # Exactly one character follows the colon, whatever it is.
        out.add(count, encoded[i + 1])
        i += 2
    return out.text()


# ----- Variant 4: input in chunks, base format -----


def encode_stream(chunks: Iterable[str]) -> Iterator[str]:
    """Yield the encoded runs of the joined chunks, one string per run.

    A run may cross any number of chunks. Raise ValueError on reaching an
    ASCII digit.
    """
    current = ""  # the character of the open run, or "" before the first one
    length = 0
    for chunk in chunks:
        for ch in chunk:
            if _is_digit(ch):
                raise ValueError("the text has a digit")
            if ch == current:
                length += 1
            else:
                if length:
                    yield f"{length}{current}"
                current, length = ch, 1
    if length:
        yield f"{length}{current}"


def decode_stream(chunks: Iterable[str]) -> Iterator[str]:
    """Yield the decoded text of the joined chunks in order, as non-empty pieces.

    No piece is longer than MAX_PIECE_LENGTH, and the total has no limit. Raise
    ValueError on reaching a missing count, a zero count or a missing character.
    """
    count: int | None = None  # None means that no digit of this segment has arrived
    for chunk in chunks:
        for ch in chunk:
            if _is_digit(ch):
                count = (count or 0) * 10 + int(ch)
                continue
            if count is None:
                raise ValueError(f"no count before {ch!r}")
            if count == 0:
                raise ValueError(f"the count before {ch!r} is zero")
            while count > 0:
                size = min(count, MAX_PIECE_LENGTH)
                yield ch * size
                count -= size
            count = None
    if count is not None:
        raise ValueError("the last count has no character")
