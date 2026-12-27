"""Codecs that pack a list of strings into one message and restore it.

The base format writes every string as ``<length>#<content>``. The module also has
an escaped format, a fixed-width format, a UTF-8 byte format and a streaming decoder.
All decoders are strict and raise ValueError for malformed input.
"""
from typing import Iterable, Iterator

MARK = "#"
TERMINATOR = ";"
ESCAPE = "\\"
DIGITS = frozenset("0123456789")


def _validate_strings(strs: list[str]) -> None:
    """Raise ValueError unless strs is a list of str."""
    if not isinstance(strs, list):
        raise ValueError("expected a list of strings")
    for item in strs:
        if not isinstance(item, str):
            raise ValueError("expected every item to be a string")


def _validate_text(s: str) -> None:
    """Raise ValueError unless s is a str."""
    if not isinstance(s, str):
        raise ValueError("expected the encoded text to be a string")


def _validate_width(width: int) -> None:
    """Raise ValueError unless width is a positive int."""
    if isinstance(width, bool) or not isinstance(width, int) or width < 1:
        raise ValueError("width must be a positive integer")


def _parse_length(field: str) -> int:
    """Convert a decimal length without a sign or leading zeros to an int."""
    if not field or not DIGITS.issuperset(field):
        raise ValueError("a length must consist of ASCII digits")
    if len(field) > 1 and field[0] == "0":
        raise ValueError("a length must not have leading zeros")
    return int(field)


# ---------------------------------------------------------------- base format
def encode(strs: list[str]) -> str:
    """Encode strs as a sequence of '<length>#<content>' records."""
    _validate_strings(strs)
    parts: list[str] = []
    for text in strs:
        parts.append(f"{len(text)}{MARK}")
        parts.append(text)
    return "".join(parts)


def decode(s: str) -> list[str]:
    """Decode the output of encode."""
    _validate_text(s)
    result: list[str] = []
    position = 0
    max_digits = len(str(len(s)))
    while position < len(s):
        mark = s.find(MARK, position, position + max_digits + 1)
        if mark == -1:
            raise ValueError("missing length prefix")
        start = mark + 1
        end = start + _parse_length(s[position:mark])
        if end > len(s):
            raise ValueError("truncated content")
        result.append(s[start:end])
        position = end
    return result


# ---------------------------------------------------------------- scheme 2: escaping
def encode_scheme_2(strs: list[str]) -> str:
    """Encode strs with ';' after every string and '\\' as the escape character."""
    _validate_strings(strs)
    parts: list[str] = []
    for text in strs:
        escaped = text.replace(ESCAPE, ESCAPE + ESCAPE)
        escaped = escaped.replace(TERMINATOR, ESCAPE + TERMINATOR)
        parts.append(escaped)
        parts.append(TERMINATOR)
    return "".join(parts)


def decode_scheme_2(s: str) -> list[str]:
    """Decode the output of encode_scheme_2."""
    _validate_text(s)
    result: list[str] = []
    current: list[str] = []
    characters = iter(s)
    for character in characters:
        if character == TERMINATOR:
            result.append("".join(current))
            current = []
        elif character == ESCAPE:
            following = next(characters, None)
            if following not in (ESCAPE, TERMINATOR):
                raise ValueError("invalid escape sequence")
            current.append(following)
        else:
            current.append(character)
    if current:
        raise ValueError("unterminated string")
    return result


# ---------------------------------------------------------------- scheme 3: fixed width
def encode_scheme_3(strs: list[str], width: int = 8) -> str:
    """Encode strs with a zero-padded length header of exactly width digits."""
    _validate_strings(strs)
    _validate_width(width)
    limit = 10**width
    parts: list[str] = []
    for text in strs:
        if len(text) > limit:
            raise ValueError(f"string is too long for a {width}-digit header")
        parts.append(str(len(text)).zfill(width))
        parts.append(text)
    return "".join(parts)


def decode_scheme_3(s: str, width: int = 8) -> list[str]:
    """Decode the output of encode_scheme_3 for the same width."""
    _validate_text(s)
    _validate_width(width)
    result: list[str] = []
    position = 0
    max_digits = len(str(len(s)))
    while position < len(s):
        start = position + width
        header = s[position:start]
        if len(header) != width or not DIGITS.issuperset(header):
            raise ValueError("invalid length header")
        significant = header.lstrip("0") or "0"
        if len(significant) > max_digits:
            raise ValueError("truncated content")
        end = start + int(significant)
        if end > len(s):
            raise ValueError("truncated content")
        result.append(s[start:end])
        position = end
    return result


# ---------------------------------------------------------------- byte format
def encode_bytes(strs: list[str]) -> bytes:
    """Encode strs as '<size>#<UTF-8 content>' records, with sizes in bytes."""
    _validate_strings(strs)
    parts: list[bytes] = []
    for text in strs:
        raw = text.encode("utf-8")
        parts.append(f"{len(raw)}{MARK}".encode("ascii"))
        parts.append(raw)
    return b"".join(parts)


def decode_bytes(data: bytes) -> list[str]:
    """Decode the output of encode_bytes."""
    if not isinstance(data, bytes):
        raise ValueError("expected the encoded data to be bytes")
    result: list[str] = []
    position = 0
    max_digits = len(str(len(data)))
    while position < len(data):
        mark = data.find(b"#", position, position + max_digits + 1)
        if mark == -1:
            raise ValueError("missing size prefix")
        start = mark + 1
        end = start + _parse_length(data[position:mark].decode("ascii"))
        if end > len(data):
            raise ValueError("truncated content")
        result.append(data[start:end].decode("utf-8"))
        position = end
    return result


# ---------------------------------------------------------------- streaming decoder
def iter_decode(chunks: Iterable[str], max_length: int = 10**6) -> Iterator[str]:
    """Yield the strings of an encoded list whose text arrives in chunks.

    Only the current chunk and the current string are held in memory. A string
    longer than max_length raises ValueError.
    """
    length: int | None = None
    remaining: int | None = None
    pieces: list[str] = []

    for chunk in chunks:
        if not isinstance(chunk, str):
            raise ValueError("expected every chunk to be a string")
        position = 0
        while position < len(chunk):
            if remaining == 0:
                yield "".join(pieces)
                pieces, remaining = [], None

            if remaining is None:
                character = chunk[position]
                position += 1
                if character == MARK:
                    if length is None:
                        raise ValueError("missing length prefix")
                    if length > max_length:
                        raise ValueError("string exceeds max_length")
                    remaining, length = length, None
                elif character not in DIGITS or length == 0:
                    raise ValueError("invalid length prefix")
                else:
                    length = (length or 0) * 10 + int(character)
            else:
                piece = chunk[position:position + remaining]
                pieces.append(piece)
                position += len(piece)
                remaining -= len(piece)
                if remaining == 0:
                    yield "".join(pieces)
                    pieces, remaining = [], None

    if remaining == 0:
        yield ""
    elif remaining is not None or length is not None:
        raise ValueError("truncated input")
