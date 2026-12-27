"""m020: check whether an abbreviation matches a word."""

import json
from typing import Dict, List, Sequence

# str.isdigit() also accepts characters such as a superscript two, so the code
# compares against this explicit set.
_DIGITS = frozenset("0123456789")


def valid_word_abbreviation(word: str, abbr: str) -> bool:
    """Return True if abbr is a correct short form of the whole word.

    Neighboring ASCII digits in abbr form one positive number without a
    leading zero, and that number stands for that many letters. Every other
    character must equal the letter at its position in word.
    """
    n = len(word)
    pos = 0  # how many letters of word are covered so far
    count = 0  # the number being read, or 0 when no number is open

    for ch in abbr:
        if ch in _DIGITS:
            if count == 0 and ch == "0":
                return False  # leading zero
            count = count * 10 + ord(ch) - ord("0")
            if count > n - pos:
                return False  # the number passes the end of the word
        else:
            pos += count  # close the open number, if there is one
            count = 0
            if pos >= n or word[pos] != ch:
                return False
            pos += 1

    # A number at the very end is still open here, so add it.
    return pos + count == n


def solve_json(text: str) -> str:
    """Return "true" or "false" for a JSON object with "word" and "abbr".

    Raise ValueError if text is not a JSON object that has a string value for
    both keys. Extra keys are ignored.
    """
    try:
        data = json.loads(text)  # JSONDecodeError is a kind of ValueError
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
    n = len(word)
    results = []
    # Bit i of mask says whether letter i is replaced.
    for mask in range(1 << n):
        parts = []
        run = 0
        for i, ch in enumerate(word):
            if mask >> i & 1:
                run += 1
            else:
                if run:
                    parts.append(str(run))
                    run = 0
                parts.append(ch)
        if run:
            parts.append(str(run))
        results.append("".join(parts))
    results.sort()
    return results


def words_matching(words: Sequence[str], abbr: str) -> List[str]:
    """Return the words that abbr is a correct short form of.

    Keep the input order and keep repeated words.
    """
    longest = max(map(len, words), default=0)

    # Read abbr once. It fixes the word length and the letter at some positions.
    fixed: Dict[int, str] = {}
    pos = 0
    count = 0
    for ch in abbr:
        if ch in _DIGITS:
            if count == 0 and ch == "0":
                return []
            count = count * 10 + ord(ch) - ord("0")
        else:
            pos += count
            count = 0
            fixed[pos] = ch
            pos += 1
        if pos + count > longest:
            return []  # every word is too short
    length = pos + count

    return [
        word
        for word in words
        if len(word) == length and all(word[i] == ch for i, ch in fixed.items())
    ]
