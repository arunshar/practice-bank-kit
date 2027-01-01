"""p117: expand a string in which count[content] means that content is repeated."""

# str.isdigit accepts digits outside ASCII, so the ten allowed digits are listed.
_DIGITS = frozenset("0123456789")
_LETTERS = frozenset("abcdefghijklmnopqrstuvwxyz")

# A token is ("text", letters), ("open", count) or ("close", 0).
_Token = tuple[str, str | int]


def decode_string(s: str) -> str:
    """Return s with every count[content] written out count times.

    Raise ValueError when s is not a string or breaks the format.
    """
    return _write_out(_parse(s))


def decoded_length(s: str) -> int:
    """Variant 1: return the number of characters in decode_string(s).

    This must also work when the decoded string is far too long to build.
    Raise ValueError when s is not a string or breaks the format.
    """
    total, _ = _measure(_parse(s))
    return total


def char_at(s: str, index: int) -> str:
    """Variant 2: return the character at a zero-based index of decode_string(s).

    This must also work when the decoded string is far too long to build.
    Raise ValueError when s breaks the format, when index is not an integer, or
    when index is negative or not smaller than the decoded length.
    """
    if isinstance(index, bool) or not isinstance(index, int):
        raise ValueError("the index must be an integer")
    tokens = _parse(s)
    total, groups = _measure(tokens)
    if not 0 <= index < total:
        raise ValueError("the index is outside the decoded string")
    position = 0
    while True:
        kind, value = tokens[position]
        if kind == "text":
            if index < len(value):
                return value[index]
            index -= len(value)
            position += 1
            continue
        # An "open" token. A "close" token is never reached, because the index is
        # smaller than one copy of the group once the walk steps inside.
        copy, after = groups[position]
        if index < copy * value:
            index %= copy
            position += 1
        else:
            index -= copy * value
            position = after


def decode_mixed(s: str) -> str:
    """Variant 3: return the decoded string when a count may also precede one letter.

    Raise ValueError when s is not a string or breaks the wider format.
    """
    return _write_out(_parse(s, letter_counts=True))


def _parse(s: str, letter_counts: bool = False) -> list[_Token]:
    """Split s into tokens and check the whole format."""
    if not isinstance(s, str):
        raise ValueError("the input must be a string")
    tokens: list[_Token] = []
    depth = 0
    i = 0
    while i < len(s):
        start = i
        if s[i] in _LETTERS:
            while i < len(s) and s[i] in _LETTERS:
                i += 1
            tokens.append(("text", s[start:i]))
        elif s[i] in _DIGITS:
            while i < len(s) and s[i] in _DIGITS:
                i += 1
            count = int(s[start:i])
            if count == 0:
                raise ValueError(f"the count at position {start} is 0")
            if i < len(s) and s[i] == "[":
                depth += 1
                tokens.append(("open", count))
            elif letter_counts and i < len(s) and s[i] in _LETTERS:
                tokens.append(("text", s[i] * count))
            else:
                raise ValueError(f"the count at position {start} repeats nothing")
            i += 1  # the bracket or the letter after the count
        elif s[i] == "]" and depth:
            depth -= 1
            tokens.append(("close", 0))
            i += 1
        else:
            raise ValueError(f"unexpected {s[i]!r} at position {i}")
    if depth:
        raise ValueError("a '[' is never closed")
    return tokens


def _write_out(tokens: list[_Token]) -> str:
    """Build the decoded string in one shared output list."""
    pieces: list[str] = []
    open_groups: list[tuple[int, int]] = []  # (where its output begins, its count)
    for kind, value in tokens:
        if kind == "text":
            pieces.append(value)
        elif kind == "open":
            open_groups.append((len(pieces), value))
        else:
            start, count = open_groups.pop()
            # One copy is already in place. An empty group is left alone, because
            # Python refuses to repeat even an empty list a huge number of times.
            if count > 1 and start < len(pieces):
                pieces.extend(pieces[start:] * (count - 1))
    return "".join(pieces)


def _measure(tokens: list[_Token]) -> tuple[int, dict[int, tuple[int, int]]]:
    """Return the decoded length, and two facts about each group.

    The dictionary maps the position of an "open" token to the length of one copy
    of its group and to the position just after its "close" token.
    """
    groups: dict[int, tuple[int, int]] = {}
    outer: list[tuple[int, int]] = []  # (open position, length before the group)
    length = 0
    for position, (kind, value) in enumerate(tokens):
        if kind == "text":
            length += len(value)
        elif kind == "open":
            outer.append((position, length))
            length = 0
        else:
            opened, before = outer.pop()
            groups[opened] = (length, position + 1)
            length = before + length * tokens[opened][1]
    return length, groups
