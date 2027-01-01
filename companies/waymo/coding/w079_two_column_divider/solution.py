"""w079: choose where to put the divider of a two-column text table."""
from __future__ import annotations

from typing import Sequence


def _check_words(words: Sequence[str]) -> list[int]:
    """Return the word lengths, and raise ValueError for anything that is not a non-empty string."""
    if isinstance(words, str):
        raise ValueError("a column must be a list of words, not one string")
    for word in words:
        if not isinstance(word, str) or not word:
            raise ValueError(f"a word must be a non-empty string: {word!r}")
    return [len(word) for word in words]


def _check_width(width: int) -> None:
    if isinstance(width, bool) or not isinstance(width, int) or width < 0:
        raise ValueError(f"a width must be an integer of 0 or more: {width!r}")


def _lines(lengths: Sequence[int], width: int) -> int:
    """Count greedy lines. The caller makes sure that every length fits in width."""
    lines = 0
    used = width  # a full line, so that the first word opens line 1
    for length in lengths:
        if used + 1 + length <= width:
            used += 1 + length  # one space, then the word
        else:
            lines += 1
            used = length
    return lines


def wrap(words: Sequence[str], width: int) -> int:
    """Return the number of lines that the words fill at the given width.

    Raise ValueError for a bad word, a bad width or a word that is longer than width.
    """
    lengths = _check_words(words)
    _check_width(width)
    if lengths and max(lengths) > width:
        raise ValueError(f"a word of {max(lengths)} characters does not fit in width {width}")
    return _lines(lengths, width)


def _prepare(left: Sequence[str], right: Sequence[str], total_width: int):
    """Return both length lists and the first and last legal divider position."""
    a, b = _check_words(left), _check_words(right)
    _check_width(total_width)
    return a, b, max(a, default=0), total_width - max(b, default=0)


def best_divider(left: Sequence[str], right: Sequence[str], total_width: int) -> int | None:
    """Return the smallest divider position that gives the shortest table, or None if none is legal."""
    a, b, low, high = _prepare(left, right, total_width)
    if low > high:
        return None

    # Smallest position in [low, high] where the left column is no taller than the right one.
    # The value high + 1 means that the left column is taller at every position.
    lo, hi = low, high + 1
    while lo < hi:
        mid = (lo + hi) // 2
        if _lines(a, mid) <= _lines(b, total_width - mid):
            hi = mid
        else:
            lo = mid + 1
    cross = lo
    if cross == low:
        return low

    # Just before the crossover the left column alone sets the height.
    target = _lines(a, cross - 1)
    if cross <= high and _lines(b, total_width - cross) < target:
        return cross

    # The position before the crossover is at least as good, so move left while the height stays.
    lo, hi = low, cross - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if _lines(a, mid) <= target:
            hi = mid
        else:
            lo = mid + 1
    return lo


def best_divider_sum(left: Sequence[str], right: Sequence[str], total_width: int) -> int | None:
    """Return the smallest divider position with the lowest sum of heights, or None if none is legal."""
    a, b, low, high = _prepare(left, right, total_width)
    if low > high:
        return None
    at, height, last_height = low, _lines(a, low), _lines(a, high)
    best_at, best_sum = low, height + _lines(b, total_width - low)
    while height > last_height:
        # Smallest position where the left column loses at least one more line.
        lo, hi = at + 1, high
        while lo < hi:
            mid = (lo + hi) // 2
            if _lines(a, mid) < height:
                hi = mid
            else:
                lo = mid + 1
        at, height = lo, _lines(a, lo)
        total = height + _lines(b, total_width - at)
        if total < best_sum:
            best_at, best_sum = at, total
    return best_at


def column_widths(columns: Sequence[Sequence[str]], total_width: int) -> list[int] | None:
    """Return the narrowest width of each column in the shortest table, or None if nothing fits."""
    lengths = [_check_words(words) for words in columns]
    _check_width(total_width)
    if sum(max(col, default=0) for col in lengths) > total_width:
        return None

    def narrowest(col: list[int], height: int) -> int:
        """Return the smallest width at which the column has at most height lines."""
        if not col:
            return 0
        lo, hi = max(col), sum(col) + len(col) - 1  # the second value puts all words on one line
        while lo < hi:
            mid = (lo + hi) // 2
            if _lines(col, mid) <= height:
                hi = mid
            else:
                lo = mid + 1
        return lo

    # One line per word always fits, because the longest words fit side by side.
    lo, hi = min(1, max(map(len, lengths), default=0)), max(map(len, lengths), default=0)
    while lo < hi:
        mid = (lo + hi) // 2
        if sum(narrowest(col, mid) for col in lengths) <= total_width:
            hi = mid
        else:
            lo = mid + 1
    return [narrowest(col, lo) for col in lengths]
