"""Compress the segments of a URL-like path (j041)."""

from typing import Callable, Iterable, Iterator, List, Optional

MAJOR_SEPARATOR = "/"
MINOR_SEPARATOR = "."
SINGLE_CHOICES = ("keep", "zero", "reject")


def _shorten(text: str) -> str:
    """Write the first character, the inner count and the last character."""
    if len(text) < 2:
        return text  # One character cannot be both the first and the last.
    return f"{text[0]}{len(text) - 2}{text[-1]}"


def _shorten_without_zero(text: str) -> str:
    return text if len(text) <= 2 else _shorten(text)


def _require_int(name: str, value: int, minimum: int) -> None:
    """Reject bools, non-integers and values below the minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


def _cap_minors(minors: List[str], m: int) -> List[str]:
    """Join the minor parts from position m - 1 onward."""
    if len(minors) <= m:
        return minors
    return minors[: m - 1] + ["".join(minors[m - 1:])]


def _rewrite(s: str, m: Optional[int], shorten: Callable[[str], str]) -> str:
    """Split into major and minor parts, cap them when m is given, and shorten each one."""
    majors = []
    for major in s.split(MAJOR_SEPARATOR):
        minors = major.split(MINOR_SEPARATOR)
        if m is not None:
            minors = _cap_minors(minors, m)
        majors.append(MINOR_SEPARATOR.join(map(shorten, minors)))
    return MAJOR_SEPARATOR.join(majors)


def compress_word(word: str, single: str = "keep") -> str:
    """Return the first character, the count of inner characters and the last one.

    `single` decides what happens to a word of one character: "keep" returns it
    unchanged, "zero" returns it twice around a 0, and "reject" raises ValueError.
    An empty word stays empty. Raise ValueError when the word holds "/" or ".",
    or when `single` has another value.
    """
    if single not in SINGLE_CHOICES:
        raise ValueError(f"single must be one of {SINGLE_CHOICES}")
    if MAJOR_SEPARATOR in word or MINOR_SEPARATOR in word:
        raise ValueError("a word cannot hold a separator")
    if len(word) == 1:
        if single == "reject":
            raise ValueError("a word needs at least two characters")
        if single == "zero":
            return f"{word}0{word}"
    return _shorten(word)


def compress(s: str) -> str:
    """Return the string with every minor part compressed (Part 1)."""
    return _rewrite(s, None, _shorten)


def compress_bounded(s: str, m: int) -> str:
    """Return the compressed string with at most m minor parts per major part (Part 2).

    The extra minor parts are joined without dots before the compression.
    Raise ValueError when m is not an integer of at least 1.
    """
    _require_int("m", m, 1)
    return _rewrite(s, m, _shorten)


def compress_stream(characters: Iterable[str], m: Optional[int] = None) -> Iterator[str]:
    """Yield pieces of text that join into the Part 1 or Part 2 result (Variant 1).

    With m the pieces join into compress_bounded, and without it into compress.
    The output for a finished part is yielded before more input is read. Raise
    ValueError for a bad m or for an item that is not a string of length 1.
    """
    if m is not None:
        _require_int("m", m, 1)
    length = 0  # Characters in the part that is open now.
    last = ""  # Most recent character of that part.
    minors = 1  # Minor parts written for this major part, with the open one.

    def tail() -> str:
        """Return what follows the first character, which is already out."""
        return f"{length - 2}{last}" if length >= 2 else ""

    for character in characters:
        if not isinstance(character, str) or len(character) != 1:
            raise ValueError("each item must be a single character")
        if character == MINOR_SEPARATOR and minors == m:
            continue  # The last allowed part absorbs the rest, so drop the dot.
        if character in (MAJOR_SEPARATOR, MINOR_SEPARATOR):
            yield tail() + character
            length, last = 0, ""
            minors = 1 if character == MAJOR_SEPARATOR else minors + 1
        else:
            length += 1
            last = character
            if length == 1:
                yield character
    if length > 1:
        yield tail()


def compress_to_length(s: str, max_length: int) -> Optional[str]:
    """Return the Part 2 result for the largest m that fits (Variant 2).

    A result fits when it has at most max_length characters. Return None when
    m = 1 does not fit. Raise ValueError when max_length is not an integer of
    at least 0.
    """
    _require_int("max_length", max_length, 0)
    # An m equal to the largest minor count changes nothing, so stop there.
    high = max(major.count(MINOR_SEPARATOR) + 1 for major in s.split(MAJOR_SEPARATOR))
    low = 1
    best: Optional[str] = None
    # The output length never drops when m grows, so bisect on m.
    while low <= high:
        m = (low + high) // 2
        candidate = compress_bounded(s, m)
        if len(candidate) <= max_length:
            best = candidate
            low = m + 1
        else:
            high = m - 1
    return best


def compress_without_zero(s: str, m: Optional[int] = None) -> str:
    """Return the result when a part of one or two characters stays unchanged (Variant 3).

    With m the extra minor parts are joined first, as in Part 2. Raise
    ValueError when m is given and is not an integer of at least 1.
    """
    if m is not None:
        _require_int("m", m, 1)
    return _rewrite(s, m, _shorten_without_zero)
