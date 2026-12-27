"""Query nested maps with dotted paths that may hold wildcards."""

import re
from typing import Any, Dict, List, Tuple

_WILDCARD = "*"


def _split(data: Any, path: Any) -> List[str]:
    """Validate the arguments and return the segments of the path."""
    if not isinstance(data, dict):
        raise ValueError("data must be a dict")
    if not isinstance(path, str):
        raise ValueError("path must be a string")
    if path.startswith("."):
        path = path[1:]
    if not path:
        return []
    segments = path.split(".")
    if "" in segments:
        raise ValueError("path has an empty segment")
    return segments


def _select(data: Dict[str, Any], segments: List[str]) -> List[Any]:
    """Return every value that the segments reach, in document order."""
    current: List[Any] = [data]
    for segment in segments:
        # Scalars have no keys, so their branches end here.
        maps = [node for node in current if isinstance(node, dict)]
        if segment == _WILDCARD:
            current = [child for node in maps for child in node.values()]
        else:
            # The membership test keeps a defaultdict from adding an entry.
            current = [node[segment] for node in maps if segment in node]
    return current


def query(data: Dict[str, Any], path: str) -> Any:
    """Return what the dotted path reaches inside data, or None.

    One leading dot is optional, and a path without segments returns data. The
    segment * matches every key at its level. A last * returns the pairs of
    the reached object as a new dict. A * before the last segment makes the
    result a list. Return None when nothing matches. Raise ValueError when a
    segment is empty, path is not a string or data is not a dict.
    """
    segments = _split(data, path)
    ends_with_star = bool(segments) and segments[-1] == _WILDCARD
    # A last star changes the form of each match. It does not add a level.
    prefix = segments[:-1] if ends_with_star else segments

    matches = _select(data, prefix)
    if ends_with_star:
        matches = [dict(node) for node in matches
                   if isinstance(node, dict) and node]
    if not matches:
        return None
    # Only a star inside the prefix can lead to more than one match.
    return matches if _WILDCARD in prefix else matches[0]


def query_values(data: Dict[str, Any], path: str) -> List[Any]:
    """Return a flat list of every value that the path matches.

    The segment * matches every key at its level in every position, including
    the last one. Return an empty list when nothing matches. Raise ValueError
    in the same cases as query.
    """
    return _select(data, _split(data, path))


def query_pairs(
    data: Dict[str, Any], path: str
) -> List[Tuple[Tuple[str, ...], Any]]:
    """Return a (keys, value) tuple for every value that the path matches.

    The keys are the real keys from the top of data down to the value. The
    order and the matches are those of query_values. Return an empty list when
    nothing matches. Raise ValueError in the same cases as query.
    """
    current: List[Tuple[Tuple[str, ...], Any]] = [((), data)]
    for segment in _split(data, path):
        following: List[Tuple[Tuple[str, ...], Any]] = []
        for keys, node in current:
            if not isinstance(node, dict):
                continue
            if segment == _WILDCARD:
                following.extend((keys + (key,), child)
                                 for key, child in node.items())
            elif segment in node:
                following.append((keys + (segment,), node[segment]))
        current = following
    return current


# ---------------------------------------------------------------------------
# Variant 4: read the JSON text first.

_SPACE = re.compile(r"[ \t\r\n]*")
_NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?")
_HEX4 = re.compile(r"[0-9a-fA-F]{4}")
_ESCAPES = {'"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f",
            "n": "\n", "r": "\r", "t": "\t"}
_WORDS = (("true", True), ("false", False), ("null", None))


def _skip(text: str, pos: int) -> int:
    """Return the position of the next character that is not JSON space."""
    match = _SPACE.match(text, pos)
    return match.end() if match else pos


def _expect(text: str, pos: int, char: str) -> int:
    """Skip space, require char, and return the position after it."""
    pos = _skip(text, pos)
    if text[pos:pos + 1] != char:
        raise ValueError(f"expected {char!r} at position {pos}")
    return pos + 1


def _read_code_unit(text: str, pos: int) -> int:
    """Return the value of the four hex digits at pos."""
    match = _HEX4.match(text, pos)
    if not match:
        raise ValueError(f"expected four hex digits at position {pos}")
    return int(match.group(), 16)


def _read_string(text: str, pos: int) -> Tuple[str, int]:
    """Read a quoted string at pos. Return it and the position after it."""
    pos = _expect(text, pos, '"')
    chars: List[str] = []
    while pos < len(text):
        char = text[pos]
        if char == '"':
            return "".join(chars), pos + 1
        if char < " ":
            raise ValueError(f"raw control character at position {pos}")
        pos += 1
        if char != "\\":
            chars.append(char)
            continue
        escape = text[pos:pos + 1]
        pos += 1
        if escape == "u":
            code = _read_code_unit(text, pos)
            pos += 4
            # A high surrogate and a low surrogate form one character.
            if 0xD800 <= code <= 0xDBFF and text[pos:pos + 2] == "\\u":
                low = _read_code_unit(text, pos + 2)
                if 0xDC00 <= low <= 0xDFFF:
                    code = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00)
                    pos += 6
            chars.append(chr(code))
        elif escape in _ESCAPES:
            chars.append(_ESCAPES[escape])
        else:
            raise ValueError(f"bad escape at position {pos - 1}")
    raise ValueError("a string is never closed")


def _read_scalar(text: str, pos: int) -> Tuple[Any, int]:
    """Read a string, a number, true, false or null at pos."""
    if text[pos:pos + 1] == '"':
        return _read_string(text, pos)
    for word, value in _WORDS:
        if text.startswith(word, pos):
            return value, pos + len(word)
    match = _NUMBER.match(text, pos)
    if not match:
        raise ValueError(f"expected a value at position {pos}")
    is_float = match.group(1) or match.group(2)
    number = float(match.group()) if is_float else int(match.group())
    return number, match.end()


def parse_json(text: str) -> Dict[str, Any]:
    """Return the nested dicts that the text of one JSON object describes.

    Values may be strings, numbers, true, false, null and nested objects. The
    last value of a repeated key stays. Raise ValueError for malformed text,
    for an array, for a top level that is not an object, and for an argument
    that is not a string.
    """
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    pos = _expect(text, 0, "{")
    root: Dict[str, Any] = {}
    open_maps = [root]  # the innermost open object is last
    just_opened = True
    while open_maps:
        pos = _skip(text, pos)
        if just_opened and text[pos:pos + 1] == "}":
            open_maps.pop()
            pos += 1
        else:
            key, pos = _read_string(text, pos)
            pos = _skip(text, _expect(text, pos, ":"))
            if text[pos:pos + 1] == "{":
                child: Dict[str, Any] = {}
                open_maps[-1][key] = child
                open_maps.append(child)
                just_opened = True
                pos += 1
                continue
            open_maps[-1][key], pos = _read_scalar(text, pos)
        just_opened = False
        # A value has just ended. Close objects until a comma follows.
        while open_maps:
            pos = _skip(text, pos)
            if text[pos:pos + 1] == ",":
                pos += 1
                break
            pos = _expect(text, pos, "}")
            open_maps.pop()
    if _skip(text, pos) != len(text):
        raise ValueError(f"extra text at position {pos}")
    return root
