"""a069: Valid parentheses, with five practice variants."""

import sys
from typing import Dict, List

_OPENER_OF: Dict[str, str] = {")": "(", "]": "[", "}": "{"}
_OPENERS = frozenset(_OPENER_OF.values())
_BRACKETS = _OPENERS | frozenset(_OPENER_OF)
_ROUND = frozenset("()")


def _check(s: str, allowed: frozenset) -> None:
    """Raise ValueError unless s is a str made only of allowed characters."""
    if not isinstance(s, str):
        raise ValueError(f"expected a string, got {type(s).__name__}")
    for index, ch in enumerate(s):
        if ch not in allowed:
            raise ValueError(f"unexpected character {ch!r} at index {index}")


def is_valid(s: str) -> bool:
    """Return True if every bracket in s is matched by kind and in order.

    The empty string is valid. Raise ValueError if s is not a string or holds
    a character other than the six brackets.
    """
    _check(s, _BRACKETS)
    open_brackets: List[str] = []  # still unclosed, innermost last
    for ch in s:
        if ch in _OPENERS:
            open_brackets.append(ch)
        elif not open_brackets or open_brackets.pop() != _OPENER_OF[ch]:
            return False  # nothing to close, or the innermost kind differs
    return not open_brackets


def answer_line(line: str) -> str:
    """Return "true" or "false" for one input line.

    One trailing line ending is removed first. Raise ValueError if the rest is
    not a valid argument for is_valid.
    """
    if not isinstance(line, str):
        raise ValueError(f"expected a string, got {type(line).__name__}")
    if line.endswith("\n"):
        line = line[:-1]
        if line.endswith("\r"):
            line = line[:-1]
    return "true" if is_valid(line) else "false"


def first_problem_index(s: str) -> int:
    """Return the 0-based index of the bracket to report, or -1 if s is valid.

    The first closing bracket that breaks the rules is reported. If there is
    none, the leftmost opening bracket that never closes is reported. Raise
    ValueError for the same inputs as is_valid.
    """
    _check(s, _BRACKETS)
    open_positions: List[int] = []  # indices of unclosed openers, in order
    for index, ch in enumerate(s):
        if ch in _OPENERS:
            open_positions.append(index)
        elif not open_positions or s[open_positions.pop()] != _OPENER_OF[ch]:
            return index
    return open_positions[0] if open_positions else -1


def is_valid_in_text(text: str) -> bool:
    """Return True if the brackets in text are valid, skipping other characters.

    Text without brackets is valid. Raise ValueError if text is not a string.
    """
    if not isinstance(text, str):
        raise ValueError(f"expected a string, got {type(text).__name__}")
    return is_valid("".join(ch for ch in text if ch in _BRACKETS))


def is_valid_round(s: str) -> bool:
    """Return True if s, made only of ( and ), is valid.

    Raise ValueError if s is not a string or holds any other character.
    """
    _check(s, _ROUND)
    depth = 0  # number of openers still unclosed
    for ch in s:
        depth += 1 if ch == "(" else -1
        if depth < 0:
            return False
    return depth == 0


def is_valid_fixed_memory(s: str) -> bool:
    """Return the same answer as is_valid, keeping only a few simple variables.

    Raise ValueError for the same inputs as is_valid.
    """
    _check(s, _BRACKETS)
    # First pass: treat all kinds alike and check the nesting depth.
    depth = 0
    for ch in s:
        depth += 1 if ch in _OPENERS else -1
        if depth < 0:
            return False
    if depth != 0:
        return False
    # The depth check guarantees that each closer has a partner on its left.
    # Walk back to that partner and compare kinds.
    for index, ch in enumerate(s):
        if ch in _OPENERS:
            continue
        partner = index - 1
        unmatched = 1  # closers seen so far that still need an opener
        while True:
            unmatched += -1 if s[partner] in _OPENERS else 1
            if unmatched == 0:
                break
            partner -= 1
        if s[partner] != _OPENER_OF[ch]:
            return False
    return True


class BracketStream:
    """A checker for a bracket string that arrives in chunks."""

    def __init__(self) -> None:
        """Start with the empty string."""
        self._open: List[str] = []
        self._broken = False

    def feed(self, chunk: str) -> bool:
        """Add chunk to the text and return True if it can still become valid.

        Once the answer is False, it stays False. Raise ValueError and change
        nothing if chunk is not a valid argument for is_valid.
        """
        _check(chunk, _BRACKETS)  # check first, so an error changes nothing
        if self._broken:
            return False
        for ch in chunk:
            if ch in _OPENERS:
                self._open.append(ch)
            elif not self._open or self._open.pop() != _OPENER_OF[ch]:
                self._broken = True
                self._open.clear()  # the content no longer matters
                return False
        return True

    def is_complete(self) -> bool:
        """Return True if the whole text received so far is valid."""
        return not self._broken and not self._open


if __name__ == "__main__":
    print(answer_line(sys.stdin.readline()))
