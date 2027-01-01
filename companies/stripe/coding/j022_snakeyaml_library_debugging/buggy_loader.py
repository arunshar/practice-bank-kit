"""A small YAML loader with the layers of SnakeYAML. Some of its tests fail.

The layers are the scanner, the resolver, the constructor and the composer. The real
round uses a Java repository, which is not in this bank. This file is a practice model.
"""
from __future__ import annotations

import math
import re
from typing import Any, Optional

# The deepest nesting of lists and mappings that is accepted.
MAX_DEPTH = 50


class YamlError(ValueError):
    """The text is not valid in the supported part of YAML."""


# ---------------------------------------------------------------- scanner

_BLANKS = " \t"
_FLOW_INDICATORS = ",[]{}"
_BAD_FIRST = ",[]{}#&*!|>'\"%@`"
_ESCAPES = {'"': '"', "\\": "\\", "/": "/", "0": "\0", "n": "\n", "t": "\t", "r": "\r"}
_HEX_ESCAPES = {"x": 2, "u": 4, "U": 8}


def _check_start(text: str, start: int) -> None:
    if not 0 <= start <= len(text):
        raise ValueError(f"start {start} is outside the text")


def _skip_blanks(text: str, pos: int) -> int:
    while pos < len(text) and text[pos] in _BLANKS:
        pos += 1
    return pos


def _ends_token(text: str, pos: int, in_flow: bool) -> bool:
    """True when the character before pos, a ':' '-' or '?', is an indicator."""
    return (pos == len(text) or text[pos] in _BLANKS
            or (in_flow and text[pos] in _FLOW_INDICATORS))


def read_plain(text: str, start: int, in_flow: bool) -> str:
    """Return the unquoted scalar that begins at index start, without trailing blanks.

    in_flow is True inside [...] or {...}. Raise YamlError when no unquoted scalar can
    begin there, and ValueError when start is outside the text.
    """
    _check_start(text, start)
    if (start == len(text) or text[start] in _BLANKS or text[start] in _BAD_FIRST
            or (text[start] in "-?:" and _ends_token(text, start + 1, in_flow))):
        raise YamlError(f"expected a value at column {start + 1}")
    pos = start
    while pos < len(text):
        char = text[pos]
        if char == ":" and _ends_token(text, pos + 1, in_flow):
            break
        if char == "#" and text[pos - 1] in _BLANKS:
            break                       # pos > start, because '#' cannot come first
        if char == "," or (in_flow and char in _FLOW_INDICATORS):
            break
        pos += 1
    return text[start:pos].rstrip(_BLANKS)


def _read_quoted(text: str, start: int) -> tuple[str, int]:
    """Decode the quoted scalar at start. Return it and the index after its quote."""
    quote = text[start]
    pieces: list[str] = []
    pos = start + 1
    while pos < len(text):
        char = text[pos]
        if char == quote:
            if quote == "'" and text[pos + 1:pos + 2] == "'":
                pieces.append("'")      # '' stands for one quote
                pos += 2
                continue
            return "".join(pieces), pos + 1
        if quote == '"' and char == "\\":
            code = text[pos + 1:pos + 2]
            pos += 2
            if code in _HEX_ESCAPES:
                digits = text[pos:pos + _HEX_ESCAPES[code]]
                if not re.fullmatch(r"[0-9A-Fa-f]{%d}" % _HEX_ESCAPES[code], digits):
                    raise YamlError(f"bad \\{code} escape")
                number = int(digits, 16)
                if number > 0x10FFFF or 0xD800 <= number <= 0xDFFF:
                    raise YamlError(f"\\{code}{digits} is not a character")
                pieces.append(chr(number))
                pos += len(digits)
            elif code in _ESCAPES:
                pieces.append(_ESCAPES[code])
            elif code:
                raise YamlError(f"unknown escape \\{code}")
            continue
        pieces.append(char)
        pos += 1
    raise YamlError("unclosed quote")


# --------------------------------------------------------------- resolver

# Each rule is (tag, pattern, the characters that a match can begin with).
_NULL_RULE = ("null", r"(?:~|null|Null|NULL)?", "~nN")
_RULES = {
    "1.1": [
        _NULL_RULE,
        ("bool", r"yes|Yes|YES|no|No|NO|true|True|TRUE|false|False|FALSE"
                 r"|on|On|ON|off|Off|OFF", "yYnNtTfF"),
        ("int", r"[-+]?(?:0b_*[01][01_]*|0x_*[0-9a-fA-F][0-9a-fA-F_]*"
                r"|0[0-7_]*|[1-9][0-9_]*)", "-+0123456789"),
        ("float", r"[-+]?(?:[0-9][0-9_]*\.[0-9_]*(?:[eE][-+]?[0-9]+)?"
                  r"|[0-9][0-9_]*[eE][-+]?[0-9]+"
                  r"|\.[0-9][0-9_]*(?:[eE][-+]?[0-9]+)?)", "-+.0123456789"),
    ],
    "1.2": [
        _NULL_RULE,
        ("bool", r"true|True|TRUE|false|False|FALSE", "tTfF"),
        ("int", r"[-+]?[0-9]+|0o[0-7]+|0x[0-9a-fA-F]+", "-+0123456789"),
        ("float", r"[-+]?(?:\.[0-9]+|[0-9]+(?:\.[0-9]*)?)(?:[eE][-+]?[0-9]+)?",
         "-+.0123456789"),
    ],
}


def _index_rules(rules: list[tuple[str, str, str]]) -> dict[str, list[tuple[str, Any]]]:
    """Group the rules by first character, so most words skip every pattern."""
    table: dict[str, list[tuple[str, Any]]] = {"": [("null", re.compile(""))]}
    for tag, pattern, first_chars in rules:
        compiled = re.compile(pattern)
        for char in first_chars:
            table.setdefault(char, []).append((tag, compiled))
    return table


_RESOLVERS = {version: _index_rules(rules) for version, rules in _RULES.items()}


def _check_version(version: str) -> None:
    if version not in _RESOLVERS:
        raise ValueError(f"unknown YAML version {version!r}")


def resolve_tag(text: str, version: str = "1.1") -> str:
    """Return the tag of an unquoted scalar: "null", "bool", "int", "float" or "str".

    Raise ValueError when version is neither "1.1" nor "1.2".
    """
    _check_version(version)
    for tag, pattern in _RESOLVERS[version].get(text[:1], []):
        if pattern.fullmatch(text):
            return tag
    return "str"


# ------------------------------------------------------------ constructor

def _construct_int(text: str, version: str) -> int:
    sign = -1 if text[0] == "-" else 1
    digits = text.lstrip("+-").replace("_", "")
    if digits[:2] in ("0x", "0b", "0o"):
        return sign * int(digits, 0)
    base = 8 if version == "1.1" and digits[0] == "0" else 10
    try:
        return sign * int(digits, base)
    except ValueError:                  # Python limits very long decimal integers
        raise YamlError("the integer has too many digits") from None


def _tidy_row(text: str) -> str:
    """Clean the fields of a comma-separated row that a plain scalar holds."""
    return ",".join(field.strip('"') for field in text.split(","))


def construct_scalar(text: str, tag: str, version: str = "1.1") -> Any:
    """Return the None, bool, int, float or str that text stands for under tag.

    Raise YamlError when the text does not fit the tag or a number is out of range, and
    ValueError when the tag or the version is unknown.
    """
    _check_version(version)
    if tag == "str":
        return _tidy_row(text)
    if tag not in ("null", "bool", "int", "float"):
        raise ValueError(f"unknown tag {tag!r}")
    if resolve_tag(text, version) != tag:
        raise YamlError(f"{text!r} is not a valid {tag}")
    if tag == "null":
        return None
    if tag == "bool":
        return text.lower() == "true"
    if tag == "int":
        return _construct_int(text, version)
    number = float(text.replace("_", ""))
    if math.isinf(number):
        raise YamlError("the number is too large")
    return number


# ------------------------------------------- composer: flow collections

def _read_flow_node(text: str, pos: int, depth: int, version: str) -> tuple[Any, int]:
    """Read one flow node at pos. depth counts the collections already open."""
    char = text[pos:pos + 1]
    if char and char in "[{":
        if depth >= MAX_DEPTH:
            raise YamlError(f"more than {MAX_DEPTH} nested collections")
        if char == "[":
            return _read_flow_list(text, pos, depth + 1, version)
        return _read_flow_mapping(text, pos, depth + 1, version)
    if char and char in "'\"":
        return _read_quoted(text, pos)  # quoted text is never resolved
    plain = read_plain(text, pos, True)
    return construct_scalar(plain, resolve_tag(plain, version), version), pos + len(plain)


def _after_entry(text: str, pos: int, close: str) -> int:
    """Step over the comma after an entry, or stay on the closing bracket."""
    pos = _skip_blanks(text, pos)
    if text[pos:pos + 1] == ",":
        return _skip_blanks(text, pos + 1)
    if text[pos:pos + 1] != close:
        raise YamlError(f"expected ',' or '{close}' at column {pos + 1}")
    return pos


def _read_flow_list(text: str, pos: int, depth: int, version: str) -> tuple[list[Any], int]:
    items: list[Any] = []
    pos = _skip_blanks(text, pos + 1)
    if text[pos:pos + 1] == "]":
        return items, pos + 1
    while True:
        value = None
        if text[pos:pos + 1] not in (",", "]"):
            value, pos = _read_flow_node(text, pos, depth, version)
        items.append(value)
        pos = _skip_blanks(text, pos)
        if text[pos:pos + 1] == "]":
            return items, pos + 1
        pos = _after_entry(text, pos, "]")


def _read_flow_mapping(text: str, pos: int, depth: int,
                       version: str) -> tuple[dict[str, Any], int]:
    mapping: dict[str, Any] = {}
    pos = _skip_blanks(text, pos + 1)
    while text[pos:pos + 1] != "}":
        if text[pos:pos + 1] in ("'", '"'):
            key, pos = _read_quoted(text, pos)
        else:
            key = read_plain(text, pos, True)
            pos += len(key)
        if key in mapping:
            raise YamlError(f"duplicate key {key!r}")
        value = None
        pos = _skip_blanks(text, pos)
        if text[pos:pos + 1] == ":":
            pos = _skip_blanks(text, pos + 1)
            if text[pos:pos + 1] not in (",", "}"):
                value, pos = _read_flow_node(text, pos, depth, version)
        mapping[key] = value
        pos = _after_entry(text, pos, "}")
    return mapping, pos + 1


def read_flow(text: str, start: int, version: str = "1.1") -> tuple[Any, int]:
    """Return the flow node that begins at index start, and the index just past it.

    A flow node is a [...] list, a {...} mapping or one scalar inside such brackets.
    Raise YamlError for bad text, and ValueError when start is outside the text.
    """
    _check_start(text, start)
    _check_version(version)
    return _read_flow_node(text, start, 0, version)


# ------------------------------------------- composer: block collections

def _is_item(content: str, pos: int) -> bool:
    return content[pos:pos + 1] == "-" and _ends_token(content, pos + 1, False)


def _is_empty(content: str, pos: int) -> bool:
    """True when only a comment or nothing is left at pos, which follows a blank."""
    return pos == len(content) or content[pos] == "#"


def _split_key(content: str, pos: int) -> Optional[tuple[str, int]]:
    """Return the key at pos and the start of its value, or None without a key."""
    if content[pos] in "[{":
        return None
    if content[pos] in "'\"":
        key, end = _read_quoted(content, pos)
    else:
        key = read_plain(content, pos, False)
        end = pos + len(key)
    colon = _skip_blanks(content, end)
    if content[colon:colon + 1] != ":" or not _ends_token(content, colon + 1, False):
        return None
    return key, _skip_blanks(content, colon + 1)


class _Composer:
    """Builds the document from (indent, content) lines."""

    def __init__(self, version: str) -> None:
        self.version = version
        self.root: Any = None
        self.started = False
        # Open blocks from the outermost to the innermost: (indent, container).
        self.blocks: list[tuple[int, Any]] = []
        # The place that the last line left empty: (container, key, indent).
        self.slot: Optional[tuple[Any, Any, int]] = None

    def add_line(self, indent: int, content: str) -> None:
        pos = 0
        # Each pass handles one "- ". The rest of a line such as "- a: 1" is read as
        # a line of its own that starts at the column of "a".
        while _is_item(content, pos):
            items = self._block_for(indent + pos, list)
            items.append(None)
            self.slot = (items, len(items) - 1, indent + pos)
            pos = _skip_blanks(content, pos + 1)
            if _is_empty(content, pos):
                return
        pair = _split_key(content, pos)
        if pair is None:
            value = self._read_value(content, pos)
            if not self.started:
                self.root, self.started = value, True
            elif self.slot is not None and indent + pos > self.slot[2]:
                self._fill_slot(value)
            else:
                raise YamlError("expected 'key:' or '- item'")
            return
        key, value_start = pair
        mapping = self._block_for(indent + pos, dict)
        if key in mapping:
            raise YamlError(f"duplicate key {key!r}")
        mapping[key] = None
        self.slot = (mapping, key, indent + pos)
        if not _is_empty(content, value_start):
            self._fill_slot(self._read_value(content, value_start))

    def _read_value(self, content: str, pos: int) -> Any:
        if content[pos] in "[{'\"":
            value, end = _read_flow_node(content, pos, len(self.blocks), self.version)
        else:
            plain = read_plain(content, pos, False)
            value = construct_scalar(plain, resolve_tag(plain, self.version), self.version)
            end = pos + len(plain)
        rest = _skip_blanks(content, end)
        if rest < len(content) and (content[rest] != "#" or rest == end):
            raise YamlError(f"unexpected {content[rest]!r} after a value")
        return value

    def _fill_slot(self, value: Any) -> None:
        assert self.slot is not None
        container, key, _ = self.slot
        container[key] = value
        self.slot = None

    def _open(self, indent: int, kind: type) -> Any:
        if len(self.blocks) >= MAX_DEPTH:
            raise YamlError(f"more than {MAX_DEPTH} nested collections")
        child = kind()
        self.blocks.append((indent, child))
        return child

    def _block_for(self, indent: int, kind: type) -> Any:
        """Return the open container for this indent, or open a new one."""
        if self.slot is not None:
            holder, _, slot_indent = self.slot
            # A list may sit at the same indent as the key that owns it.
            if indent > slot_indent or (indent == slot_indent and kind is list
                                        and isinstance(holder, dict)):
                child = self._open(indent, kind)
                self._fill_slot(child)
                return child
            self.slot = None            # the missing value stays None
        elif not self.started:
            self.started = True
            self.root = self._open(indent, kind)
            return self.root
        while self.blocks and self.blocks[-1][0] > indent:
            self.blocks.pop()
        # A key ends a list that shares the indent of its owner key.
        if (kind is dict and len(self.blocks) > 1
                and self.blocks[-1][0] == self.blocks[-2][0] == indent
                and isinstance(self.blocks[-1][1], list)):
            self.blocks.pop()
        if not self.blocks or self.blocks[-1][0] != indent:
            raise YamlError("the indentation matches no open block")
        container = self.blocks[-1][1]
        if not isinstance(container, kind):
            raise YamlError("list items and keys are mixed in one block")
        return container


def load(text: str, version: str = "1.1") -> Any:
    """Return the nested dicts, lists and scalars that the YAML text describes.

    Return None when the text has no content. Raise YamlError with the line number for
    text outside the supported part, and ValueError when the version is unknown.
    """
    _check_version(version)
    composer = _Composer(version)
    text = text.removeprefix("\ufeff")   # a byte order mark is not part of the first key
    for number, raw in enumerate(text.split("\n"), start=1):
        line = raw.rstrip(" \t\r")
        content = line.lstrip(" ")
        body = content.lstrip("\t ")
        if not body or body[0] == "#":
            continue
        try:
            if content[0] == "\t":
                raise YamlError("a tab cannot be used for indentation")
            if line[:3] in ("---", "...") and _ends_token(line, 3, False):
                raise YamlError("document markers are not supported")
            composer.add_line(len(line) - len(content), content)
        except YamlError as error:
            raise YamlError(f"line {number}: {error}") from None
    return composer.root


# ----------------------------------------------------- variant: the writer

def _dump_text(text: str) -> str:
    """Write text without quotes only when every reader gets the same text back."""
    try:
        plain = (read_plain(text, 0, True) == text and text[:3] not in ("---", "...")
                 and all(resolve_tag(text, version) == "str" for version in _RULES)
                 and all(ord(c) >= 32 and not 127 <= ord(c) < 160 and c != "\ufeff"
                         for c in text))
    except YamlError:
        plain = False
    if plain:
        return text
    pieces = []
    for char in text:
        if char in '"\\':
            pieces.append("\\" + char)
        elif ord(char) < 32 or 127 <= ord(char) < 160:
            pieces.append(f"\\x{ord(char):02x}")
        else:
            pieces.append(char)
    return '"' + "".join(pieces) + '"'


def _dump_node(value: Any, depth: int) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):         # before int, because bool is an int in Python
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("the number is not finite")
        return repr(value)
    if isinstance(value, str):
        return _dump_text(value)
    if not isinstance(value, (list, dict)):
        raise ValueError(f"cannot write a {type(value).__name__}")
    if depth >= MAX_DEPTH:
        raise ValueError(f"more than {MAX_DEPTH} nested collections")
    if isinstance(value, list):
        return "[" + ", ".join(_dump_node(item, depth + 1) for item in value) + "]"
    if not all(isinstance(key, str) for key in value):
        raise ValueError("mapping keys must be strings")
    return "{" + ", ".join(f"{_dump_text(key)}: {_dump_node(item, depth + 1)}"
                           for key, item in value.items()) + "}"


def dump_flow(value: Any) -> str:
    """Return one line of YAML that load reads back as value under both versions.

    Raise ValueError for a value that is not made of None, bool, int, finite float, str,
    list and dict with string keys, or that nests deeper than MAX_DEPTH.
    """
    return _dump_node(value, 0)
