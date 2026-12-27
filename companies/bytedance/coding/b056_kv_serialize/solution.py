"""b056: turn a dictionary of strings into one string and back.

Base format:  <count>#  and then, for each key in sorted order,
              <key length>#<key><value length>#<value>

The decoder never searches the content for a separator. It reads a length and
then takes exactly that many characters, so the content can hold anything.
The encoders and decoders use loops and no recursion, so they have no depth limit.
Only json.loads in the practice wrapper can raise RecursionError on deeply nested JSON.
"""
import json
import sys
from typing import Iterable, Iterator, TypeVar

MARK = "#"
DIGITS = "0123456789"

# The same helpers serve the text format and the byte format.
Buffer = TypeVar("Buffer", str, bytes)


def _check_store(data: dict[str, str]) -> None:
    """Raise ValueError unless data is a dict that maps str to str."""
    if not isinstance(data, dict):
        raise ValueError("the store must be a dict")
    for key, value in data.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise ValueError("every key and every value must be a str")


# ------------------------------------------------------------------ base problem
def serialize(data: dict[str, str]) -> str:
    """Encode the store. Equal stores give the same string, because keys are sorted."""
    _check_store(data)
    parts = [f"{len(data)}{MARK}"]
    for key in sorted(data):
        value = data[key]
        # Append the raw strings. An f-string would call __format__, and for a str
        # subclass such as a str Enum that can give text that does not fit the length.
        parts += (f"{len(key)}{MARK}", key, f"{len(value)}{MARK}", value)
    return "".join(parts)  # one join keeps the total work linear


def deserialize(encoded: str) -> dict[str, str]:
    """Decode a string made by serialize. Raise ValueError when it is malformed."""
    if not isinstance(encoded, str):
        raise ValueError("the encoded store must be a str")
    return dict(_read_entries(encoded, MARK, DIGITS))


def _read_entries(encoded: Buffer, mark: Buffer, digits: Buffer) -> Iterator[tuple[Buffer, Buffer]]:
    """Yield every (key, value) pair and check that the input ends exactly on time."""
    count, position = _read_number(encoded, 0, mark, digits)
    seen: set[Buffer] = set()
    for _ in range(count):
        key, position = _read_content(encoded, position, mark, digits)
        value, position = _read_content(encoded, position, mark, digits)
        if key in seen:
            raise ValueError("a key appears twice")
        seen.add(key)
        yield key, value
    if position != len(encoded):
        raise ValueError("there is extra data after the last entry")


def _read_number(encoded: Buffer, start: int, mark: Buffer, digits: Buffer) -> tuple[int, int]:
    """Read '<digits>#' at start. Return the number and the position after the mark."""
    # No valid count or length exceeds len(encoded), so its digit count is bounded.
    # The bound stops a very long run of digits from costing extra work.
    widest = len(str(len(encoded)))
    stop = encoded.find(mark, start, start + widest + 1)
    if stop == -1:
        raise ValueError(f"no valid number at position {start}")
    field = encoded[start:stop]
    # str.isdigit and int() accept other digit characters, so test the ten ASCII ones.
    if not field or any(character not in digits for character in field):
        raise ValueError(f"no valid number at position {start}")
    if len(field) > 1 and field[0] == digits[0]:
        raise ValueError(f"the number at position {start} has a leading zero")
    return int(field), stop + 1


def _read_content(encoded: Buffer, start: int, mark: Buffer, digits: Buffer) -> tuple[Buffer, int]:
    """Read '<length>#<content>' at start. Return the content and the next position."""
    length, begin = _read_number(encoded, start, mark, digits)
    end = begin + length
    # A Python slice that runs past the end is silently short, so check first. The exact
    # end check would also reject this input, but only later and with a vaguer message.
    if end > len(encoded):
        raise ValueError(f"the content at position {begin} is cut short")
    return encoded[begin:end], end


# ------------------------------------------------------------------ variant 1: wrapper
def run_request(request_text: str) -> str:
    """Answer one practice request. JSON is used only for this outer wrapper."""
    request = json.loads(request_text)  # JSONDecodeError is a ValueError
    if not isinstance(request, dict) or "operation" not in request or "data" not in request:
        raise ValueError("the request needs the fields operation and data")
    if request["operation"] == "serialize":
        return json.dumps(serialize(request["data"]))
    if request["operation"] == "deserialize":
        return json.dumps(deserialize(request["data"]))
    raise ValueError("the operation must be serialize or deserialize")


# ------------------------------------------------------------------ variant 2: bytes
def serialize_bytes(data: dict[str, str]) -> bytes:
    """Encode to bytes. Each length counts UTF-8 bytes, so any language can read it."""
    _check_store(data)
    parts = [b"%d#" % len(data)]
    # UTF-8 keeps code point order, so sorting the text also sorts the bytes.
    for key in sorted(data):
        for text in (key, data[key]):
            raw = text.encode("utf-8")  # a lone surrogate raises a ValueError subclass
            parts.append(b"%d#" % len(raw))
            parts.append(raw)
    return b"".join(parts)


def deserialize_bytes(encoded: bytes) -> dict[str, str]:
    """Decode bytes made by serialize_bytes. Raise ValueError when malformed."""
    if not isinstance(encoded, bytes):
        raise ValueError("the encoded store must be bytes")
    entries = _read_entries(encoded, MARK.encode(), DIGITS.encode())
    # Strict UTF-8 decoding maps different bytes to different text, so the
    # repeated-key check on raw bytes is also right for the decoded keys.
    return {key.decode("utf-8"): value.decode("utf-8") for key, value in entries}


# ------------------------------------------------------------------ variant 3: stream
def iter_entries(chunks: Iterable[str], max_number: int = 10**6) -> Iterator[tuple[str, str]]:
    """Yield entries from encoded text that arrives in chunks cut at any point.

    Keys must rise strictly, as serialize writes them. The memory in use is the
    current chunk, one entry, and the previous key. Trust the yielded entries
    only after the iteration ends without a ValueError.
    """
    entries_left: int | None = None  # None until the count has been read
    number: int | None = None        # the number so far, None before its first digit
    missing: int | None = None       # content characters still to come, None in a number
    pieces: list[str] = []           # parts of the current content
    key: str | None = None           # the current key, None while the key is being read
    previous_key: str | None = None

    for chunk in chunks:
        if not isinstance(chunk, str):
            raise ValueError("every chunk must be a str")
        position = 0
        while position < len(chunk):
            if entries_left == 0:
                raise ValueError("there is extra data after the last entry")

            if missing is None:  # we are inside a number
                character = chunk[position]
                position += 1
                if character != MARK:
                    if character not in DIGITS or number == 0:  # 0 then a digit: leading zero
                        raise ValueError("a number is malformed")
                    number = (number or 0) * 10 + DIGITS.index(character)
                    if number > max_number:
                        raise ValueError("a number is above the limit")
                    continue
                if number is None:
                    raise ValueError("a number is missing")
                finished, number = number, None
                if entries_left is None:
                    entries_left = finished
                    continue
                missing = finished
            else:  # we are inside content, so take as much as this chunk offers
                piece = chunk[position:position + missing]
                pieces.append(piece)
                position += len(piece)
                missing -= len(piece)

            if missing > 0:
                continue
            # The content is complete. A zero length arrives here with no more input.
            text, pieces, missing = "".join(pieces), [], None
            if key is None:
                if previous_key is not None and text <= previous_key:
                    raise ValueError("the keys do not rise strictly")
                key = text
            else:
                yield key, text
                previous_key, key = key, None
                entries_left -= 1

    if entries_left != 0:
        raise ValueError("the input ended too early")


# ------------------------------------------------------------------ variant 4: escaping
END = ";"
ESCAPE = "\\"


def serialize_escaped(data: dict[str, str]) -> str:
    """Encode as key;value;key;value; with a backslash before each real ; or backslash."""
    _check_store(data)
    parts = []
    for key in sorted(data):
        for text in (key, data[key]):
            # Escape the escape character first, or the new backslashes get doubled.
            safe = text.replace(ESCAPE, ESCAPE + ESCAPE).replace(END, ESCAPE + END)
            parts.append(safe + END)
    return "".join(parts)


def deserialize_escaped(encoded: str) -> dict[str, str]:
    """Decode the escaping format. Every character must be looked at."""
    if not isinstance(encoded, str):
        raise ValueError("the encoded store must be a str")
    data: dict[str, str] = {}
    key: str | None = None
    current: list[str] = []
    in_text = False   # True when a string has started and has not ended
    escaped = False   # True right after an unpaired backslash
    for character in encoded:
        in_text = True
        if escaped:
            if character not in (END, ESCAPE):
                raise ValueError("a backslash comes before an ordinary character")
            current.append(character)
            escaped = False
        elif character == ESCAPE:
            escaped = True
        elif character != END:
            current.append(character)
        else:
            text, current, in_text = "".join(current), [], False
            if key is None:
                if text in data:
                    raise ValueError("a key appears twice")
                key = text
            else:
                data[key] = text
                key = None
    if in_text or key is not None:
        raise ValueError("the input ended too early")
    return data


if __name__ == "__main__":
    print(run_request(sys.stdin.read()))
