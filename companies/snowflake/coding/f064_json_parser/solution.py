"""f064: read JSON text into native Python values, and write it back.

Standard library only, and no use of the json module.
"""

from typing import Any, Dict, List, Optional, Set, Tuple

# The largest max_depth that parse_json accepts.
MAX_SUPPORTED_DEPTH = 400
# The largest number of digits that an integer may have.
MAX_INTEGER_DIGITS = 4300
_INTEGER_BOUND = 10 ** MAX_INTEGER_DIGITS

_WHITESPACE = " \t\n\r"
_DIGITS = "0123456789"  # str.isdigit would also accept non-ASCII digits
_HEX_DIGITS = "0123456789abcdefABCDEF"
_WORDS = {"t": ("true", True), "f": ("false", False), "n": ("null", None)}
_ESCAPES = {
    '"': '"', "\\": "\\", "/": "/", "b": "\b",
    "f": "\f", "n": "\n", "r": "\r", "t": "\t",
}


class JSONParseError(ValueError):
    """The text is not acceptable JSON. `position` is a zero-based index."""

    def __init__(self, message: str, position: int) -> None:
        super().__init__(f"{message} at position {position}")
        self.position = position


# ---------------------------------------------------------------- scanning
# Each scanner takes a start index and returns the value plus the index of
# the first character after it.


def _skip_space(text: str, i: int) -> int:
    while i < len(text) and text[i] in _WHITESPACE:
        i += 1
    return i


def _peek(text: str, i: int) -> str:
    """Return the character at i, or "" at the end of the text."""
    return text[i] if i < len(text) else ""


def _read_code_unit(text: str, backslash: int) -> int:
    """Read the four hex digits of the \\uXXXX escape at `backslash`."""
    digits = text[backslash + 2:backslash + 6]
    if len(digits) != 4 or any(d not in _HEX_DIGITS for d in digits):
        raise JSONParseError("bad \\u escape", backslash)
    return int(digits, 16)


def _scan_string(text: str, start: int) -> Tuple[str, int]:
    pieces: List[str] = []
    i = start + 1  # step over the opening quote
    run = i  # start of the current stretch of ordinary characters
    while i < len(text):
        c = text[i]
        if c == '"':
            pieces.append(text[run:i])
            return "".join(pieces), i + 1
        if c < " ":
            raise JSONParseError("raw control character in a string", i)
        if "\ud800" <= c <= "\udfff":
            raise JSONParseError("raw surrogate in a string", i)
        if c != "\\":
            i += 1
            continue

        pieces.append(text[run:i])
        kind = _peek(text, i + 1)
        if kind == "u":
            unit = _read_code_unit(text, i)
            end = i + 6
            if 0xD800 <= unit <= 0xDBFF and text[end:end + 2] == "\\u":
                low = _read_code_unit(text, end)
                if 0xDC00 <= low <= 0xDFFF:
                    unit = 0x10000 + ((unit - 0xD800) << 10) + (low - 0xDC00)
                    end += 6
            if 0xD800 <= unit <= 0xDFFF:
                raise JSONParseError("surrogate without its partner", i)
            pieces.append(chr(unit))
            i = end
        elif kind and kind in _ESCAPES:
            pieces.append(_ESCAPES[kind])
            i += 2
        else:
            raise JSONParseError("bad escape", i)
        run = i
    raise JSONParseError("the string never ends", len(text))


def _scan_digits(text: str, i: int) -> int:
    """Step over one or more digits."""
    if _peek(text, i) == "" or text[i] not in _DIGITS:
        raise JSONParseError("expected a digit", i)
    while i < len(text) and text[i] in _DIGITS:
        i += 1
    return i


def _scan_number(text: str, start: int) -> Tuple[Any, int]:
    first = start + 1 if text[start] == "-" else start
    # A leading 0 stands alone, so "01" stops here and fails in the caller.
    i = first + 1 if _peek(text, first) == "0" else _scan_digits(text, first)
    integer_end = i
    if _peek(text, i) == ".":
        i = _scan_digits(text, i + 1)
    if _peek(text, i) in ("e", "E"):
        i += 1
        if _peek(text, i) in ("+", "-"):
            i += 1
        i = _scan_digits(text, i)

    if i == integer_end:
        if i - first > MAX_INTEGER_DIGITS:
            raise JSONParseError("the integer has too many digits", start)
        return int(text[start:i]), i
    number = float(text[start:i])
    if number in (float("inf"), float("-inf")):
        raise JSONParseError("the number is out of range", start)
    return number, i


def _scan_scalar(text: str, i: int) -> Tuple[Any, int]:
    """Read a string, a number or a word. Anything else is an error."""
    c = _peek(text, i)
    if c == '"':
        return _scan_string(text, i)
    if c and c in "-0123456789":
        return _scan_number(text, i)
    if c in _WORDS:
        word, value = _WORDS[c]
        if text.startswith(word, i):
            return value, i + len(word)
    raise JSONParseError("expected a value", i)


def _scan_key(
    text: str, i: int, target: Dict[str, Any], strict: bool
) -> Tuple[str, int]:
    """Read `"key" :` and return the key and the index after the colon."""
    if _peek(text, i) != '"':
        raise JSONParseError("expected a string key", i)
    key, end = _scan_string(text, i)
    if strict and key in target:
        raise JSONParseError("duplicate key", i)
    end = _skip_space(text, end)
    if _peek(text, end) != ":":
        raise JSONParseError("expected a colon", end)
    return key, end + 1


def _check_arguments(text: str, duplicate_keys: str) -> bool:
    """Validate the shared arguments and return True for strict keys."""
    if not isinstance(text, str):
        raise TypeError("text must be a str")
    if duplicate_keys not in ("last", "error"):
        raise ValueError('duplicate_keys must be "last" or "error"')
    return duplicate_keys == "error"


# ------------------------------------------------------------ base problem


def parse_json(
    text: str, max_depth: int = 200, duplicate_keys: str = "last"
) -> Any:
    """Return the native value of the one JSON document in `text`.

    A scalar has depth 0 and each open array or object adds 1. Raise
    JSONParseError for malformed text or for depth above `max_depth`.
    Raise ValueError unless `max_depth` is an int from 0 to
    MAX_SUPPORTED_DEPTH. With duplicate_keys="last" the last value of a
    repeated key wins, and with "error" a repeated key is a JSONParseError.
    """
    strict = _check_arguments(text, duplicate_keys)
    if (
        not isinstance(max_depth, int)
        or isinstance(max_depth, bool)
        or not 0 <= max_depth <= MAX_SUPPORTED_DEPTH
    ):
        raise ValueError(f"max_depth must be 0 to {MAX_SUPPORTED_DEPTH}")

    # One function per grammar rule. `depth` counts the open containers.
    def read_value(i: int, depth: int) -> Tuple[Any, int]:
        i = _skip_space(text, i)
        c = _peek(text, i)
        if c != "[" and c != "{":
            return _scan_scalar(text, i)
        if depth == max_depth:
            raise JSONParseError("nesting is too deep", i)
        if c == "[":
            return read_array(i, depth + 1)
        return read_object(i, depth + 1)

    def read_array(i: int, depth: int) -> Tuple[List[Any], int]:
        items: List[Any] = []
        i = _skip_space(text, i + 1)
        if _peek(text, i) == "]":
            return items, i + 1
        while True:
            value, i = read_value(i, depth)
            items.append(value)
            i = _skip_space(text, i)
            c = _peek(text, i)
            if c == "]":
                return items, i + 1
            if c != ",":
                raise JSONParseError("expected ',' or ']'", i)
            i += 1

    def read_object(i: int, depth: int) -> Tuple[Dict[str, Any], int]:
        entries: Dict[str, Any] = {}
        i = _skip_space(text, i + 1)
        if _peek(text, i) == "}":
            return entries, i + 1
        while True:
            key, i = _scan_key(text, i, entries, strict)
            entries[key], i = read_value(i, depth)
            i = _skip_space(text, i)
            c = _peek(text, i)
            if c == "}":
                return entries, i + 1
            if c != ",":
                raise JSONParseError("expected ',' or '}'", i)
            i = _skip_space(text, i + 1)

    value, end = read_value(0, 0)
    end = _skip_space(text, end)
    if end != len(text):
        raise JSONParseError("extra text after the document", end)
    return value


# --------------------------------------------------------------- variant 1


def parse_json_any_depth(text: str, duplicate_keys: str = "last") -> Any:
    """Return what parse_json returns, with no limit on the depth.

    Malformed text raises JSONParseError with the same position that
    parse_json reports. `duplicate_keys` has the same meaning.
    """
    strict = _check_arguments(text, duplicate_keys)
    # Each entry is an open container and the key that waits for a value.
    # The key is None for an array.
    open_items: List[Tuple[Any, Optional[str]]] = []
    i = 0
    while True:
        # Step 1: a value must start here.
        i = _skip_space(text, i)
        c = _peek(text, i)
        value: Any
        if c == "[":
            i = _skip_space(text, i + 1)
            if _peek(text, i) != "]":
                open_items.append(([], None))
                continue
            value, i = [], i + 1
        elif c == "{":
            i = _skip_space(text, i + 1)
            if _peek(text, i) != "}":
                entries: Dict[str, Any] = {}
                key, i = _scan_key(text, i, entries, strict)
                open_items.append((entries, key))
                continue
            value, i = {}, i + 1
        else:
            value, i = _scan_scalar(text, i)

        # Step 2: store the finished value, and close what ends here.
        while True:
            i = _skip_space(text, i)
            c = _peek(text, i)
            if not open_items:
                if c:
                    raise JSONParseError("extra text after the document", i)
                return value
            container, waiting_key = open_items[-1]
            if waiting_key is None:
                container.append(value)
                closer = "]"
            else:
                container[waiting_key] = value
                closer = "}"
            if c == closer:
                open_items.pop()
                value = container
                i += 1
                continue
            if c != ",":
                raise JSONParseError(f"expected ',' or '{closer}'", i)
            i += 1
            if waiting_key is not None:
                i = _skip_space(text, i)
                key, i = _scan_key(text, i, container, strict)
                open_items[-1] = (container, key)
            break


# --------------------------------------------------------------- variant 3


def _quote(s: str) -> str:
    pieces = ['"']
    for c in s:
        if c in '"\\':
            pieces.append("\\" + c)
        elif c < " ":
            pieces.append(f"\\u{ord(c):04x}")
        elif "\ud800" <= c <= "\udfff":
            raise ValueError("a string holds a surrogate")
        else:
            pieces.append(c)
    pieces.append('"')
    return "".join(pieces)


def to_json(value: Any) -> str:
    """Return compact JSON text for a native value of any depth.

    Keep the key order and add no spaces. Raise ValueError for a value
    that parse_json could not read back, which includes infinity, NaN, a
    key that is not a str, a surrogate, an integer with more than
    MAX_INTEGER_DIGITS digits and a container that contains itself.
    """
    out: List[str] = []
    active: Set[int] = set()  # ids of the containers that are still open
    # Jobs: ("write", text), ("value", v) or ("close", container).
    jobs: List[Tuple[str, Any]] = [("value", value)]
    while jobs:
        job, item = jobs.pop()
        if job == "write":
            out.append(item)
        elif job == "close":
            active.remove(id(item))
            out.append("]" if isinstance(item, list) else "}")
        elif item is None:
            out.append("null")
        elif isinstance(item, bool):  # must come before int
            out.append("true" if item else "false")
        elif isinstance(item, int):
            if abs(item) >= _INTEGER_BOUND:
                raise ValueError("the integer has too many digits")
            out.append(int.__repr__(item))  # a subclass may print differently
        elif isinstance(item, float):
            if item != item or item in (float("inf"), float("-inf")):
                raise ValueError("JSON has no infinity and no NaN")
            out.append(float.__repr__(item))
        elif isinstance(item, str):
            out.append(_quote(item))
        elif isinstance(item, (list, dict)):
            if id(item) in active:
                raise ValueError("a container contains itself")
            active.add(id(item))
            later: List[Tuple[str, Any]] = []
            if isinstance(item, list):
                out.append("[")
                for n, child in enumerate(item):
                    if n:
                        later.append(("write", ","))
                    later.append(("value", child))
            else:
                out.append("{")
                for n, (key, child) in enumerate(item.items()):
                    if not isinstance(key, str):
                        raise ValueError("an object key must be a str")
                    comma = "," if n else ""
                    later.append(("write", comma + _quote(key) + ":"))
                    later.append(("value", child))
            jobs.append(("close", item))
            jobs.extend(reversed(later))
        else:
            raise ValueError(f"cannot write {type(item).__name__} as JSON")
    return "".join(out)
