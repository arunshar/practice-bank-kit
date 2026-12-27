"""s027: Convert number words to an integer across languages.

The caller supplies the vocabulary as a mapping from word to value, for
example {"one": 1, "eleven": 11, "hundred": 100} or {"三": 3, "万": 10000}.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Collection, Dict, List, Mapping, Optional, Sequence, Tuple


def _value_of(word: str, values: Mapping[str, int]) -> int:
    """Look up one word and reject unknown words and unusable values."""
    if word not in values:
        raise ValueError(f"unknown number word: {word!r}")
    value = values[word]
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"value of {word!r} must be a non-negative integer")
    return value


def words_to_int_with_rules(
    words: Sequence[str],
    values: Mapping[str, int],
    small_units: Collection[str],
    group_units: Collection[str],
) -> int:
    """Return the integer that `words` spells, using rules for one language.

    `small_units` holds the unit words used inside a group, such as "hundred".
    `group_units` holds the words that close a group, such as "thousand".
    Both must be keys of `values`. The words must form a well-formed number.
    Raise ValueError for an empty input, for an unknown word, and for a group
    unit that is neither smaller than the previous one nor larger than all
    earlier ones.
    """
    if not words:
        raise ValueError("words must not be empty")

    total = 0  # closed groups
    section = 0  # finished part of the open group, e.g. "three hundred"
    current = 0  # plain number words not yet attached to a unit
    largest_group: Optional[int] = None
    last_group: Optional[int] = None

    for word in words:
        value = _value_of(word, values)
        if word in group_units:
            section += current
            if last_group is None or value < last_group:
                # Usual case: the groups arrive from large to small.
                total += (section or 1) * value
            elif largest_group is not None and value > largest_group:
                # "wan yi" or "thousand million": scale everything so far.
                total = (total + section) * value
            else:
                raise ValueError(f"group unit out of order: {word!r}")
            last_group = value
            largest_group = max(largest_group or value, value)
            section = current = 0
        elif word in small_units:
            section += (current or 1) * value
            current = 0
        else:
            current += value
    return total + section + current


def words_to_int(words: Sequence[str], values: Mapping[str, int]) -> int:
    """Return the integer that `words` spells, using only the word values.

    The same call must work for every language whose vocabulary is given in
    `values`. Raise ValueError for an empty input, for an unknown word, and
    for a sequence that breaks the rules in the Assumptions of question.md.
    """
    if not words:
        raise ValueError("words must not be empty")
    numbers = [_value_of(word, values) for word in words]
    if numbers == [0]:
        return 0
    if numbers[0] == 0 or numbers[-1] == 0:
        raise ValueError("a zero word cannot start or end a longer number")

    # Each entry is (total, unit): the amount built so far and the word that
    # closed it. "three hundred" is (300, 100). Units strictly decrease from
    # the bottom of the stack to the top.
    stack: List[Tuple[int, int]] = []
    after_zero = False
    for value in numbers:
        if value == 0:
            if after_zero:
                raise ValueError("two zero words in a row")
            after_zero = True
            continue

        # A larger word multiplies everything smaller that is still open.
        multiplier = 0
        while stack and stack[-1][1] < value:
            multiplier += stack.pop()[0]
        if multiplier and after_zero:
            raise ValueError("a zero word cannot be followed by its multiplier")
        part = (multiplier or 1) * value

        # What follows "hundred" must be less than one hundred, and so on.
        if stack and part >= stack[-1][1]:
            raise ValueError(f"{part} cannot follow the unit {stack[-1][1]}")
        stack.append((part, value))
        after_zero = False
    return sum(total for total, _ in stack)


_SEPARATORS = re.compile(r"[\s,\-\u2010]+")


def _fold(text: str) -> str:
    """Give one spelling to case, width and accent-encoding differences."""
    return unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", text).casefold())


def split_number_text(
    text: str, values: Mapping[str, int], fillers: Collection[str] = ()
) -> List[str]:
    """Return the keys of `values` that appear in `text`, in reading order.

    Words may be separated by spaces, commas or hyphens, or written with no
    gap at all. Upper and lower case are the same. Words listed in `fillers`,
    such as "and", are dropped. When several readings exist, take the longest
    possible word first, as long as the rest of the text can still be read.
    Raise ValueError when some part of the text cannot be read, and when two
    keys differ only by case or encoding but have different values.
    """
    vocabulary: Dict[str, Optional[str]] = {_fold(filler): None for filler in fillers}
    for key in values:
        folded = _fold(key)
        known = vocabulary.get(folded)
        if known is not None and values[known] != values[key]:
            raise ValueError(f"conflicting entries for {folded!r}")
        vocabulary[folded] = key  # a number word wins over a filler
    vocabulary.pop("", None)
    longest = max(map(len, vocabulary), default=0)

    result: List[str] = []
    for chunk in _SEPARATORS.split(_fold(text)):
        size = len(chunk)
        # next_end[i] is the end of the word chosen at i, or 0 for a dead end.
        next_end = [0] * size + [size]
        for start in range(size - 1, -1, -1):
            for end in range(min(size, start + longest), start, -1):
                if next_end[end] and chunk[start:end] in vocabulary:
                    next_end[start] = end
                    break
        start = 0
        while start < size:
            end = next_end[start]
            if not end:
                raise ValueError(f"cannot read {chunk!r}")
            key = vocabulary[chunk[start:end]]
            if key is not None:
                result.append(key)
            start = end
    return result


def text_to_int(
    text: str, values: Mapping[str, int], fillers: Collection[str] = ()
) -> int:
    """Return the integer that the raw `text` spells.

    `values` and `fillers` have the same meaning as in split_number_text, and
    the same inputs raise ValueError as in split_number_text and words_to_int.
    """
    return words_to_int(split_number_text(text, values, fillers), values)
