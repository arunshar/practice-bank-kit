"""b067: smallest string whose windows follow a T/F pattern.

smallest_string            base question, greedy over windows, O(n * m)
smallest_string_linear     follow-up 2: the same answer in O(n + m) with a prefix function
smallest_string_wildcard   variant 1: '?' in the pattern leaves that window unconstrained
follows_pattern            follow-up 3: check a proposed answer in O(n + m)

Here n = len(pattern) and m = len(word). pattern[i] talks about the window of length m
that starts at index i of the answer, and the answer has length n + m - 1.
An empty string means that no answer exists. Every function is iterative.
"""
from __future__ import annotations

from string import ascii_lowercase
from typing import Optional


def _validate(pattern: str, word: str, alphabet: str, marks: str) -> None:
    """Raise ValueError when an input breaks the rules in question.md."""
    if not pattern:
        raise ValueError("pattern must not be empty")
    if not word:
        raise ValueError("word must not be empty")
    if any(mark not in marks for mark in pattern):
        raise ValueError(f"pattern may use only the characters {marks!r}")
    if not alphabet or len(set(alphabet)) != len(alphabet):
        raise ValueError("alphabet must hold at least one letter and no repeats")
    if not set(word) <= set(alphabet):
        raise ValueError("word uses a letter outside the alphabet")


def _greedy(pattern: str, word: str, alphabet: str) -> str:
    """Two passes over the windows. Windows marked '?' are never checked."""
    m = len(word)
    total = len(pattern) + m - 1
    slots: list[Optional[str]] = [None] * total  # None means that no 'T' fixes it

    # Pass 1: every 'T' writes the word. Two of them may disagree.
    for start, mark in enumerate(pattern):
        if mark == "T":
            for offset, letter in enumerate(word):
                if slots[start + offset] not in (None, letter):
                    return ""
                slots[start + offset] = letter

    # last_free[j] is the largest free index that is <= j, or -1.
    last_free = [-1] * total
    latest = -1
    for index, letter in enumerate(slots):
        if letter is None:
            latest = index
        last_free[index] = latest

    # Free cells start with the smallest letter.
    text = [alphabet[0] if letter is None else letter for letter in slots]

    # Pass 2: break each forbidden match at the last free cell of its window.
    target = list(word)
    for start, mark in enumerate(pattern):
        if mark == "F" and text[start:start + m] == target:
            cell = last_free[start + m - 1]
            if cell < start or len(alphabet) == 1:
                return ""
            text[cell] = alphabet[1]
    return "".join(text)


def smallest_string(pattern: str, word: str, alphabet: str = ascii_lowercase) -> str:
    """Return the smallest valid string, or "" when there is none.

    `alphabet` lists the allowed letters from smallest to largest.
    """
    _validate(pattern, word, alphabet, "TF")
    return _greedy(pattern, word, alphabet)


def smallest_string_wildcard(
    pattern: str, word: str, alphabet: str = ascii_lowercase
) -> str:
    """Like smallest_string, but '?' puts no condition on its window."""
    _validate(pattern, word, alphabet, "TF?")
    return _greedy(pattern, word, alphabet)


def _prefix_function(word: str) -> list[int]:
    """border[k] is the longest proper border of word[:k], for 0 <= k <= len(word).

    A border is a string that is both a prefix and a suffix.
    """
    border = [0] * (len(word) + 1)
    length = 0
    for index in range(1, len(word)):
        while length and word[index] != word[length]:
            length = border[length]
        if word[index] == word[length]:
            length += 1
        border[index + 1] = length
    return border


def _advance(state: int, letter: str, word: str, border: list[int]) -> int:
    """Longest prefix of word that ends at the new letter (the KMP step)."""
    if state == len(word):
        state = border[state]
    while state and word[state] != letter:
        state = border[state]
    return state + 1 if word[state] == letter else 0


def smallest_string_linear(
    pattern: str, word: str, alphabet: str = ascii_lowercase
) -> str:
    """Same result as smallest_string in O(n + m) time and space."""
    _validate(pattern, word, alphabet, "TF")
    m = len(word)
    total = len(pattern) + m - 1
    border = _prefix_function(word)

    # is_border[k]: do the first k and the last k letters of word agree?
    is_border = [False] * (m + 1)
    length = m
    while length:
        is_border[length] = True
        length = border[length]
    is_border[0] = True

    # Pass 1: neighboring 'T' windows agree exactly when the overlap is a border.
    slots: list[Optional[str]] = [None] * total
    filled_to = 0  # first index after the latest 'T' window
    for start, mark in enumerate(pattern):
        if mark == "T":
            overlap = max(0, filled_to - start)
            if not is_border[overlap]:
                return ""
            for offset in range(overlap, m):
                slots[start + offset] = word[offset]
            filled_to = start + m

    # Pass 2: go left to right and avoid the one letter that completes a match.
    # Let word[:k] be the longest proper prefix that ends just before free cell p. Only
    # the window at p - k needs a look: solution.md proves that a shorter prefix never
    # bans a different letter, and never bans one alone.
    text: list[str] = []
    state = 0
    for index in range(total):
        fixed = slots[index]
        if fixed is not None:
            letter = fixed
        else:
            k = border[m] if state == m else state
            rest = m - k - 1  # letters of that window after this cell
            true_next = index + 1 < total and slots[index + 1] is not None
            # The rest is fixed only when a 'T' window starts at the next cell, and
            # then it reads as the start of the word.
            completes = rest == 0 or (true_next and is_border[rest])
            banned = word[k] if completes else None
            if alphabet[0] != banned:
                letter = alphabet[0]
            elif len(alphabet) > 1:
                letter = alphabet[1]
            else:
                return ""
        text.append(letter)
        state = _advance(state, letter, word, border)
        if state == m and pattern[index - m + 1] == "F":
            return ""  # a fully fixed 'F' window equals the word
    return "".join(text)


def follows_pattern(
    pattern: str, word: str, text: str, alphabet: str = ascii_lowercase
) -> bool:
    """Check length, letters and every window, but not that text is the smallest."""
    if not pattern or not word:
        raise ValueError("pattern and word must not be empty")
    if any(mark not in "TF" for mark in pattern):
        raise ValueError("pattern may use only the characters 'TF'")
    m = len(word)
    if len(text) != len(pattern) + m - 1:
        return False
    if not set(text) <= set(alphabet):
        return False
    border = _prefix_function(word)
    state = 0
    for index, letter in enumerate(text):
        state = _advance(state, letter, word, border)
        start = index - m + 1
        if start >= 0 and (state == m) != (pattern[start] == "T"):
            return False
    return True
