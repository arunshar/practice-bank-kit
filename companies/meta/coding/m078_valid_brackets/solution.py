"""m078: check whether brackets are balanced, with four variants."""

from typing import Dict, List, Mapping, Optional

_CLOSER_FOR: Dict[str, str] = {"(": ")", "[": "]", "{": "}"}
_ALL_BRACKETS = frozenset("()[]{}")
_ROUND_BRACKETS = frozenset("()")


def _require_only(text: str, allowed: frozenset) -> None:
    """Raise ValueError if text holds a character outside allowed."""
    for index, char in enumerate(text):
        if char not in allowed:
            raise ValueError(f"unexpected character {char!r} at index {index}")


def is_balanced(s: str) -> bool:
    """Return True if every bracket in s is matched by type and order.

    Raise ValueError if s holds anything except the characters ()[]{}.
    """
    return first_break_index(s) is None


def first_break_index(s: str) -> Optional[int]:
    """Return None if s is balanced, or else the index where it breaks.

    The index is the smallest i such that nothing added after s[0..i] could
    make it balanced. Return len(s) if s only lacks closing brackets.
    Raise ValueError if s holds anything except the characters ()[]{}.
    """
    _require_only(s, _ALL_BRACKETS)
    # The stack holds the closers that are still owed. The next one is on top.
    owed: List[str] = []
    for index, char in enumerate(s):
        if char in _CLOSER_FOR:
            owed.append(_CLOSER_FOR[char])
        elif not owed or owed.pop() != char:
            return index
    return len(s) if owed else None


def is_text_balanced(text: str, pairs: Mapping[str, str]) -> bool:
    """Return True if the brackets listed in pairs are balanced in text.

    pairs maps each opening character to its closing character. Characters
    that are not in pairs are skipped. Raise ValueError if a key or value is
    not one character, or if any character appears twice in pairs.
    """
    symbols = list(pairs.keys()) + list(pairs.values())
    if any(not isinstance(symbol, str) or len(symbol) != 1 for symbol in symbols):
        raise ValueError("every bracket must be exactly one character")
    if len(set(symbols)) != len(symbols):
        raise ValueError("every bracket character must be distinct")

    closers = set(pairs.values())
    owed: List[str] = []
    for char in text:
        if char in pairs:
            owed.append(pairs[char])
        elif char in closers and (not owed or owed.pop() != char):
            return False
    return not owed


def is_round_balanced(s: str) -> bool:
    """Return True if s, which holds only ( and ), is balanced.

    Raise ValueError if s holds any other character.
    """
    _require_only(s, _ROUND_BRACKETS)
    # With one type, all owed closers are equal, so their count is enough.
    depth = 0
    for char in s:
        depth += 1 if char == "(" else -1
        if depth < 0:
            return False
    return depth == 0


class BracketChecker:
    """Check a bracket string that arrives in pieces."""

    def __init__(self) -> None:
        """Start with an empty text, which is balanced."""
        self._owed: List[str] = []
        self._broken = False

    def feed(self, chunk: str) -> bool:
        """Add chunk to the text and return True if it can still be completed.

        Raise ValueError if chunk holds anything except the characters
        ()[]{}. In that case the text stays as it was before the call.
        """
        _require_only(chunk, _ALL_BRACKETS)
        if self._broken:
            return False
        for char in chunk:
            if char in _CLOSER_FOR:
                self._owed.append(_CLOSER_FOR[char])
            elif not self._owed or self._owed.pop() != char:
                self._broken = True
                self._owed.clear()  # The old state is no longer needed.
                return False
        return True

    def is_balanced(self) -> bool:
        """Return True if the text received so far is balanced."""
        return not self._broken and not self._owed
