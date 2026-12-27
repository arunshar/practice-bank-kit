"""f015: pack a list of strings into one string and restore the list."""
# Base format: every string is written as <number of characters>#<characters>.
# The decoder never searches the content. It reads a length and then takes exactly
# that many characters, so the content can hold anything, including '#' and digits.
# All functions use loops and no recursion, so there is no depth limit.
from typing import Iterable, Iterator, TypeVar

_MARK = "#"
_DIGITS = "0123456789"
_END = ";"
_ESCAPE = "\\"

# The same helpers serve the text format and the byte format.
_Buffer = TypeVar("_Buffer", str, bytes)


def _check_list(strs: list[str]) -> None:
    """Raise ValueError unless strs is a list that holds only str items."""
    # A bare string is iterable, so without this check "abc" would pass as a list.
    if not isinstance(strs, list):
        raise ValueError("the input must be a list")
    if not all(isinstance(text, str) for text in strs):
        raise ValueError("every item must be a str")


# ------------------------------------------------------------------ base problem
def encode(strs: list[str]) -> str:
    """Return one string from which decode can restore strs exactly.

    Raise ValueError when strs is not a list of str.
    """
    _check_list(strs)
    parts: list[str] = []
    for text in strs:
        # Append the text itself. An f-string would call __format__, and for a str
        # subclass such as a str Enum that can give text that does not fit the length.
        parts += (f"{len(text)}{_MARK}", text)
    return "".join(parts)  # one join keeps the total work linear


def decode(s: str) -> list[str]:
    """Return the list that encode turned into s.

    Raise ValueError when s is not a str or when encode cannot produce it.
    """
    if not isinstance(s, str):
        raise ValueError("the encoded text must be a str")
    return _read_all(s, _MARK, _DIGITS)


def _read_all(encoded: _Buffer, mark: _Buffer, digits: _Buffer) -> list[_Buffer]:
    """Read '<length>#<content>' again and again until the input ends."""
    result = []
    position = 0
    while position < len(encoded):
        length, begin = _read_length(encoded, position, mark, digits)
        position = begin + length
        # A Python slice that runs past the end is silently short, so check first.
        if position > len(encoded):
            raise ValueError(f"the content at position {begin} is cut short")
        result.append(encoded[begin:position])
    return result


def _read_length(encoded: _Buffer, start: int, mark: _Buffer, digits: _Buffer) -> tuple[int, int]:
    """Read '<digits>#' at start. Return the number and the position after the mark."""
    # No valid length exceeds len(encoded), so its digit count is bounded.
    # The bound stops a very long run of digits from costing extra work.
    widest = len(str(len(encoded)))
    stop = encoded.find(mark, start, start + widest + 1)
    if stop == -1:
        raise ValueError(f"no valid length at position {start}")
    field = encoded[start:stop]
    # str.isdigit and int() accept other digit characters, so test the ten ASCII ones.
    if not field or any(character not in digits for character in field):
        raise ValueError(f"no valid length at position {start}")
    if len(field) > 1 and field[0] == digits[0]:
        raise ValueError(f"the length at position {start} has a leading zero")
    return int(field), stop + 1


# ------------------------------------------------------------------ variant 1
def encode_scheme_2(strs: list[str]) -> str:
    """Return strs in the format of variant 1. Raise ValueError for a wrong type."""
    _check_list(strs)
    parts: list[str] = []
    for text in strs:
        # Escape the escape character first, or the new backslashes get doubled.
        parts.append(text.replace(_ESCAPE, _ESCAPE * 2).replace(_END, _ESCAPE + _END))
        parts.append(_END)
    return "".join(parts)


def decode_scheme_2(s: str) -> list[str]:
    """Return the list that encode_scheme_2 turned into s, or raise ValueError."""
    if not isinstance(s, str):
        raise ValueError("the encoded text must be a str")
    result: list[str] = []
    current: list[str] = []
    in_text = False  # True when a string has started and has not ended
    escaped = False  # True right after an unpaired backslash
    for character in s:
        in_text = True
        if escaped:
            if character not in (_END, _ESCAPE):
                raise ValueError("a backslash comes before an ordinary character")
            current.append(character)
            escaped = False
        elif character == _ESCAPE:
            escaped = True
        elif character == _END:
            result.append("".join(current))
            current, in_text = [], False
        else:
            current.append(character)
    if in_text:
        raise ValueError("the last string has no end")
    return result


# ------------------------------------------------------------------ variant 2
def _check_width(width: int) -> None:
    """Raise ValueError unless width is an int of at least 1. A bool is refused."""
    if not isinstance(width, int) or isinstance(width, bool) or width < 1:
        raise ValueError("the width must be an int of at least 1")


def encode_scheme_3(strs: list[str], width: int = 8) -> str:
    """Return strs in the format of variant 2.

    Raise ValueError for a wrong type, a bad width, or a string that is too long.
    """
    _check_list(strs)
    _check_width(width)
    parts: list[str] = []
    for text in strs:
        header = str(len(text)).zfill(width)
        if len(header) > width:
            raise ValueError(f"a length does not fit in {width} digits")
        parts += (header, text)
    return "".join(parts)


def decode_scheme_3(s: str, width: int = 8) -> list[str]:
    """Return the list that encode_scheme_3 turned into s with the same width.

    Raise ValueError for a wrong type, a bad width, or malformed text.
    """
    if not isinstance(s, str):
        raise ValueError("the encoded text must be a str")
    _check_width(width)
    result: list[str] = []
    position = 0
    while position < len(s):
        begin = position + width
        header = s[position:begin]
        if len(header) < width or any(character not in _DIGITS for character in header):
            raise ValueError(f"no valid header at position {position}")
        # int() refuses more than 4300 digits, and a wide header can be mostly zeros.
        number = header.lstrip("0") or "0"
        too_long = len(number) > len(str(len(s)))  # more digits than any length that fits
        position = len(s) + 1 if too_long else begin + int(number)
        if position > len(s):
            raise ValueError(f"the content at position {begin} is cut short")
        result.append(s[begin:position])
    return result


# ------------------------------------------------------------------ variant 3
def encode_bytes(strs: list[str]) -> bytes:
    """Return strs in the format of variant 3.

    Raise ValueError for a wrong type or for text that UTF-8 cannot express.
    """
    _check_list(strs)
    parts: list[bytes] = []
    for text in strs:
        raw = text.encode("utf-8")  # a lone surrogate raises a ValueError subclass
        parts += (b"%d#" % len(raw), raw)
    return b"".join(parts)


def decode_bytes(data: bytes) -> list[str]:
    """Return the list that encode_bytes turned into data, or raise ValueError."""
    if not isinstance(data, bytes):
        raise ValueError("the encoded data must be bytes")
    pieces = _read_all(data, _MARK.encode(), _DIGITS.encode())
    return [raw.decode("utf-8") for raw in pieces]  # bad UTF-8 raises a ValueError subclass


# ------------------------------------------------------------------ variant 4
def iter_decode(chunks: Iterable[str], max_length: int = 10**6) -> Iterator[str]:
    """Yield the strings of an encoded list whose text arrives in chunks.

    The chunks joined together are the output of encode. Yield each string as soon
    as it is complete. Raise ValueError when the text is malformed or ends too early,
    when a chunk is not a str, or when a string is longer than max_length.
    """
    # The memory in use is the current chunk and the current string.
    number: int | None = None   # the length read so far, None before its first digit
    missing: int | None = None  # content characters still to come, None inside a length
    pieces: list[str] = []      # parts of the current string

    for chunk in chunks:
        if not isinstance(chunk, str):
            raise ValueError("every chunk must be a str")
        position = 0
        while position < len(chunk):
            if missing is None:  # we are inside a length
                character = chunk[position]
                position += 1
                if character != _MARK:
                    if character not in _DIGITS or number == 0:  # 0 then a digit: leading zero
                        raise ValueError("a length is malformed")
                    number = (number or 0) * 10 + int(character)
                    if number > max_length:
                        raise ValueError("a string is longer than the limit")
                    continue
                if number is None:
                    raise ValueError("a length is missing")
                missing, number = number, None
            else:  # we are inside content, so take as much as this chunk offers
                piece = chunk[position:position + missing]
                pieces.append(piece)
                position += len(piece)
                missing -= len(piece)
            if missing == 0:  # a zero length gets here with no more input
                yield "".join(pieces)
                pieces, missing = [], None

    if number is not None or missing is not None:
        raise ValueError("the input ended too early")


if __name__ == "__main__":
    sample = ["snow", "", "3#abc", "\u96ea"]
    print(encode(sample))
    print(decode(encode(sample)))
