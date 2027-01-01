"""g133: identify a hidden five-letter word with few position-and-letter questions."""

from __future__ import annotations

from collections import Counter
from typing import Callable, Iterable, Sequence

WORD_LENGTH = 5

# query(position, letter) tells whether the hidden word has this letter there.
Query = Callable[[int, str], bool]

# The letters a to z, from common to rare in English text.
_COMMON_FIRST = "etaoinshrdlcumwfgypbvkjxqz"


def _checked(words: Iterable[str]) -> list[str]:
    """Return the distinct words in ascending order."""
    if isinstance(words, str):
        raise ValueError("the words must be a collection of strings")
    distinct = set(words)
    for word in distinct:
        if (not isinstance(word, str) or len(word) != WORD_LENGTH
                or any(letter not in _COMMON_FIRST for letter in word)):
            raise ValueError(f"every word must have {WORD_LENGTH} letters from a to z")
    return sorted(distinct)


def _settle(position: int, letters: Sequence[str], query: Query) -> str:
    """Ask for one letter after the other. The last one needs no question."""
    for letter in letters[:-1]:
        if query(position, letter):
            return letter
    return letters[-1]


def identify_word(query: Query) -> str:
    """Return the hidden word, which can be any five letters from a to z."""
    return "".join(_settle(position, _COMMON_FIRST, query) for position in range(WORD_LENGTH))


def identify_word_with_samples(query: Query, samples: Iterable[str]) -> str:
    """Return the hidden word. The samples are typical words that may not include it.

    Raise ValueError when a sample is not a word of five letters from a to z.
    """
    words = _checked(samples)
    after = Counter()  # (position, letter before it, letter) -> number of words
    at = Counter()  # (position, letter) -> number of words
    for word in words:
        before = ""
        for position, letter in enumerate(word):
            after[position, before, letter] += 1
            at[position, letter] += 1
            before = letter
    found = ""
    for position in range(WORD_LENGTH):
        before = found[-1:]
        letters = sorted(_COMMON_FIRST, key=lambda c: (
            -after[position, before, c], -at[position, c], _COMMON_FIRST.index(c)))
        found += _settle(position, letters, query)
    return found


def _next_question(words: Sequence[str]) -> tuple[int, str]:
    """Return the question that splits two or more distinct words most evenly."""
    counts = Counter(pair for word in words for pair in enumerate(word))
    # A letter that all words share has the largest distance of all, so it loses
    # against any letter that differs. Equal distances go to the smaller pair.
    return min(counts, key=lambda pair: (abs(2 * counts[pair] - len(words)), pair))


def identify_from_candidates(candidates: Iterable[str], query: Query) -> str:
    """Return the hidden word, which must be one of the candidates.

    Raise ValueError when there is no candidate, or when one is not a word of
    five letters from a to z.
    """
    words = _checked(candidates)
    if not words:
        raise ValueError("there must be at least one candidate")
    while len(words) > 1:
        position, letter = _next_question(words)
        answer = query(position, letter)
        words = [word for word in words if (word[position] == letter) == answer]
    return words[0]


def identify_word_maybe_listed(candidates: Iterable[str], query: Query) -> str:
    """Return the hidden word, which can be a candidate or any other word.

    No question is asked twice. Raise ValueError when a candidate is not a word
    of five letters from a to z.
    """
    answers: dict[tuple[int, str], bool] = {}

    def ask(position: int, letter: str) -> bool:
        if (position, letter) not in answers:
            answers[position, letter] = query(position, letter)
        return answers[position, letter]

    words = _checked(candidates)
    guess = identify_from_candidates(words, ask) if words else _COMMON_FIRST[:WORD_LENGTH]
    found = ""
    for position, likely in enumerate(guess):
        # The guess agrees with every answer so far. So a letter with a known "yes"
        # is the likely one, and a letter with a known "no" can be left out.
        letters = [c for c in _COMMON_FIRST if answers.get((position, c)) is not False]
        letters.sort(key=lambda c: c != likely)
        found += _settle(position, letters, ask)
    return found
