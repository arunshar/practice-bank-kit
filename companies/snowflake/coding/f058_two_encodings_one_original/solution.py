"""f058: decide whether two encoded strings can come from one original string."""

from __future__ import annotations

from typing import Dict, List, Optional, Set, Tuple

# The longest block of neighboring digits that an encoded string may hold.
_MAX_DIGIT_RUN = 3

_DIGITS = "0123456789"

# (next index in s1, next index in s2, decoded length of s1 minus that of s2)
_State = Tuple[int, int, int]


def _check_encoded(text: str) -> None:
    """Raise ValueError unless text is a legal encoded string."""
    if not isinstance(text, str):
        raise ValueError("an encoded value must be a string")
    run = 0
    for ch in text:
        if ch == "0":
            raise ValueError("the digit 0 is not allowed")
        run = run + 1 if ch in _DIGITS else 0
        if run > _MAX_DIGIT_RUN:
            raise ValueError(f"more than {_MAX_DIGIT_RUN} digits in a row")


def _numbers_from(text: str, split: bool) -> List[List[Tuple[int, int]]]:
    """For each index, list the (end index, value) of each number starting there.

    The list is empty at a letter. With split=False only the full block of
    digits counts as a number, so callers must enter a block at its start.
    """
    result: List[List[Tuple[int, int]]] = []
    for start in range(len(text)):
        numbers: List[Tuple[int, int]] = []
        value = 0
        end = start
        while end < len(text) and text[end] in _DIGITS:
            value = 10 * value + int(text[end])
            end += 1
            numbers.append((end, value))
        result.append(numbers if split else numbers[-1:])
    return result


def _search(s1: str, s2: str, split: bool) -> Optional[List[_State]]:
    """Return the states of one successful joint reading, or None."""
    _check_encoded(s1)
    _check_encoded(s2)
    numbers1 = _numbers_from(s1, split)
    numbers2 = _numbers_from(s2, split)
    goal: _State = (len(s1), len(s2), 0)
    start: _State = (0, 0, 0)
    parent: Dict[_State, Optional[_State]] = {start: None}
    stack: List[_State] = [start]

    while stack:
        state = stack.pop()
        if state == goal:
            path: List[_State] = []
            step: Optional[_State] = state
            while step is not None:
                path.append(step)
                step = parent[step]
            return path[::-1]

        i, j, lead = state
        following: List[_State] = []
        # The string that is behind moves. A positive lead means that s1 is
        # ahead by `lead` free characters, so s2 has to catch up.
        if lead > 0:
            if j < len(s2):
                if numbers2[j]:
                    following = [(i, end, lead - v) for end, v in numbers2[j]]
                else:  # a letter of s2 lands on a free character of s1
                    following = [(i, j + 1, lead - 1)]
        elif lead < 0:
            if i < len(s1):
                if numbers1[i]:
                    following = [(end, j, lead + v) for end, v in numbers1[i]]
                else:
                    following = [(i + 1, j, lead + 1)]
        # Level: read a number if either side has one, else compare letters.
        elif i < len(s1) and numbers1[i]:
            following = [(end, j, v) for end, v in numbers1[i]]
        elif j < len(s2) and numbers2[j]:
            following = [(i, end, -v) for end, v in numbers2[j]]
        elif i < len(s1) and j < len(s2) and s1[i] == s2[j]:
            following = [(i + 1, j + 1, 0)]

        for nxt in following:
            if nxt not in parent:
                parent[nxt] = state
                stack.append(nxt)
    return None


def share_original(s1: str, s2: str) -> bool:
    """Return True when some string can be encoded as s1 and also as s2.

    A block of neighboring digits may be read as one number or as several
    numbers side by side. Raise ValueError when an input breaks the rules.
    """
    return _search(s1, s2, split=True) is not None


def find_shared_original(s1: str, s2: str, filler: str = "a") -> Optional[str]:
    """Return one string that can be encoded as both s1 and s2, else None.

    Any valid string is accepted. Positions that neither input fixes hold
    filler, which must be one character that is not an ASCII digit. Raise
    ValueError when an argument breaks the rules.
    """
    if not isinstance(filler, str) or len(filler) != 1 or filler in _DIGITS:
        raise ValueError("filler must be one character that is not a digit")
    path = _search(s1, s2, split=True)
    if path is None:
        return None
    letters: Dict[int, str] = {}  # position in the original -> fixed letter
    length1 = length2 = 0
    for (i, j, lead), (next_i, next_j, next_lead) in zip(path, path[1:]):
        if next_i > i and next_j > j:  # equal letters, read together
            letters[length1] = s1[i]
            length1 += 1
            length2 += 1
        elif next_i > i:
            if s1[i] not in _DIGITS:
                letters[length1] = s1[i]
            length1 += next_lead - lead
        else:
            if s2[j] not in _DIGITS:
                letters[length2] = s2[j]
            length2 += lead - next_lead
    return "".join(letters.get(p, filler) for p in range(length1))


def is_encoding_of(original: str, encoded: str) -> bool:
    """Return True when original can be encoded as encoded.

    Raise ValueError when original holds an ASCII digit or when encoded
    breaks the rules.
    """
    if not isinstance(original, str) or any(ch in _DIGITS for ch in original):
        raise ValueError("original must be a string without digits")
    _check_encoded(encoded)
    numbers = _numbers_from(encoded, split=True)
    # reach[k] holds each length of original that encoded[:k] can cover.
    reach: List[Set[int]] = [set() for _ in range(len(encoded) + 1)]
    reach[0].add(0)
    for k, ch in enumerate(encoded):
        for covered in reach[k]:
            if numbers[k]:
                for end, value in numbers[k]:
                    if covered + value <= len(original):
                        reach[end].add(covered + value)
            elif covered < len(original) and original[covered] == ch:
                reach[k + 1].add(covered + 1)
    return len(original) in reach[-1]


def share_original_whole_numbers(s1: str, s2: str) -> bool:
    """Return True when some string can be encoded as s1 and also as s2.

    Here a block of neighboring digits is always one number, so "12" stands
    for twelve characters and nothing else. Raise ValueError when an input
    breaks the rules.
    """
    return _search(s1, s2, split=False) is not None
