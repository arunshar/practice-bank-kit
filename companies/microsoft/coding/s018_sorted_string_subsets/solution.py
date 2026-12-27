"""s018: all subsequences of a string in lexicographic order."""

from typing import Iterator, List

MAX_SUBSETS_LENGTH = 20  # length limit of the phone screen form
MAX_BUILD_LENGTH = 16  # length limit of the onsite form


def _check_text(s: str) -> None:
    if not isinstance(s, str):
        raise ValueError("s must be a string")


def _check_distinct(s: str) -> None:
    _check_text(s)
    if len(set(s)) != len(s):
        raise ValueError("the characters of s must all be different")


def _positions_by_character(s: str) -> List[int]:
    """Positions of s, ordered by the character that they hold."""
    return sorted(range(len(s)), key=s.__getitem__)


def sorted_subsets(s: str) -> List[str]:
    """Return every subsequence of s, including "", in lexicographic order.

    Raise ValueError when s is not a string, repeats a character or has more
    than MAX_SUBSETS_LENGTH characters.
    """
    _check_distinct(s)
    if len(s) > MAX_SUBSETS_LENGTH:
        raise ValueError("s is too long")

    order = _positions_by_character(s)
    result: List[str] = []

    def visit(prefix: str, start: int) -> None:
        # A string sorts before all of its own extensions, so record it first.
        result.append(prefix)
        # Then extend it, with the smallest usable next character first.
        for position in order:
            if position >= start:
                visit(prefix + s[position], position + 1)

    visit("", 0)  # The depth is at most len(s) + 1, so recursion is safe.
    return result


def buildSubsequences(s: str) -> List[str]:
    """Return every non-empty subsequence of s in lexicographic order.

    Raise ValueError unless s has 1 to MAX_BUILD_LENGTH different characters,
    all of them lowercase letters from a to z.
    """
    _check_distinct(s)
    if not 1 <= len(s) <= MAX_BUILD_LENGTH:
        raise ValueError("s must have 1 to 16 characters")
    if any(not "a" <= character <= "z" for character in s):
        raise ValueError("s must hold only lowercase letters from a to z")
    return sorted_subsets(s)[1:]  # The empty string is always first.


def format_subsets(s: str) -> str:
    """Return the text that lists every subsequence of s, one per line.

    The order is lexicographic, the empty string gives a blank first line, and
    every line ends with a newline. Raise ValueError when s holds a newline or
    a carriage return, or when sorted_subsets rejects s.
    """
    _check_text(s)
    if "\n" in s or "\r" in s:
        raise ValueError("s must be a single line")
    return "".join(subset + "\n" for subset in sorted_subsets(s))


def iter_sorted_subsets(s: str) -> Iterator[str]:
    """Yield every subsequence of s, including "", in lexicographic order.

    s may have any length. Raise ValueError at the call when s is not a string
    or repeats a character.
    """
    # The check sits outside the generator, so that it runs at the call.
    _check_distinct(s)
    return _generate(s)


def _generate(s: str) -> Iterator[str]:
    order = _positions_by_character(s)
    path: List[str] = []
    # One frame per open prefix: [first usable position, next index in order].
    stack = [[0, 0]]
    yield ""
    while stack:
        frame = stack[-1]
        start, cursor = frame
        while cursor < len(order) and order[cursor] < start:
            cursor += 1
        if cursor == len(order):
            # No extension is left, so go back to the shorter prefix.
            stack.pop()
            if path:
                path.pop()
            continue
        frame[1] = cursor + 1
        position = order[cursor]
        path.append(s[position])
        stack.append([position + 1, 0])
        yield "".join(path)


def sorted_unique_subsets(s: str) -> List[str]:
    """Return each different subsequence of s once, in lexicographic order.

    s may repeat characters, and the result includes "". Raise ValueError when
    s is not a string or has more than MAX_SUBSETS_LENGTH characters.
    """
    _check_text(s)
    if len(s) > MAX_SUBSETS_LENGTH:
        raise ValueError("s is too long")

    # choices[start] holds (character, first position at or after start) for
    # each character that still occurs there, in character order.
    choices = []
    for start in range(len(s) + 1):
        first = {}
        for position in range(start, len(s)):
            first.setdefault(s[position], position)
        choices.append(sorted(first.items()))

    result: List[str] = []

    def visit(prefix: str, start: int) -> None:
        result.append(prefix)
        for character, position in choices[start]:
            visit(prefix + character, position + 1)

    visit("", 0)
    return result


def kth_subset(s: str, k: int) -> str:
    """Return the item at index k, from 0, of all sorted subsequences of s.

    The empty string has index 0, and s may have any length. Raise ValueError
    when s is not a string or repeats a character, or when k is not an integer
    with 0 <= k < 2 ** len(s).
    """
    _check_distinct(s)
    if isinstance(k, bool) or not isinstance(k, int):
        raise ValueError("k must be an integer")
    n = len(s)
    if not 0 <= k < 1 << n:
        raise ValueError("k is out of range")

    order = _positions_by_character(s)
    path: List[str] = []
    start = 0
    while k > 0:
        k -= 1  # Step over the current prefix itself.
        for position in order:
            if position < start:
                continue
            # This many results begin with the prefix plus s[position].
            block = 1 << (n - position - 1)
            if k < block:
                path.append(s[position])
                start = position + 1
                break
            k -= block
    return "".join(path)
