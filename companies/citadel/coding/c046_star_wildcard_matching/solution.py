"""Match a whole text against a pattern in which the star is special."""

from __future__ import annotations

from functools import lru_cache

STAR = "*"
ANY_ONE = "?"
DOT = "."
FIRST_VERSION_LIMIT = 400  # the longest len(text) + len(pattern) that matches_first takes
ESCAPE = "\\"


def _check_strings(text: str, pattern: str) -> None:
    if not isinstance(text, str) or not isinstance(pattern, str):
        raise ValueError("text and pattern must both be strings")


def matches_first(text: str, pattern: str) -> bool:
    """Return the same answer as matches(text, pattern), for short inputs.

    Raise ValueError when an argument is not a string, or when the two lengths
    add up to more than FIRST_VERSION_LIMIT.
    """
    _check_strings(text, pattern)
    if len(text) + len(pattern) > FIRST_VERSION_LIMIT:
        raise ValueError("the inputs are too long for the recursive version")

    # Memoized recursion. Each call moves one index forward, so the depth is at
    # most len(text) + len(pattern), which the limit above keeps small.
    @lru_cache(maxsize=None)
    def go(t: int, p: int) -> bool:
        if p == len(pattern):
            return t == len(text)
        if pattern[p] == STAR:
            # The star covers nothing more, or it takes one more character.
            return go(t, p + 1) or (t < len(text) and go(t + 1, p))
        return t < len(text) and text[t] == pattern[p] and go(t + 1, p + 1)

    return go(0, 0)


def matches(text: str, pattern: str) -> bool:
    """Return True when pattern describes the whole text, and False otherwise.

    A star stands for any run of characters, including an empty run. Every
    other character stands for itself. Raise ValueError when an argument is
    not a string.
    """
    _check_strings(text, pattern)
    t = p = 0
    last_star = -1  # index of the newest star in the pattern, -1 before the first
    resume = 0  # where the text after that star's run currently begins

    while t < len(text):
        # The star test comes first, because the text may contain a star too.
        if p < len(pattern) and pattern[p] == STAR:
            last_star = p
            resume = t  # the star starts with an empty run
            p += 1
        elif p < len(pattern) and pattern[p] == text[t]:
            t += 1
            p += 1
        elif last_star != -1:
            # Mismatch: the newest star takes one more character, then retry.
            resume += 1
            t = resume
            p = last_star + 1
        else:
            return False

    # The text is used up, so only stars may be left.
    while p < len(pattern) and pattern[p] == STAR:
        p += 1
    return p == len(pattern)


def _border_lengths(piece: str) -> list[int]:
    """For each prefix, the length of its longest proper prefix that is a suffix."""
    borders = [0] * len(piece)
    length = 0
    for i in range(1, len(piece)):
        while length and piece[i] != piece[length]:
            length = borders[length - 1]
        if piece[i] == piece[length]:
            length += 1
        borders[i] = length
    return borders


def _find_end(text: str, piece: str, start: int, stop: int) -> int:
    """Index just past the first copy of piece inside text[start:stop], or -1."""
    borders = _border_lengths(piece)
    length = 0  # how many characters of piece match right now
    for i in range(start, stop):
        while length and text[i] != piece[length]:
            length = borders[length - 1]
        if text[i] == piece[length]:
            length += 1
        if length == len(piece):
            return i + 1
    return -1


def matches_fast(text: str, pattern: str) -> bool:
    """Return the same answer as matches(text, pattern).

    This version must stay fast on long repetitive inputs. Raise ValueError
    when an argument is not a string.
    """
    _check_strings(text, pattern)
    pieces = pattern.split(STAR)
    if len(pieces) == 1:
        return text == pattern

    first, last = pieces[0], pieces[-1]
    # The first and last pieces are fixed at the two ends and may not overlap.
    if len(text) < len(first) + len(last):
        return False
    if not text.startswith(first) or not text.endswith(last):
        return False

    position = len(first)
    stop = len(text) - len(last)
    for piece in pieces[1:-1]:
        if piece:  # an empty piece comes from two stars in a row
            position = _find_end(text, piece, position, stop)
            if position == -1:
                return False
    return True


def matches_repeat(text: str, pattern: str) -> bool:
    """Return True when pattern describes the whole text, and False otherwise.

    A star means zero or more copies of the character just before it. Every
    other character stands for itself. Raise ValueError when an argument is
    not a string, or when a star is first or directly follows another star.
    """
    _check_strings(text, pattern)
    return _match_repeating(text, pattern, any_one=None)


def matches_regex(text: str, pattern: str) -> bool:
    """Return True when pattern describes the whole text, and False otherwise.

    A dot stands for exactly one character. A star means zero or more copies of
    the item just before it, which is a character or a dot. Every other
    character stands for itself. Raise ValueError when an argument is not a
    string, or when a star is first or directly follows another star.
    """
    _check_strings(text, pattern)
    return _match_repeating(text, pattern, any_one=DOT)


def _match_repeating(text: str, pattern: str, any_one: str | None) -> bool:
    """Row DP shared by the two repeating-star variants."""
    items: list[tuple[str, bool]] = []  # (character, may it repeat)
    for i, char in enumerate(pattern):
        if char != STAR:
            items.append((char, False))
        elif i == 0 or pattern[i - 1] == STAR:
            raise ValueError(f"the star at index {i} has no character to repeat")
        else:
            items[-1] = (items[-1][0], True)

    # reach[j] is True when the text read so far matches the first j items.
    reach = [True]
    for _, repeats in items:
        reach.append(reach[-1] and repeats)

    for char in text:
        nxt = [False]
        for j, (wanted, repeats) in enumerate(items):
            if repeats:
                # Use zero copies of this item, or add one more copy.
                nxt.append(nxt[j] or (reach[j + 1] and (wanted == char or wanted == any_one)))
            else:
                nxt.append(reach[j] and (wanted == char or wanted == any_one))
        reach = nxt
    return reach[-1]


def matches_extended(text: str, pattern: str) -> bool:
    """Return True when pattern describes the whole text, and False otherwise.

    A star stands for any run of characters, including an empty run. A
    question mark stands for exactly one character. A backslash makes the next
    pattern character stand for itself. Raise ValueError when an argument is
    not a string, or when the pattern ends with a backslash that has no
    character after it.
    """
    _check_strings(text, pattern)
    i = 0
    while i < len(pattern):
        i += 2 if pattern[i] == ESCAPE else 1
    if i > len(pattern):
        raise ValueError("the pattern ends with an unfinished escape")

    t = p = 0
    last_star = -1
    resume = 0
    while t < len(text):
        symbol = pattern[p] if p < len(pattern) else ""
        if symbol == STAR:
            last_star, resume = p, t
            p += 1
            continue
        if symbol == ESCAPE:
            width, fits = 2, pattern[p + 1] == text[t]
        else:
            width, fits = 1, symbol == ANY_ONE or symbol == text[t]
        if fits:
            t += 1
            p += width
        elif last_star != -1:
            resume += 1
            t = resume
            p = last_star + 1
        else:
            return False

    while p < len(pattern) and pattern[p] == STAR:
        p += 1
    return p == len(pattern)
