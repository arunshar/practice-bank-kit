"""i014: check nested JSON text against a schema that is also JSON text."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any, NamedTuple, Optional

MAX_NUMBER_CHARS = 1000  # a longer number literal counts as malformed text


class Violation(NamedTuple):
    """One place where the data breaks the schema.

    path is the location, such as $.pins[2].id. code is one of type, missing,
    unexpected and malformed.
    """

    path: str
    code: str


# ---------------------------------------------------------------------------
# Part 1: text to values
# ---------------------------------------------------------------------------

_SPACE = " \t\n\r"  # JSON allows only these four
_DIGITS = "0123456789"  # str.isdigit would also accept non-ASCII digits
_HEX = "0123456789abcdefABCDEF"
_WORDS = (("true", True), ("false", False), ("null", None))
_ESCAPES = {'"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}


def _bad(message: str, position: int) -> ValueError:
    return ValueError(f"{message} at character {position}")


def _skip_space(text: str, position: int) -> int:
    while position < len(text) and text[position] in _SPACE:
        position += 1
    return position


def _read_hex4(text: str, position: int) -> int:
    digits = text[position : position + 4]
    if len(digits) != 4 or any(d not in _HEX for d in digits):
        raise _bad("bad \\u escape", position)
    return int(digits, 16)


def _read_string(text: str, position: int) -> tuple[str, int]:
    """Read the string whose opening quote is at position. Return it and the next position."""
    parts: list[str] = []
    position += 1
    while True:
        start = position
        while position < len(text) and text[position] not in '"\\' and text[position] >= " ":
            position += 1
        parts.append(text[start:position])
        if position == len(text):
            raise _bad("unterminated string", position)
        if text[position] == '"':
            return "".join(parts), position + 1
        if text[position] != "\\":
            raise _bad("raw control character in a string", position)
        letter = text[position + 1 : position + 2]
        if letter == "u":
            code = _read_hex4(text, position + 2)
            position += 6
            # Two escapes can encode one character outside the basic plane.
            if 0xD800 <= code <= 0xDBFF and text[position : position + 2] == "\\u":
                low = _read_hex4(text, position + 2)
                if 0xDC00 <= low <= 0xDFFF:
                    code = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00)
                    position += 6
            parts.append(chr(code))
        elif letter in _ESCAPES:
            parts.append(_ESCAPES[letter])
            position += 2
        else:
            raise _bad("bad escape", position)


def _skip_digits(text: str, position: int) -> int:
    end = position
    while end < len(text) and text[end] in _DIGITS:
        end += 1
    if end == position:
        raise _bad("expected a digit", position)
    return end


def _read_number(text: str, start: int) -> tuple[Any, int]:
    end = start + 1 if text[start] == "-" else start
    first_digit = end
    end = _skip_digits(text, end)
    if text[first_digit] == "0" and end - first_digit > 1:
        raise _bad("leading zero", first_digit)
    is_integer = True
    if text[end : end + 1] == ".":
        is_integer = False
        end = _skip_digits(text, end + 1)
    if text[end : end + 1] in ("e", "E"):
        is_integer = False
        end += 1
        if text[end : end + 1] in ("+", "-"):
            end += 1
        end = _skip_digits(text, end)
    if end - start > MAX_NUMBER_CHARS:
        raise _bad("number is too long", start)
    literal = text[start:end]
    if is_integer:
        return int(literal), end
    value = float(literal)
    if value in (float("inf"), float("-inf")):
        raise _bad("number is too large", start)
    return value, end


def _read_scalar(text: str, position: int) -> tuple[Any, int]:
    char = text[position]
    if char == '"':
        return _read_string(text, position)
    if char == "-" or char in _DIGITS:
        return _read_number(text, position)
    for word, value in _WORDS:
        if text.startswith(word, position):
            return value, position + len(word)
    raise _bad("expected a value", position)


# What the grammar allows next.
_VALUE, _FIRST_ITEM, _KEY, _FIRST_KEY, _AFTER_VALUE, _END = range(6)


def parse_json(text: str) -> Any:
    """Return the value that a JSON text describes.

    Objects become dicts, arrays become lists, and null becomes None. A number
    with a fraction or an exponent becomes a float, and any other number becomes
    an int. Raise ValueError when text is not a string or is malformed.
    """
    if not isinstance(text, str):
        raise ValueError("the input must be a string")
    root: Any = None
    # Open containers, outermost first. keys[i] is the field that open_[i] is
    # filling now, and it stays None for a list.
    open_: list[Any] = []
    keys: list[Optional[str]] = []
    expect = _VALUE
    position = _skip_space(text, 0)
    while position < len(text):
        char = text[position]
        closes = False
        if expect in (_KEY, _FIRST_KEY):
            if char == '"':
                key, after = _read_string(text, position)
                if key in open_[-1]:
                    raise _bad("repeated field name", position)
                position = _skip_space(text, after)
                if text[position : position + 1] != ":":
                    raise _bad("expected a colon", position)
                position += 1
                keys[-1] = key
                expect = _VALUE
            elif char == "}" and expect == _FIRST_KEY:
                closes = True
            else:
                raise _bad("expected a field name", position)
        elif expect == _AFTER_VALUE:
            in_object = isinstance(open_[-1], dict)
            if char == ",":
                position += 1
                expect = _KEY if in_object else _VALUE
            elif char == ("}" if in_object else "]"):
                closes = True
            else:
                raise _bad("expected a comma or a closing bracket", position)
        elif expect == _END:
            raise _bad("extra text after the value", position)
        elif char == "]" and expect == _FIRST_ITEM:
            closes = True
        else:
            value: Any
            if char in "{[":
                value = {} if char == "{" else []
                position += 1
            else:
                value, position = _read_scalar(text, position)
            # Attach the value to its parent before the parent changes.
            if not open_:
                root = value
            elif isinstance(open_[-1], dict):
                open_[-1][keys[-1]] = value
            else:
                open_[-1].append(value)
            if char in "{[":
                open_.append(value)
                keys.append(None)
                expect = _FIRST_KEY if char == "{" else _FIRST_ITEM
            else:
                expect = _AFTER_VALUE if open_ else _END
        if closes:
            open_.pop()
            keys.pop()
            position += 1
            expect = _AFTER_VALUE if open_ else _END
        position = _skip_space(text, position)
    if expect != _END:
        raise _bad("unexpected end of text", position)
    return root


# ---------------------------------------------------------------------------
# Part 2: schema value to checked nodes
# ---------------------------------------------------------------------------

# type() is exact, so True (a bool) never passes as an integer.
_PYTHON_TYPES: dict[str, tuple[type, ...]] = {
    "null": (type(None),),
    "boolean": (bool,),
    "integer": (int,),
    "number": (int, float),
    "string": (str,),
    "array": (list,),
    "object": (dict,),
}
_KEYS_BY_KIND = {"array": {"items"}, "object": {"properties", "required", "allow_extra"}}


class _Node:
    """One schema position. items is None when an array accepts any element."""

    __slots__ = ("kind", "nullable", "items", "fields", "required", "allow_extra")

    def __init__(self) -> None:
        self.kind = "any"
        self.nullable = False
        self.items: Optional[_Node] = None
        self.fields: dict[str, _Node] = {}
        self.required: frozenset[str] = frozenset()
        self.allow_extra = True

    def accepts_type(self, value: Any) -> bool:
        if self.kind == "any" or (value is None and self.nullable):
            return True
        return type(value) in _PYTHON_TYPES[self.kind]


def _compile(schema: Any) -> _Node:
    root = _Node()
    todo = [(schema, root)]
    while todo:
        raw, node = todo.pop()
        if not isinstance(raw, dict):
            raise ValueError("a schema must be an object")
        kind = raw.get("type")
        if not isinstance(kind, str) or (kind != "any" and kind not in _PYTHON_TYPES):
            raise ValueError(f"missing or unknown type: {kind!r}")
        unknown = set(raw) - {"type", "nullable"} - _KEYS_BY_KIND.get(kind, set())
        if unknown:
            raise ValueError(f"unknown schema keys: {sorted(unknown)}")
        node.kind = kind
        node.nullable = raw.get("nullable", False)
        node.allow_extra = raw.get("allow_extra", True)
        if type(node.nullable) is not bool or type(node.allow_extra) is not bool:
            raise ValueError("nullable and allow_extra must be true or false")
        if "items" in raw:
            node.items = _Node()
            todo.append((raw["items"], node.items))
        fields, required = raw.get("properties", {}), raw.get("required", [])
        if not isinstance(fields, dict):
            raise ValueError("properties must be an object")
        if not isinstance(required, list) or not all(isinstance(n, str) for n in required):
            raise ValueError("required must be a list of field names")
        node.required = frozenset(required)
        if len(node.required) != len(required) or not node.required <= fields.keys():
            raise ValueError("required repeats a field or names an undeclared one")
        for name, child in fields.items():
            node.fields[name] = _Node()
            todo.append((child, node.fields[name]))
    return root


# ---------------------------------------------------------------------------
# Part 3: walk the data and the schema together
# ---------------------------------------------------------------------------


def _conforms(data: Any, root: _Node) -> bool:
    todo = [(data, root)]
    while todo:
        value, node = todo.pop()
        if not node.accepts_type(value):
            return False
        if node.kind == "array" and value is not None and node.items is not None:
            todo.extend((element, node.items) for element in value)
        elif node.kind == "object" and value is not None:
            # Loop over the data's fields and count the required ones. This
            # never touches the optional fields that the data leaves out.
            required_seen = 0
            for name, child in value.items():
                if name in node.fields:
                    required_seen += name in node.required
                    todo.append((child, node.fields[name]))
                elif not node.allow_extra:
                    return False
            if required_seen < len(node.required):
                return False
    return True


def validate(data_text: str, schema_text: str) -> bool:
    """Return True when the data conforms to the schema, and False otherwise.

    Both arguments are JSON texts. Malformed data text gives False. Raise
    ValueError when the schema text is malformed or is not a proper schema, or
    when an argument is not a string.
    """
    root = _compile(parse_json(schema_text))
    return _text_conforms(data_text, root)


def _text_conforms(data_text: str, root: _Node) -> bool:
    if not isinstance(data_text, str):
        raise ValueError("the input must be a string")
    try:
        data = parse_json(data_text)
    except ValueError:
        return False
    return _conforms(data, root)


# ---------------------------------------------------------------------------
# Variant 1: report every violation
# ---------------------------------------------------------------------------

# A path is None for the root, or (parent path, name or index). Sharing the
# parent keeps one step cheap. Text is built only for a reported violation.
_Path = Optional[tuple]
_NAME_START = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_"


def _render(path: _Path) -> str:
    parts: list[str] = []
    while path is not None:
        path, step = path
        if isinstance(step, int):
            parts.append(f"[{step}]")
        elif step and step[0] in _NAME_START and all(c in _NAME_START or c in _DIGITS for c in step):
            parts.append(f".{step}")
        else:
            escaped = "".join(
                "\\" + c if c in '"\\' else f"\\u{ord(c):04x}" if c < " " else c for c in step
            )
            parts.append(f'["{escaped}"]')
    return "$" + "".join(reversed(parts))


def _violations(data: Any, root: _Node) -> Iterator[Violation]:
    # An entry is (path, value, node, None) to check, or (path, None, None, code) to report.
    todo: list[tuple[_Path, Any, Optional[_Node], Optional[str]]] = [(None, data, root, None)]
    while todo:
        path, value, node, code = todo.pop()
        if node is None:
            yield Violation(_render(path), code or "")
            continue
        if not node.accepts_type(value):
            yield Violation(_render(path), "type")
            continue
        steps: list[tuple[_Path, Any, Optional[_Node], Optional[str]]] = []
        if node.kind == "array" and value is not None and node.items is not None:
            steps = [((path, i), element, node.items, None) for i, element in enumerate(value)]
        elif node.kind == "object" and value is not None:
            for name, child in node.fields.items():
                # Test membership, because a present null is not a missing field.
                if name in value:
                    steps.append(((path, name), value[name], child, None))
                elif name in node.required:
                    steps.append(((path, name), None, None, "missing"))
            if not node.allow_extra:
                steps += [((path, n), None, None, "unexpected") for n in value if n not in node.fields]
        todo.extend(reversed(steps))  # the first step must come off first


def _text_violations(data_text: str, root: _Node, limit: Optional[int]) -> list[Violation]:
    try:
        data = parse_json(data_text)
    except ValueError:
        return [Violation("$", "malformed")]
    found: list[Violation] = []
    for violation in _violations(data, root):
        found.append(violation)
        if len(found) == limit:
            break
    return found


def find_violations(data_text: str, schema_text: str, limit: Optional[int] = None) -> list[Violation]:
    """Return the violations in the order that question.md defines.

    Return an empty list for conforming data. With a limit, return at most that
    many of the first violations. Raise ValueError when the schema is malformed,
    when a text argument is not a string, or when limit is not a positive integer.
    """
    if limit is not None and (type(limit) is not int or limit < 1):
        raise ValueError("limit must be a positive integer")
    if not isinstance(data_text, str):
        raise ValueError("the input must be a string")
    return _text_violations(data_text, _compile(parse_json(schema_text)), limit)


# ---------------------------------------------------------------------------
# Variant 2: a dataset with one record per line
# ---------------------------------------------------------------------------


def check_dataset(dataset_text: str, schema_text: str) -> list[tuple[int, Violation]]:
    """Return (line number, violation) for every violation in the dataset.

    Each line holds one JSON record, and the first line has number 1. Blank
    lines are skipped and still counted. Raise ValueError when the schema is
    malformed or when an argument is not a string.
    """
    if not isinstance(dataset_text, str):
        raise ValueError("the input must be a string")
    root = _compile(parse_json(schema_text))
    found: list[tuple[int, Violation]] = []
    # splitlines() would also cut at characters that may stand inside a string.
    for number, line in enumerate(dataset_text.split("\n"), start=1):
        if line.strip(_SPACE):
            found.extend((number, v) for v in _text_violations(line, root, None))
    return found


# ---------------------------------------------------------------------------
# Variant 3: a schema that looks like the data
# ---------------------------------------------------------------------------


def _expand_shape(shape: Any) -> dict[str, Any]:
    root: dict[str, Any] = {}
    todo = [(shape, root)]
    while todo:
        raw, schema = todo.pop()
        if isinstance(raw, str):
            schema["type"] = raw.removesuffix("?")
            schema["nullable"] = raw.endswith("?")
            if schema["type"] in ("array", "object"):
                raise ValueError("write a container as [...] or {...}")
        elif isinstance(raw, list):
            if len(raw) > 1:
                raise ValueError("an array shape holds at most one element shape")
            schema["type"] = "array"
            if raw:
                schema["items"] = {}
                todo.append((raw[0], schema["items"]))
        elif isinstance(raw, dict):
            schema.update(type="object", properties={}, required=[], allow_extra=False)
            for key, child in raw.items():
                name = key.removesuffix("?")
                if name in schema["properties"]:
                    raise ValueError(f"field declared twice: {name!r}")
                schema["properties"][name] = {}
                if name == key:
                    schema["required"].append(name)
                todo.append((child, schema["properties"][name]))
        else:
            raise ValueError("a shape must be a string, an array or an object")
    return root


def matches_shape(data_text: str, shape_text: str) -> bool:
    """Return True when the data has the given shape, and False otherwise.

    question.md defines the shape notation. Malformed data text gives False.
    Raise ValueError when the shape is malformed or an argument is not a string.
    """
    return _text_conforms(data_text, _compile(_expand_shape(parse_json(shape_text))))
