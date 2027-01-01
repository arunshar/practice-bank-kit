"""u116: letter combinations for a phone number."""
from __future__ import annotations

from collections.abc import Iterable, Iterator

KEYPAD: dict[str, str] = {
    "2": "abc", "3": "def", "4": "ghi", "5": "jkl",
    "6": "mno", "7": "pqrs", "8": "tuv", "9": "wxyz",
}


def _letter_groups(digits: str) -> list[str]:
    """Check the digits and return the letters of each pressed key."""
    if not isinstance(digits, str):
        raise ValueError("digits must be a string")
    groups = []
    for digit in digits:
        # A dictionary lookup is stricter than str.isdigit, which accepts digits of other scripts.
        if digit not in KEYPAD:
            raise ValueError(f"{digit!r} is not a digit from 2 to 9")
        groups.append(KEYPAD[digit])
    return groups


def letter_combinations(digits: str) -> list[str]:
    """Return every letter string that the digits can spell, or [] for an empty string."""
    groups = _letter_groups(digits)
    if not groups:
        return []  # the recursion alone would return [""]
    result: list[str] = []
    path: list[str] = []

    def extend(position: int) -> None:
        if position == len(groups):
            result.append("".join(path))
            return
        for letter in groups[position]:
            path.append(letter)
            extend(position + 1)
            path.pop()  # undo the choice before the next letter

    extend(0)
    return result


def letter_combinations_without_recursion(digits: str) -> list[str]:
    """Return the same strings as letter_combinations."""
    groups = _letter_groups(digits)
    if not groups:
        return []
    layer = [""]  # every way to spell the digits read so far
    for letters in groups:
        layer = [prefix + letter for prefix in layer for letter in letters]
    return layer


def iter_letter_combinations(digits: str) -> Iterator[str]:
    """Return an iterator over the same strings as letter_combinations.

    It builds one string at a time. Bad digits raise ValueError at the call.
    """
    # The check runs here because a generator function would delay it until the first next().
    return _generate(_letter_groups(digits))


def _generate(groups: list[str]) -> Iterator[str]:
    if not groups:
        return
    choice = [0] * len(groups)  # choice[i] is the index of the letter in use at position i
    path = [letters[0] for letters in groups]
    while True:
        yield "".join(path)
        # Like an odometer: reset the positions on the right that used their last letter.
        i = len(groups) - 1
        while i >= 0 and choice[i] == len(groups[i]) - 1:
            choice[i] = 0
            path[i] = groups[i][0]
            i -= 1
        if i < 0:
            return
        choice[i] += 1
        path[i] = groups[i][choice[i]]


def words_for_number(digits: str, known_words: Iterable[str]) -> list[str]:
    """Return the distinct known words that spell the whole number, first-seen first."""
    groups = _letter_groups(digits)
    if isinstance(known_words, str):
        raise ValueError("known_words must be a collection of words, not one string")
    found: dict[str, None] = {}  # a dictionary keeps first-seen order and drops repeats
    for word in known_words:
        if not isinstance(word, str) or not word:
            raise ValueError("every known word must be a non-empty string")
        # zip stops at the shorter input, so the lengths must be compared first.
        if len(word) == len(groups) and all(
            letter in letters for letter, letters in zip(word, groups)
        ):
            found[word] = None
    return list(found)
