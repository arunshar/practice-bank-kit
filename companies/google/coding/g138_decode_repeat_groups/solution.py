"""g138: decode strings with nested repeat groups, as k[group] and as (group){k}."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass

# str.isdigit accepts digits outside ASCII, so the ten allowed digits are listed.
_DIGITS = frozenset("0123456789")
_MAX_COUNT_DIGITS = 4300  # Python's default limit for int()


# ---------------------------------------------------------------------------
# Public functions.
# ---------------------------------------------------------------------------


def decode(text: str, brackets: str = "[]") -> str:
    """Return text with every k[group] written out k times.

    A group with no count is written once, and a count of 0 removes the group.
    `brackets` holds the opening and the closing character of a group. Raise
    ValueError when text is not a string or is malformed.
    """
    if (not isinstance(brackets, str) or len(brackets) != 2
            or brackets[0] == brackets[1] or _DIGITS & set(brackets)):
        raise ValueError("brackets must be two different characters that are not digits")
    return _write_out(_parse_prefix(text, *brackets))


def decode_suffix(text: str) -> str:
    """Return text with every (group){k} written out k times.

    A group with no count is written once, and a count of 0 removes the group.
    Raise ValueError when text is not a string or is malformed.
    """
    return _write_out(_parse_suffix(text))


def decode_escaped(text: str) -> str:
    """Return text with every k[group] written out k times, where \\ protects a character.

    The character after a backslash is an ordinary letter, even when it is a
    bracket, a digit or another backslash. Raise ValueError when text is not a
    string or is malformed, for example when it ends with a lone backslash.
    """
    return _write_out(_parse_prefix(text, "[", "]", escapes=True))


def decoded_length(text: str) -> int:
    """Return the number of characters in decode(text).

    This also works when the decoded string is far too long to build. Raise
    ValueError when text is not a string or is malformed.
    """
    total, _ = _measure(_parse_prefix(text, "[", "]"))
    return total


def decode_chunks(chunks: Iterable[str]) -> Iterator[str]:
    """Yield the pieces of decode(text), where text is the chunks joined together.

    No piece is empty. A chunk may end anywhere, also inside a number. Malformed
    input raises ValueError during the iteration, after the pieces before it.
    """
    group: list[str] = []  # the characters of the open outermost group
    depth = 0
    for chunk in chunks:
        _check_string(chunk)
        literal_start = 0  # start of the plain text that is not yielded yet
        for i, char in enumerate(chunk):
            if not group and char not in _DIGITS and char not in "[]":
                continue
            if not group and i > literal_start:
                yield chunk[literal_start:i]
            group.append(char)
            literal_start = i + 1
            if char == "[":
                depth += 1
            elif char == "]":
                depth -= 1
            # A number is still open here only when its group has not begun.
            if depth <= 0 and char not in _DIGITS:
                yield from _replay(_parse_prefix("".join(group), "[", "]"))
                group.clear()
                depth = 0
        if literal_start < len(chunk):
            yield chunk[literal_start:]
    if group:
        raise ValueError("the input ends inside a group or after a number")


def encode_shortest(text: str) -> str:
    """Return a shortest string that decode turns back into text.

    The result is text itself when no shorter form exists. Raise ValueError when
    text is not a string, or when it holds a bracket or an ASCII digit.
    """
    _check_string(text)
    if any(char in "[]" or char in _DIGITS for char in text):
        raise ValueError("the text must not hold brackets or digits")
    n = len(text)
    # same[i][j] is the length of the longest common start of text[i:] and text[j:].
    same = [[0] * (n + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(n - 1, i, -1):
            if text[i] == text[j]:
                same[i][j] = same[i + 1][j + 1] + 1

    best = [[""] * (n + 1) for _ in range(n + 1)]  # best[i][j] encodes text[i:j]
    for size in range(1, n + 1):
        for i in range(n - size + 1):
            j = i + size
            found = text[i:j]
            for period in range(1, size // 2 + 1):
                # text[i:j] repeats with this period when it matches its own shift.
                if size % period == 0 and same[i][i + period] >= size - period:
                    group = f"{size // period}[{best[i][i + period]}]"
                    if len(group) < len(found):
                        found = group
            length, split = min(((len(best[i][m]) + len(best[m][j]), m)
                                 for m in range(i + 1, j)), default=(size, i))
            if length < len(found):
                found = best[i][split] + best[split][j]
            best[i][j] = found
    return best[0][n]


# ---------------------------------------------------------------------------
# Both parsers build the same token list, so the rest of the code is shared.
# ---------------------------------------------------------------------------


@dataclass
class _Token:
    kind: str  # "text", "open" or "close"
    run: str = ""  # the characters of a "text" token
    count: int = 1  # the repeat count, stored on both ends of a group
    partner: int = -1  # the position of the token at the other end of the group


def _parse_prefix(text: str, opener: str, closer: str, escapes: bool = False) -> list[_Token]:
    """Split k[group] text into tokens, and check the whole string."""
    _check_string(text)
    tokens: list[_Token] = []
    open_groups: list[tuple[int, int]] = []  # (token position, repeat count)
    i = 0
    while i < len(text):
        char = text[i]
        if char in _DIGITS or char == opener:
            end = _skip_digits(text, i)
            if end == len(text) or text[end] != opener:
                raise ValueError(f"the number at position {i} has no group")
            count = _read_count(text[i:end]) if end > i else 1
            open_groups.append((len(tokens), count))
            tokens.append(_Token("open"))
            i = end + 1
        elif char == closer:
            if not open_groups:
                raise ValueError(f"unmatched {closer!r} at position {i}")
            _close_group(tokens, *open_groups.pop())
            i += 1
        else:
            run = []
            while i < len(text) and text[i] not in (opener, closer) and text[i] not in _DIGITS:
                if escapes and text[i] == "\\":
                    i += 1  # the next character is taken as it is
                    if i == len(text):
                        raise ValueError("the text ends with a lone backslash")
                run.append(text[i])
                i += 1
            tokens.append(_Token("text", run="".join(run)))
    if open_groups:
        raise ValueError(f"a {opener!r} is never closed")
    return tokens


def _parse_suffix(text: str) -> list[_Token]:
    """Split (group){k} text into tokens, and check the whole string."""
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
                count = _read_count(text[i + 1:end])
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


def _write_out(tokens: list[_Token]) -> str:
    """Build the whole decoded string in one shared output list."""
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


def _replay(tokens: list[_Token]) -> Iterator[str]:
    """Yield the decoded text piece by piece, and store no output."""
    tokens = _without_silent_groups(tokens)
    copies_left: list[int] = []  # one number for each open group
    position = 0
    while position < len(tokens):
        token = tokens[position]
        if token.kind == "text":
            yield token.run
        elif token.kind == "open":
            copies_left.append(token.count)
        else:
            copies_left[-1] -= 1
            if copies_left[-1] > 0:
                position = token.partner  # go back to the start of the group
            else:
                copies_left.pop()
        position += 1


def _without_silent_groups(tokens: list[_Token]) -> list[_Token]:
    """Copy the tokens, but leave out every group that writes nothing.

    Such a group could loop for a very long time, or cost time in each copy of
    the group around it.
    """
    _, unit = _measure(tokens)
    kept: list[_Token] = []
    opened: list[int] = []
    position = 0
    while position < len(tokens):
        token = tokens[position]
        if token.kind == "text":
            kept.append(token)
        elif token.kind == "close":
            _close_group(kept, opened.pop(), token.count)
        elif token.count == 0 or unit[position] == 0:
            position = token.partner
        else:
            opened.append(len(kept))
            kept.append(_Token("open"))
        position += 1
    return kept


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


def _check_string(text: object) -> None:
    if not isinstance(text, str):
        raise ValueError("the input must be a string")
