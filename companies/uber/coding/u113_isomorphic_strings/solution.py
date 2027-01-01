"""u113: do two strings match under a one-to-one replacement of characters?"""

from collections.abc import Sequence


def is_isomorphic(s: str, t: str) -> bool:
    """Return True when a one-to-one replacement of characters turns s into t.

    Strings of different lengths give False.
    """
    if len(s) != len(t):
        return False
    forward: dict[str, str] = {}
    backward: dict[str, str] = {}
    for a, b in zip(s, t):
        # setdefault stores the partner on first use and returns the stored one.
        if forward.setdefault(a, b) != b or backward.setdefault(b, a) != a:
            return False
    return True


def is_isomorphic_alternative(s: str, t: str) -> bool:
    """Alternative: Return the same result as is_isomorphic, found in a second way."""
    if len(s) != len(t):
        return False
    last_in_s: dict[str, int] = {}
    last_in_t: dict[str, int] = {}
    for i, (a, b) in enumerate(zip(s, t)):
        # -1 means "not seen yet". A default of 0 would look like index 0.
        if last_in_s.get(a, -1) != last_in_t.get(b, -1):
            return False
        last_in_s[a] = last_in_t[b] = i
    return True


def _shape(word: str) -> tuple[int, ...]:
    """Replace each character by the number of different characters before its first use."""
    numbers: dict[str, int] = {}
    return tuple(numbers.setdefault(char, len(numbers)) for char in word)


def group_isomorphic(words: Sequence[str]) -> list[list[str]]:
    """Variant 1: Return the words in groups, where the words of a group are isomorphic.

    Groups come in the order of their first word, and words keep their input order.
    """
    groups: dict[tuple[int, ...], list[str]] = {}
    for word in words:
        groups.setdefault(_shape(word), []).append(word)
    return list(groups.values())


def matches_pattern(pattern: str, words: Sequence[str]) -> bool:
    """Variant 2: Return True when each character of pattern stands for its own word.

    A pattern and a list of different lengths give False.
    """
    if len(pattern) != len(words):
        return False
    word_of: dict[str, str] = {}
    used: set[str] = set()
    for char, word in zip(pattern, words):
        if char in word_of:
            if word_of[char] != word:
                return False
        elif word in used:  # another character already stands for this word
            return False
        else:
            word_of[char] = word
            used.add(word)
    return True
