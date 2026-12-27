"""w024: expand a string in which a group can carry a repeat count after it.

The base form is (group){k}, and the classic form is k[group].
"""
from __future__ import annotations

from dataclasses import dataclass

# str.isdigit accepts digits outside ASCII, so the ten allowed digits are listed.
_DIGITS = frozenset("0123456789")
_MAX_COUNT_DIGITS = 4300  # Python's default limit for int()


def expand(text: str) -> str:
    """Return text with every (group){k} written out k times.

    A group with no count is written once, and a count of 0 removes the group.
    Raise ValueError when text is not a string or is malformed.
    """
    return _write_out(_parse_suffix(text))


def expand_prefix(text: str) -> str:
    """Return text with every k[group] written out k times.

    A bracketed group with no count is written once, and a count of 0 removes it.
    Raise ValueError when text is not a string or is malformed.
    """
    return _write_out(_parse_prefix(text))


def expanded_length(text: str) -> int:
    """Return the number of characters in expand(text).

    This must also work when the expanded string is far too long to build.
    Raise ValueError when text is not a string or is malformed.
    """
    total, _ = _measure(_parse_suffix(text))
    return total


def char_at(text: str, index: int) -> str:
    """Return the character at the zero-based index of expand(text).

    This must also work when the expanded string is far too long to build.
    Raise ValueError when text is malformed, when index is not an integer, or when
    index is negative or not smaller than the expanded length.
    """
    if not isinstance(index, int) or isinstance(index, bool):
        raise ValueError("the index must be an integer")
    tokens = _parse_suffix(text)
    total, unit = _measure(tokens)
    if not 0 <= index < total:
        raise ValueError("the index is outside the expanded string")

    position = 0
    while True:
        token = tokens[position]
        if token.kind == "text":
            if index < len(token.run):
                return token.run[index]
            index -= len(token.run)
            position += 1
            continue
        # The token opens a group. Its closing token is never reached, because
        # the index is smaller than one copy of the group once we step inside.
        whole = unit[position] * token.count
        if index < whole:
            index %= unit[position]
            position += 1
        else:
            index -= whole
            position = token.partner + 1


# Both parsers below build the same token list, so expansion, length and lookup
# share one implementation.
@dataclass
class _Token:
    kind: str  # "text", "open" or "close"
    run: str = ""  # the characters of a "text" token
    count: int = 1  # the repeat count, stored on both ends of a group
    partner: int = -1  # the position of the token at the other end of the group


def _parse_suffix(text: str) -> list[_Token]:
    """Tokenize (group){k} and check the whole string."""
    _check_string(text)
    tokens: list[_Token] = []
    open_positions: list[int] = []
    i = 0
    while i < len(text):
        char = text[i]
        if char == "(":
            open_positions.append(len(tokens))
            tokens.append(_Token("open"))
            i += 1
        elif char == ")":
            if not open_positions:
                raise ValueError(f"unmatched ')' at position {i}")
            i += 1
            count = 1
            if i < len(text) and text[i] == "{":
                end = _skip_digits(text, i + 1)
                if end == i + 1 or end == len(text) or text[end] != "}":
                    raise ValueError(f"bad repeat count at position {i}")
                count = _read_count(text[i + 1 : end])
                i = end + 1  # step past the closing brace
            _close_group(tokens, open_positions.pop(), count)
        elif char in "{}":
            raise ValueError(f"unexpected {char!r} at position {i}")
        else:
            start = i
            while i < len(text) and text[i] not in "(){}":
                i += 1
            tokens.append(_Token("text", run=text[start:i]))
    if open_positions:
        raise ValueError("a '(' is never closed")
    return tokens


def _parse_prefix(text: str) -> list[_Token]:
    """Tokenize k[group] and check the whole string."""
    _check_string(text)
    tokens: list[_Token] = []
    open_groups: list[tuple[int, int]] = []  # (token position, repeat count)
    i = 0
    while i < len(text):
        char = text[i]
        if char in _DIGITS or char == "[":
            end = _skip_digits(text, i)
            if end == len(text) or text[end] != "[":
                raise ValueError(f"the number at position {i} has no group")
            count = _read_count(text[i:end]) if end > i else 1
            open_groups.append((len(tokens), count))
            tokens.append(_Token("open"))
            i = end + 1
        elif char == "]":
            if not open_groups:
                raise ValueError(f"unmatched ']' at position {i}")
            _close_group(tokens, *open_groups.pop())
            i += 1
        else:
            start = i
            while i < len(text) and text[i] not in "[]" and text[i] not in _DIGITS:
                i += 1
            tokens.append(_Token("text", run=text[start:i]))
    if open_groups:
        raise ValueError("a '[' is never closed")
    return tokens


def _write_out(tokens: list[_Token]) -> str:
    """Build the expanded string in one shared output list."""
    pieces: list[str] = []
    starts: list[int] = []  # where the output of each open group begins
    position = 0
    while position < len(tokens):
        token = tokens[position]
        if token.kind == "text":
            pieces.append(token.run)
        elif token.kind == "open":
            if token.count == 0:
                position = token.partner  # skip work that would be thrown away
            else:
                starts.append(len(pieces))
        else:
            start = starts.pop()
            # One copy is already in place. An empty copy is left alone, because
            # Python refuses to repeat even an empty list a huge number of times.
            if token.count > 1 and start < len(pieces):
                pieces.extend(pieces[start:] * (token.count - 1))
        position += 1
    return "".join(pieces)


def _measure(tokens: list[_Token]) -> tuple[int, dict[int, int]]:
    """Return the full length, and the length of one copy of each group.

    The dictionary is keyed by the position of the token that opens the group.
    """
    unit: dict[int, int] = {}
    outer: list[int] = []  # lengths so far of the enclosing levels
    current = 0
    for token in tokens:
        if token.kind == "text":
            current += len(token.run)
        elif token.kind == "open":
            outer.append(current)
            current = 0
        else:
            unit[token.partner] = current
            current = outer.pop() + current * token.count
    return current, unit


def _close_group(tokens: list[_Token], opened: int, count: int) -> None:
    """Append the closing token and link both ends of the group."""
    tokens[opened].count = count
    tokens[opened].partner = len(tokens)
    tokens.append(_Token("close", count=count, partner=opened))


def _skip_digits(text: str, i: int) -> int:
    """Return the first position at or after i that is not an ASCII digit."""
    while i < len(text) and text[i] in _DIGITS:
        i += 1
    return i


def _read_count(digits: str) -> int:
    """Convert a run of ASCII digits. Leading zeros do not use up the limit."""
    digits = digits.lstrip("0")
    if len(digits) > _MAX_COUNT_DIGITS:
        raise ValueError(f"a repeat count has more than {_MAX_COUNT_DIGITS} digits")
    return int(digits or "0")


def _check_string(text: str) -> None:
    if not isinstance(text, str):
        raise ValueError("the input must be a string")
