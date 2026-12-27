"""Compress the segments of a URL-like path (j041)."""

from typing import Iterable, Iterator, List, Optional

MAJOR_SEPARATOR = "/"
MINOR_SEPARATOR = "."


def _shorten(text: str) -> str:
    """Apply the first, count, last rule to text that is already validated."""
    if len(text) <= 2:
        return text  # There are no inner characters to count.
    return f"{text[0]}{len(text) - 2}{text[-1]}"


def _require_int(name: str, value: int, minimum: int) -> None:
    """Reject bools, non-integers and values below the minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


def compress_segment(segment: str) -> str:
    """Return the first character, the inner character count and the last one.

    A segment of at most two characters is returned unchanged.
    Raise ValueError when the segment holds "/" or ".".
    """
    if MAJOR_SEPARATOR in segment or MINOR_SEPARATOR in segment:
        raise ValueError("a segment cannot hold a separator")
    return _shorten(segment)


def compress_path(path: str) -> str:
    """Return the path with every minor segment compressed (Part 1)."""
    return MAJOR_SEPARATOR.join(
        MINOR_SEPARATOR.join(_shorten(minor) for minor in major.split(MINOR_SEPARATOR))
        for major in path.split(MAJOR_SEPARATOR)
    )


def _cap_minors(minors: List[str], max_minor: int) -> List[str]:
    """Join the minor segments from position max_minor - 1 onward."""
    if len(minors) <= max_minor:
        return minors
    return minors[: max_minor - 1] + ["".join(minors[max_minor - 1:])]


def compress_path_capped(path: str, max_minor: int) -> str:
    """Return the compressed path with at most max_minor minors per major (Part 2).

    Extra minor segments are joined without dots before the compression.
    Raise ValueError when max_minor is not an integer of at least 1.
    """
    _require_int("max_minor", max_minor, 1)
    compressed_majors = []
    for major in path.split(MAJOR_SEPARATOR):
        minors = _cap_minors(major.split(MINOR_SEPARATOR), max_minor)
        compressed_majors.append(MINOR_SEPARATOR.join(map(_shorten, minors)))
    return MAJOR_SEPARATOR.join(compressed_majors)


def compress_to_length(path: str, max_length: int) -> Optional[str]:
    """Return the Part 2 result for the largest cap that fits (Variant 1).

    A result fits when it has at most max_length characters. Return None when
    a cap of 1 does not fit. Raise ValueError when max_length is not an integer
    of at least 0.
    """
    _require_int("max_length", max_length, 0)
    # A cap equal to the largest minor count changes nothing, so stop there.
    high = max(major.count(MINOR_SEPARATOR) + 1 for major in path.split(MAJOR_SEPARATOR))
    low = 1
    best: Optional[str] = None
    # The output length never drops when the cap grows, so bisect on the cap.
    while low <= high:
        cap = (low + high) // 2
        candidate = compress_path_capped(path, cap)
        if len(candidate) <= max_length:
            best = candidate
            low = cap + 1
        else:
            high = cap - 1
    return best


def compress_stream(characters: Iterable[str]) -> Iterator[str]:
    """Yield pieces of text that join into the Part 1 result (Variant 2).

    The output for a finished segment is yielded before more input is read.
    Raise ValueError when an item is not a string of length 1.
    """
    length = 0  # Characters seen in the current minor segment.
    last = ""  # Most recent character of that segment.

    def tail() -> str:
        """Return what follows the first character, which is already out."""
        if length <= 1:
            return ""
        return last if length == 2 else f"{length - 2}{last}"

    for character in characters:
        if not isinstance(character, str) or len(character) != 1:
            raise ValueError("each item must be a single character")
        if character in (MAJOR_SEPARATOR, MINOR_SEPARATOR):
            yield tail() + character
            length, last = 0, ""
        else:
            length += 1
            last = character
            if length == 1:
                yield character
    if length > 1:
        yield tail()
