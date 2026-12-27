"""q008: merged byte ranges after each file chunk arrives.

ChunkTracker and merged_after_each answer the base question. The other
functions are the variants listed in question.md.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Iterable, Sequence

ByteRange = tuple[int, int]


def _check_offset(value: int) -> None:
    """Accept only plain non-negative integers. bool is refused on purpose."""
    if type(value) is not int or value < 0:
        raise ValueError(f"expected a non-negative integer, got {value!r}")


def _check_pair(pair: Sequence[int]) -> ByteRange:
    """Return the two offsets of a pair whose first value is not the larger."""
    if not isinstance(pair, (list, tuple)) or len(pair) != 2:
        raise ValueError(f"expected a pair of offsets, got {pair!r}")
    start, end = pair
    _check_offset(start)
    _check_offset(end)
    if start > end:
        raise ValueError(f"start {start} is greater than end {end}")
    return start, end


class ChunkTracker:
    """Remembers which bytes of one file have been received."""

    # _starts[i] and _ends[i] describe stored range i. At least one missing
    # byte lies between neighbors: _ends[i] + 1 < _starts[i + 1]. Both lists
    # are therefore strictly increasing, and binary search works on each.

    def __init__(self) -> None:
        self._starts: list[int] = []
        self._ends: list[int] = []
        self._received = 0

    def add_chunk(self, start: int, end: int) -> None:
        """Record bytes start through end, both included.

        Raise ValueError for a bad chunk and leave the tracker unchanged.
        """
        start, end = _check_pair((start, end))
        starts, ends = self._starts, self._ends

        # Ranges before `first` stop at least one missing byte before the
        # chunk. Ranges from `last` on begin at least one missing byte after.
        first = bisect_left(ends, start - 1)
        last = bisect_right(starts, end + 1, lo=first)

        # Everything in first..last-1 overlaps or touches the chunk.
        for i in range(first, last):
            self._received -= ends[i] - starts[i] + 1
        if first < last:
            start = min(start, starts[first])
            end = max(end, ends[last - 1])
        starts[first:last] = [start]
        ends[first:last] = [end]
        self._received += end - start + 1

    def ranges(self) -> list[ByteRange]:
        """Return the merged ranges, sorted by start, as a new list."""
        return list(zip(self._starts, self._ends))

    def range_count(self) -> int:
        """Return how many merged ranges there are now."""
        return len(self._starts)

    def received_bytes(self) -> int:
        """Return how many different bytes have been received."""
        return self._received

    def missing(self, file_size: int) -> list[ByteRange]:
        """Return the sorted inclusive ranges not yet received.

        The file holds bytes 0 through file_size - 1. Raise ValueError when a
        received byte lies outside the file.
        """
        _check_offset(file_size)
        if self._ends and self._ends[-1] >= file_size:
            raise ValueError("a received byte lies past the end of the file")
        gaps: list[ByteRange] = []
        next_needed = 0
        for start, end in zip(self._starts, self._ends):
            if next_needed < start:
                gaps.append((next_needed, start - 1))
            next_needed = end + 1
        if next_needed < file_size:
            gaps.append((next_needed, file_size - 1))
        return gaps


def merged_after_each(chunks: Iterable[Sequence[int]]) -> list[list[ByteRange]]:
    """Return one snapshot per chunk, in arrival order.

    Each snapshot is the sorted list of merged (start, end) ranges at that
    moment, and it does not change later.
    """
    tracker = ChunkTracker()
    snapshots: list[list[ByteRange]] = []
    for chunk in chunks:
        start, end = _check_pair(chunk)
        tracker.add_chunk(start, end)
        snapshots.append(tracker.ranges())
    return snapshots


def _parse_offset(token: str) -> int:
    # int() alone would also accept "+5", "1_000" and non-ASCII digits.
    if not (token.isascii() and token.isdigit()):
        raise ValueError(f"expected an unsigned decimal number, got {token!r}")
    return int(token)


def solve_text(text: str) -> str:
    """Variant 1: return the printed answer for the text input form.

    The result has one line per chunk and no newline at the end.
    """
    numbers = [_parse_offset(token) for token in text.split()]
    if not numbers or numbers[0] < 1:
        raise ValueError("the first number must be a chunk count of at least 1")
    if len(numbers) != 1 + 2 * numbers[0]:
        raise ValueError("the number of offsets does not match the chunk count")
    tracker = ChunkTracker()
    lines: list[str] = []
    for i in range(1, len(numbers), 2):
        tracker.add_chunk(numbers[i], numbers[i + 1])
        lines.append(" ".join(f"[{a},{b}]" for a, b in tracker.ranges()))
    return "\n".join(lines)


def sizes_after_each(chunks: Iterable[Sequence[int]]) -> list[tuple[int, int]]:
    """Variant 2: return (range count, received byte count) after each chunk."""
    tracker = ChunkTracker()
    sizes: list[tuple[int, int]] = []
    for chunk in chunks:
        start, end = _check_pair(chunk)
        tracker.add_chunk(start, end)
        sizes.append((tracker.range_count(), tracker.received_bytes()))
    return sizes


def merged_after_each_half_open(
    chunks: Iterable[Sequence[int]],
) -> list[list[ByteRange]]:
    """Variant 4: like merged_after_each, but every end is not included.

    This holds for the input chunks and for the returned ranges.
    """
    tracker = ChunkTracker()
    snapshots: list[list[ByteRange]] = []
    for chunk in chunks:
        start, end = _check_pair(chunk)
        if start < end:  # An equal pair holds no byte.
            tracker.add_chunk(start, end - 1)
        snapshots.append([(a, b + 1) for a, b in tracker.ranges()])
    return snapshots
