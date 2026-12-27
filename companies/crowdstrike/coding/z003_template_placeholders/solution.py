"""z003: replace {key} markers in a template with values from a dictionary.

A marker is "{", one or more characters that are not braces, then "}".
Anything else is literal text. A marker whose key is unknown stays unchanged.
"""

from __future__ import annotations

import re
from typing import Iterable, Iterator, List, Mapping, Set

# The group captures the key. A key holds no braces, so matches never overlap
# and each character is looked at a bounded number of times.
_MARKER = re.compile(r"\{([^{}]+)\}")
# One brace, or one run of text without braces.
_TOKEN = re.compile(r"[{}]|[^{}]+")


def replace_placeholders(template: str, replacements: Mapping[str, object]) -> str:
    """Return template with every known {key} marker replaced by str(value)."""

    def substitute(match: re.Match) -> str:
        key = match.group(1)
        # A function result is inserted as is, so backslashes in a value
        # are safe and the value is not searched again.
        return str(replacements[key]) if key in replacements else match.group(0)

    return _MARKER.sub(substitute, template)


def replace_placeholders_by_hand(
    template: str, replacements: Mapping[str, object]
) -> str:
    """Return the same result as replace_placeholders, without regular expressions."""
    pieces: List[str] = []
    copied = 0  # template[:copied] is already represented in pieces
    opened = -1  # index of the latest "{" that has no "}" yet, or -1
    for index, char in enumerate(template):
        if char == "{":
            opened = index
        elif char == "}" and opened >= 0:
            key = template[opened + 1 : index]
            if key and key in replacements:
                pieces.append(template[copied:opened])
                pieces.append(str(replacements[key]))
                copied = index + 1
            opened = -1
    pieces.append(template[copied:])
    return "".join(pieces)


class PreparedTemplate:
    """A template that can be filled many times."""

    def __init__(self, template: str) -> None:
        parts = _MARKER.split(template)
        self._literals = parts[0::2]  # always one more literal than keys
        self._keys = parts[1::2]

    def fill(self, replacements: Mapping[str, object]) -> str:
        """Return the template with every known marker replaced by str(value)."""
        pieces = [self._literals[0]]
        for key, literal in zip(self._keys, self._literals[1:]):
            if key in replacements:
                pieces.append(str(replacements[key]))
            else:
                pieces.append("{" + key + "}")
            pieces.append(literal)
        return "".join(pieces)


def prepare_template(template: str) -> PreparedTemplate:
    """Return an object whose fill(replacements) fills this template."""
    return PreparedTemplate(template)


def replace_in_chunks(
    chunks: Iterable[str], replacements: Mapping[str, object]
) -> Iterator[str]:
    """Yield strings that join to the filled form of the joined chunks."""
    longest = max(map(len, replacements), default=0)
    held: List[str] = []  # a possible marker: "{" plus the text seen after it
    held_length = 0  # characters held after the "{"
    for chunk in chunks:
        output: List[str] = []
        for match in _TOKEN.finditer(chunk):
            token = match.group(0)
            if token == "{":
                output.extend(held)  # the earlier "{" was literal text
                held, held_length = ["{"], 0
            elif not held:
                output.append(token)
            elif token == "}":
                key = "".join(held[1:])
                if key and key in replacements:
                    output.append(str(replacements[key]))
                else:
                    output.extend(held)
                    output.append("}")
                held = []
            else:
                held.append(token)
                held_length += len(token)
                if held_length > longest:  # too long to be any known key
                    output.extend(held)
                    held = []
        text = "".join(output)
        if text:
            yield text
    if held:
        yield "".join(held)


def expand_nested(
    template: str,
    replacements: Mapping[str, object],
    max_length: int = 1_000_000,
) -> str:
    """Return template with markers replaced, including markers inside values.

    Raise ValueError when a value depends on itself, or when an expanded text
    would be longer than max_length.
    """
    finished: dict = {}  # key -> fully expanded text
    active: Set[str] = set()  # keys that are waiting for other keys

    def fill(prepared: PreparedTemplate) -> str:
        length = sum(map(len, prepared._literals))
        for key in prepared._keys:
            length += len(finished[key]) if key in finished else len(key) + 2
        if length > max_length:  # checked before the large string is built
            raise ValueError("expanded text is longer than max_length")
        return prepared.fill(finished)

    root = PreparedTemplate(template)
    # An explicit stack, so a long chain of values cannot exceed Python's
    # recursion limit.
    stack = [key for key in root._keys if key in replacements]
    parsed: dict = {}
    while stack:
        key = stack[-1]
        if key in finished:
            stack.pop()
            continue
        if key not in parsed:
            parsed[key] = PreparedTemplate(str(replacements[key]))
        if key not in active:  # first visit: handle what it needs
            active.add(key)
            for needed in parsed[key]._keys:
                if needed in active:
                    raise ValueError(f"value of {needed!r} depends on itself")
                if needed in replacements and needed not in finished:
                    stack.append(needed)
        else:  # second visit: everything it needs is finished
            finished[key] = fill(parsed[key])
            active.remove(key)
            stack.pop()
    return fill(root)
