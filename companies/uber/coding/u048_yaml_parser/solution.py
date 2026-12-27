"""u048: a parser for a small YAML subset that prints one line of JSON."""

import json
import math
import re
import sys
from typing import Any, Optional

# An integer with more digits than this is rejected with ValueError.
MAX_INT_DIGITS = 4300

_INTEGER = re.compile(r"[-+]?[0-9]+")
_FLOAT = re.compile(r"[-+]?(?:[0-9]+\.[0-9]*|\.[0-9]+|[0-9]+(?=[eE]))(?:[eE][-+]?[0-9]+)?")
_WORDS = {"true": True, "false": False, "null": None, "~": None}
_ESCAPES = {'"': '"', "\\": "\\", "/": "/", "n": "\n", "t": "\t", "r": "\r"}


# ---------------------------------------------------------------- scalars

def _quoted_end(text: str, start: int) -> int:
    """Return the index just after the quote that closes the one at start."""
    quote = text[start]
    i = start + 1
    while i < len(text):
        if quote == '"' and text[i] == "\\":
            i += 2                      # an escaped character never closes
        elif text[i] != quote:
            i += 1
        elif quote == "'" and text[i + 1:i + 2] == "'":
            i += 2                      # '' is one literal quote
        else:
            return i + 1
    raise ValueError("unclosed quote")


def _unquote(token: str) -> str:
    """Decode a token that starts with a quote and must end with its partner."""
    if _quoted_end(token, 0) != len(token):
        raise ValueError("text after a closing quote")
    body = token[1:-1]
    if token[0] == "'":
        return body.replace("''", "'")
    pieces: list[str] = []
    i = 0
    while i < len(body):
        if body[i] != "\\":
            pieces.append(body[i])
            i += 1
        elif body[i + 1] in _ESCAPES:
            pieces.append(_ESCAPES[body[i + 1]])
            i += 2
        else:
            raise ValueError(f"unknown escape \\{body[i + 1]}")
    return "".join(pieces)


def parse_scalar(token: str) -> Any:
    """Return the str, int, float, bool or None that one scalar token stands for.

    Quoted tokens are always strings. Raise ValueError for a malformed quoted
    token or for an integer with more than MAX_INT_DIGITS digits.
    """
    if token[:1] in ("'", '"'):
        return _unquote(token)          # must come before every other rule
    if token in _WORDS:
        return _WORDS[token]
    if _INTEGER.fullmatch(token):
        if len(token.lstrip("+-")) > MAX_INT_DIGITS:
            raise ValueError("integer has too many digits")
        return int(token)
    if _FLOAT.fullmatch(token):
        number = float(token)
        if math.isfinite(number):       # JSON has no infinity
            return number
    return token


# ---------------------------------------------------------- line structure

def _is_item(content: str, pos: int) -> bool:
    """True when a list item starts at pos."""
    return content.startswith("- ", pos) or (
        pos == len(content) - 1 and content[pos] == "-")


def _skip_spaces(content: str, pos: int) -> int:
    while pos < len(content) and content[pos] == " ":
        pos += 1
    return pos


def _split_mapping(content: str, pos: int) -> Optional[tuple[str, int]]:
    """Split "key: value" at pos into (key, start of value).

    Return None when no key starts at pos. The value start equals
    len(content) when the value is missing.
    """
    if content[pos] in "'\"":
        end = _quoted_end(content, pos)
        colon = _skip_spaces(content, end)
        if content[colon:colon + 2] not in (":", ": "):
            return None
        return _unquote(content[pos:end]), _skip_spaces(content, colon + 1)
    colon = content.find(": ", pos)
    if colon == -1:
        if not content.endswith(":"):
            return None
        colon = len(content) - 1
    key = content[pos:colon].rstrip(" ")
    if not key:
        raise ValueError("empty key")
    return key, _skip_spaces(content, colon + 1)


def _without_comment(content: str) -> str:
    """Drop a trailing " # ..." that lies outside quotes."""
    pos = 0
    while _is_item(content, pos) and pos < len(content) - 1:
        pos = _skip_spaces(content, pos + 1)
    # At most two tokens can be quoted: the key and then the value.
    for _ in range(2):
        if pos < len(content) and content[pos] in "'\"":
            pos = _quoted_end(content, pos)
            gap = _skip_spaces(content, pos)
            if content[gap:gap + 2] != ": ":
                break
            pos = _skip_spaces(content, gap + 1)
        else:
            colon = content.find(": ", pos)
            mark = content.find(" #", max(pos - 1, 0))
            if colon == -1 or (mark != -1 and mark < colon):
                break
            pos = _skip_spaces(content, colon + 1)
    # Step back one place so that "key: # note" sees the space before "#".
    mark = content.find(" #", max(pos - 1, 0))
    return content if mark == -1 else content[:mark].rstrip(" \t")


class _Builder:
    """Builds the tree from (indent, content) lines without recursion."""

    def __init__(self) -> None:
        self.root: Any = None
        # Open blocks from the outermost to the innermost: (indent, container).
        self.blocks: list[tuple[int, Any]] = []
        # The place left empty by the last line: (container, key, indent).
        self.slot: Optional[tuple[Any, Any, int]] = None

    def add_line(self, indent: int, content: str) -> None:
        pos = 0
        # Each pass handles one "- ". A compact item such as "- a: 1" is read
        # as a line of its own that starts at the column of "a".
        while _is_item(content, pos):
            items = self._block_for(indent + pos, list)
            items.append(None)
            self.slot = (items, len(items) - 1, indent + pos)
            pos = _skip_spaces(content, pos + 1)
            if pos == len(content):
                return
        pair = _split_mapping(content, pos)
        if pair is None:
            if pos == 0:
                raise ValueError("expected 'key:' or '- item'")
            self._fill_slot(parse_scalar(content[pos:]))
            return
        key, value_start = pair
        mapping = self._block_for(indent + pos, dict)
        if key in mapping:
            raise ValueError(f"duplicate key {key!r}")
        mapping[key] = None
        self.slot = (mapping, key, indent + pos)
        if value_start < len(content):
            self._fill_slot(parse_scalar(content[value_start:]))

    def _fill_slot(self, value: Any) -> None:
        assert self.slot is not None
        container, key, _ = self.slot
        container[key] = value
        self.slot = None

    def _block_for(self, indent: int, kind: type) -> Any:
        """Return the open container for this indent, or open a new one."""
        if self.slot is not None:
            holder, _, slot_indent = self.slot
            # A list may sit at the same indent as the key that owns it.
            same_indent_list = (indent == slot_indent and kind is list
                                and isinstance(holder, dict))
            if indent > slot_indent or same_indent_list:
                child: Any = kind()
                self._fill_slot(child)
                self.blocks.append((indent, child))
                return child
            self.slot = None            # the missing value stays None
        elif not self.blocks and self.root is None:
            self.root = kind()
            self.blocks.append((indent, self.root))
            return self.root

        while self.blocks and self.blocks[-1][0] > indent:
            self.blocks.pop()
        # A key ends a list that shares the indent of its owner key.
        if (kind is dict and len(self.blocks) > 1
                and self.blocks[-1][0] == self.blocks[-2][0] == indent
                and isinstance(self.blocks[-1][1], list)):
            self.blocks.pop()
        if not self.blocks or self.blocks[-1][0] != indent:
            raise ValueError("indentation matches no open block")
        container = self.blocks[-1][1]
        if not isinstance(container, kind):
            raise ValueError("list items and keys are mixed in one block")
        return container


def parse_yaml(text: str, inline_comments: bool = False) -> Any:
    """Return the nested dicts, lists and scalars that the YAML text describes.

    Return None when the text has no content lines. When inline_comments is
    True, a "#" that follows a space outside quotes starts a comment. Raise
    ValueError with the line number when a line is outside the subset.
    """
    builder = _Builder()
    for number, raw in enumerate(text.split("\n"), start=1):
        line = raw.rstrip(" \t\r")
        body = line.lstrip(" \t")
        if not body or body[0] == "#":
            continue
        content = line.lstrip(" ")
        indent = len(line) - len(content)
        try:
            if content[0] == "\t":
                raise ValueError("tab in indentation")
            if inline_comments:
                content = _without_comment(content)
            builder.add_line(indent, content)
        except ValueError as error:
            raise ValueError(f"line {number}: {error}") from None
    return builder.root


# ----------------------------------------------------------------- output

def to_json(value: Any) -> str:
    """Return value as one line of JSON with sorted keys and no extra spaces.

    Non-ASCII characters are written as \\u escapes. Raise ValueError for a
    key that is not a string or for a float that is not finite.
    """
    pieces: list[str] = []
    # Pending work, last entry first: (True, ready text) or (False, a value).
    work: list[tuple[bool, Any]] = [(False, value)]
    while work:
        ready, item = work.pop()
        if ready:
            pieces.append(item)
        elif isinstance(item, dict):
            if not all(isinstance(key, str) for key in item):
                raise ValueError("object keys must be strings")
            work.append((True, "}"))
            keys = sorted(item)
            for i in range(len(keys) - 1, -1, -1):
                comma = "," if i else ""
                work.append((False, item[keys[i]]))
                work.append((True, comma + json.dumps(keys[i]) + ":"))
            work.append((True, "{"))
        elif isinstance(item, (list, tuple)):
            work.append((True, "]"))
            for i in range(len(item) - 1, -1, -1):
                work.append((False, item[i]))
                if i:
                    work.append((True, ","))
            work.append((True, "["))
        else:
            pieces.append(json.dumps(item, allow_nan=False))
    return "".join(pieces)


def yaml_to_json(text: str, inline_comments: bool = False) -> str:
    """Return the one-line JSON form of the YAML text."""
    return to_json(parse_yaml(text, inline_comments))


def main() -> None:
    """Read YAML from standard input and print its JSON line."""
    print(yaml_to_json(sys.stdin.read()))


if __name__ == "__main__":
    main()
