"""All subsequences of a string in lexicographic order.

The results form a prefix tree, and a preorder walk of that tree visits them in
lexicographic order. Every function below is built on this walk, so none of
them needs to sort its results.
"""

from functools import lru_cache
from typing import Iterator, List, Tuple

MAX_SUBSETS_LENGTH = 20
MAX_BUILD_LENGTH = 16


def _require_string(s: str) -> None:
    if not isinstance(s, str):
        raise ValueError("s must be a string")


def _require_distinct(s: str) -> None:
    _require_string(s)
    if len(set(s)) != len(s):
        raise ValueError("the characters of s must all be different")


def _character_order(s: str) -> List[int]:
    """Return the positions of s sorted by character, then by position."""
    return sorted(range(len(s)), key=lambda position: (s[position], position))


@lru_cache(maxsize=8)
def _walk(s: str) -> List[str]:
    """Return the preorder walk of the prefix tree of s.

    The walk is cached because the list, the text and the non-empty form are
    often requested for the same string.
    """
    order = _character_order(s)
    result: List[str] = []

    def visit(prefix: str, start: int) -> None:
        result.append(prefix)
        for position in order:
            if position >= start:
                visit(prefix + s[position], position + 1)

    visit("", 0)
    return result


def sorted_subsets(s: str) -> List[str]:
    """Return every subsequence of s, including "", in lexicographic order.

    Raise ValueError when s is not a string, repeats a character or has more
    than MAX_SUBSETS_LENGTH characters.
    """
    _require_distinct(s)
    if len(s) > MAX_SUBSETS_LENGTH:
        raise ValueError("s is too long")
    return _walk(s)


def buildSubsequences(s: str) -> List[str]:
    """Return every non-empty subsequence of s in lexicographic order.

    Raise ValueError unless s has 1 to MAX_BUILD_LENGTH different characters,
    all of them lowercase letters from a to z.
    """
    _require_distinct(s)
    if not 1 <= len(s) <= MAX_BUILD_LENGTH:
        raise ValueError("s must have 1 to 16 characters")
    if not all("a" <= character <= "z" for character in s):
        raise ValueError("s must hold only lowercase letters from a to z")
    return sorted_subsets(s)[1:]


def format_subsets(s: str) -> str:
    """Return every subsequence of s in order, each followed by a newline.

    The first line is blank, because the empty string comes first. Raise
    ValueError when s holds a line break or when sorted_subsets rejects s.
    """
    _require_string(s)
    if "\n" in s or "\r" in s:
        raise ValueError("s must be a single line")
    return "".join(f"{subset}\n" for subset in sorted_subsets(s))


def iter_sorted_subsets(s: str) -> Iterator[str]:
    """Yield every subsequence of s, including "", in lexicographic order.

    s may have any length. Invalid input raises ValueError at the call.
    """
    _require_distinct(s)
    return _iterate(s)


def _iterate(s: str) -> Iterator[str]:
    order = _character_order(s)
    path: List[str] = []
    # Each entry is (first usable position, next index to try in order).
    stack: List[Tuple[int, int]] = [(0, 0)]
    yield ""
    while stack:
        start, index = stack.pop()
        while index < len(order) and order[index] < start:
            index += 1
        if index == len(order):
            if path:
                path.pop()
            continue
        position = order[index]
        stack.append((start, index + 1))
        stack.append((position + 1, 0))
        path.append(s[position])
        yield "".join(path)


def sorted_unique_subsets(s: str) -> List[str]:
    """Return each different subsequence of s once, in lexicographic order.

    s may repeat characters, and the result includes "". Raise ValueError when
    s is not a string or has more than MAX_SUBSETS_LENGTH characters.
    """
    _require_string(s)
    if len(s) > MAX_SUBSETS_LENGTH:
        raise ValueError("s is too long")

    order = _character_order(s)
    result: List[str] = []

    def visit(prefix: str, start: int) -> None:
        result.append(prefix)
        for index, position in enumerate(order):
            if position < start:
                continue
            # Equal characters are adjacent in order, so branch on one copy.
            if index > 0 and s[order[index - 1]] == s[position]:
                continue
            visit(prefix + s[position], position + 1)

    visit("", 0)
    return result


def kth_subset(s: str, k: int) -> str:
    """Return the item at index k, from 0, of all sorted subsequences of s.

    s may have any length. Raise ValueError when s is not a string or repeats
    a character, or when k is not an integer with 0 <= k < 2 ** len(s).
    """
    _require_distinct(s)
    if isinstance(k, bool) or not isinstance(k, int):
        raise ValueError("k must be an integer")
    n = len(s)
    if not 0 <= k < 1 << n:
        raise ValueError("k is out of range")

    order = _character_order(s)
    path: List[str] = []
    start = 0
    while k > 0:
        k -= 1  # The current prefix takes one index.
        for position in order:
            if position < start:
                continue
            # A block holds all results that start with path + s[position].
            block = 1 << (n - position - 1)
            if k <= block:
                path.append(s[position])
                start = position + 1
                break
            k -= block
    return "".join(path)
