"""m020: check whether an abbreviation matches a word.

The base check is a single left-to-right scan of the abbreviation that runs in
O(len(abbr)) time and O(1) extra space. The variants list every short form of
a word and filter a list of words by one short form.
"""

import json
from typing import Dict, List, Sequence

_DIGITS = frozenset("0123456789")


def valid_word_abbreviation(word: str, abbr: str) -> bool:
    """Return True if abbr is a correct short form of the whole word.

    Neighboring ASCII digits in abbr form one positive number without a
    leading zero, and that number stands for that many letters. Every other
    character must equal the letter at its position in word.
    """
    n = len(word)
    pos = 0  # letters of word covered so far
    count = 0  # the number being read, or 0 when no number is open

    for ch in abbr:
        if ch in _DIGITS:
            if count == 0 and ch == "0":
                return False
            count = count * 10 + int(ch)
        else:
            pos += count
            count = 0
            if pos > n or word[pos] != ch:
                return False
            pos += 1

    return pos + count == n


def solve_json(text: str) -> str:
    """Return "true" or "false" for a JSON object with "word" and "abbr".

    Raise ValueError if text is not a JSON object that has a string value for
    both keys. Extra keys are ignored.
    """
    try:
        data = json.loads(text)
    except RecursionError as error:
        raise ValueError("the input is nested too deeply") from error
    if not isinstance(data, dict):
        raise ValueError("the input must be a JSON object")
    word, abbr = data.get("word"), data.get("abbr")
    if not isinstance(word, str) or not isinstance(abbr, str):
        raise ValueError('"word" and "abbr" must both be strings')
    return json.dumps(valid_word_abbreviation(word, abbr))


def all_abbreviations(word: str) -> List[str]:
    """Return every valid short form of word, sorted and without repeats.

    The word itself is included. Raise ValueError if word contains an ASCII
    digit.
    """
    if any(ch in _DIGITS for ch in word):
        raise ValueError("word must not contain digits")

    results: List[str] = []
    parts: List[str] = []

    def extend(index: int, run: int) -> None:
        """Decide letter index, with run replaced letters just before it."""
        if index == len(word):
            results.append("".join(parts) + (str(run) if run else ""))
            return
        # Replace this letter.
        extend(index + 1, run + 1)
        # Keep this letter, which closes the open run.
        size = len(parts)
        if run:
            parts.append(str(run))
        parts.append(word[index])
        extend(index + 1, 0)
        del parts[size:]

    extend(0, 0)
    return sorted(results)


def words_matching(words: Sequence[str], abbr: str) -> List[str]:
    """Return the words that abbr is a correct short form of.

    The abbreviation is parsed once into a required length and a map from
    position to letter. Keep the input order and keep repeated words.
    """
    longest = max((len(word) for word in words), default=0)

    fixed: Dict[int, str] = {}
    pos = 0
    count = 0
    for ch in abbr:
        if ch in _DIGITS:
            count = count * 10 + int(ch)
        else:
            pos += count
            count = 0
            fixed[pos] = ch
            pos += 1
        if pos + count > longest:
            return []
    length = pos + count

    return [
        word
        for word in words
        if len(word) == length and all(word[i] == ch for i, ch in fixed.items())
    ]
