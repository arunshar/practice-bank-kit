"""Letter combinations for a phone number, with the requested variants."""
from __future__ import annotations

from collections.abc import Iterable, Iterator

KEYPAD = {2: "abc", 3: "def", 4: "ghi", 5: "jkl", 6: "mno", 7: "pqrs", 8: "tuv", 9: "wxyz"}


def _key_letters(digits: str) -> list[str]:
    """Validate the number and map each digit to its letters."""
    if not isinstance(digits, str):
        raise ValueError("digits must be a string")
    if digits and not digits.isdigit():
        raise ValueError("digits may hold only the digits 2 to 9")
    if "0" in digits or "1" in digits:
        raise ValueError("the keys 0 and 1 have no letters")
    try:
        return [KEYPAD[int(digit)] for digit in digits]
    except KeyError as error:
        raise ValueError("digits may hold only the digits 2 to 9") from error


def letter_combinations(digits: str) -> list[str]:
    """Return every letter string that the digits can spell, built recursively."""
    letters = _key_letters(digits)
    results: list[str] = []
    if not letters:
        return results

    def backtrack(index: int, current: list[str]) -> None:
        if index == len(letters):
            results.append("".join(current))
            return
        for letter in letters[index]:
            current.append(letter)
            backtrack(index + 1, current)
            current.pop()

    backtrack(0, [])
    return results


def letter_combinations_without_recursion(digits: str) -> list[str]:
    """Return every letter string that the digits can spell, built layer by layer."""
    partial = [""]
    for letters in _key_letters(digits):
        partial = [prefix + letter for prefix in partial for letter in letters]
    return partial


def iter_letter_combinations(digits: str) -> Iterator[str]:
    """Return an iterator that builds one letter string at a time."""
    letters = _key_letters(digits)
    return _walk(letters) if letters else iter(())


def _walk(letters: list[str]) -> Iterator[str]:
    """Count through the letter indexes, with the last position moving fastest."""
    indexes = [0] * len(letters)
    while True:
        yield "".join(group[i] for group, i in zip(letters, indexes))
        for position in reversed(range(len(letters))):
            indexes[position] += 1
            if indexes[position] < len(letters[position]):
                break
            indexes[position] = 0
        else:
            return


def words_for_number(digits: str, known_words: Iterable[str]) -> list[str]:
    """Return the distinct known words that spell the number, first-seen first."""
    letters = _key_letters(digits)
    if isinstance(known_words, str):
        raise ValueError("known_words must be a collection of words")
    matches: list[str] = []
    seen: set[str] = set()
    for word in known_words:
        if not isinstance(word, str) or not word:
            raise ValueError("every known word must be a non-empty string")
        if word in seen or len(word) > len(letters):
            continue
        seen.add(word)
        if all(letter in group for letter, group in zip(word, letters)):
            matches.append(word)
    return matches
