"""x021: longest run of the same show."""
from __future__ import annotations

from typing import Iterable, Iterator, NamedTuple, Optional, Sequence


def _checked_ids(shows: Iterable[int]) -> Iterator[int]:
    """Yield the ids one by one and reject anything that is not a plain int."""
    for index, show in enumerate(shows):
        if type(show) is not int:  # also rejects bool, a subclass of int
            raise ValueError(f"show id at index {index} is not an integer: {show!r}")
        yield show


def longest_same_run(shows: Iterable[int]) -> int:
    """Return the length of the longest block of neighboring entries that are
    all the same show. Return 0 for an empty list.

    Raise ValueError when an id is not an int.
    """
    best = run = 0
    previous = None  # no id equals None, so the first entry starts a new run
    for show in _checked_ids(shows):
        run = run + 1 if show == previous else 1
        best = max(best, run)
        previous = show
    return best


def longest_step_up_run(shows: Iterable[int]) -> int:
    """Return the length of the longest block of neighboring entries in which
    each entry is exactly one larger than the entry before it.

    Return 0 for an empty list. Raise ValueError when an id is not an int.
    """
    best = run = 0
    previous: Optional[int] = None
    for show in _checked_ids(shows):
        run = run + 1 if previous is not None and show == previous + 1 else 1
        best = max(best, run)
        previous = show
    return best


def longest_same_run_details(shows: Iterable[int]) -> Optional[tuple[int, int, int]]:
    """Return (show, start, length) for the longest block of one show.

    start is the index of the first entry of the block. The block that starts
    first wins a tie. Return None for an empty list. Raise ValueError when an id
    is not an int.
    """
    best: Optional[tuple[int, int, int]] = None
    previous = None
    start = 0
    for index, show in enumerate(_checked_ids(shows)):
        if show != previous:
            start = index
            previous = show
        length = index - start + 1
        if best is None or length > best[2]:  # strict, so the earlier block wins a tie
            best = (show, start, length)
    return best


def longest_run_per_show(shows: Iterable[int]) -> dict[int, int]:
    """Return a dictionary from each show in the list to the length of the
    longest block of neighboring entries that are all that show.

    Raise ValueError when an id is not an int.
    """
    best: dict[int, int] = {}
    run = 0
    previous = None
    for show in _checked_ids(shows):
        run = run + 1 if show == previous else 1
        best[show] = max(best.get(show, 0), run)
        previous = show
    return best


def longest_same_run_fewer_reads(shows: Sequence[int]) -> int:
    """Return the same length as longest_same_run, for a sequence in which each
    read by index is expensive. Entries may stay unread.

    The ids are not checked, so the caller must pass only ints.
    """
    count = len(shows)
    best = 0
    start = 0  # a block starts here, and all earlier blocks are measured or too short
    # A block that starts at `start` or later and beats `best` covers index
    # start + best, or it starts after that index.
    while start + best < count:
        probe = start + best
        show = shows[probe]
        first = probe
        while first > start and shows[first - 1] == show:
            first -= 1
        end = probe + 1
        while end < count and shows[end] == show:
            end += 1
        best = max(best, end - first)
        start = end
    return best


class SameRunStream:
    """Report the longest block of one show while the ids arrive in batches."""

    def __init__(self) -> None:
        self._previous: Optional[int] = None
        self._run = 0  # length of the block that ends at the latest entry
        self._best = 0

    def feed(self, batch: Iterable[int]) -> int:
        """Add a batch, which may be empty, after all earlier ids. Return the
        length of the longest block of one show so far.

        Raise ValueError when an id is not an int, and then add nothing.
        """
        for show in list(_checked_ids(batch)):  # check the whole batch first
            self._run = self._run + 1 if show == self._previous else 1
            self._best = max(self._best, self._run)
            self._previous = show
        return self._best


class _Summary(NamedTuple):
    """All that a neighbor needs to know about one non-empty part."""

    size: int
    first: int  # first id
    prefix: int  # length of the block at the front
    last: int  # last id
    suffix: int  # length of the block at the back
    best: int


def _summarize(part: Iterable[int]) -> Optional[_Summary]:
    """Summarize one part on its own. Return None for an empty part."""
    size = prefix = run = best = 0
    first = last = None
    for show in _checked_ids(part):
        run = run + 1 if show == last else 1
        if size == 0:
            first = show
        size += 1
        last = show
        if run == size:  # the front block has not been broken yet
            prefix = run
        best = max(best, run)
    if first is None or last is None:
        return None
    return _Summary(size, first, prefix, last, run, best)


def _combine(left: Optional[_Summary], right: Optional[_Summary]) -> Optional[_Summary]:
    """Summarize left followed by right, from the two summaries alone."""
    if left is None:
        return right
    if right is None:
        return left
    prefix, suffix = left.prefix, right.suffix
    best = max(left.best, right.best)
    if left.last == right.first:
        best = max(best, left.suffix + right.prefix)
        if left.prefix == left.size:  # the left part is a single block
            prefix = left.size + right.prefix
        if right.suffix == right.size:  # the right part is a single block
            suffix = right.size + left.suffix
    return _Summary(left.size + right.size, left.first, prefix, right.last, suffix, best)


def longest_same_run_in_parts(parts: Iterable[Iterable[int]]) -> int:
    """Return the length of the longest block of one show in the history that
    results from joining the parts in the given order.

    Each part is processed on its own. A part may be empty. Raise ValueError
    when an id is not an int.
    """
    level = [_summarize(part) for part in parts]  # one independent job per part
    while len(level) > 1:  # combine neighbors in rounds, as a cluster would
        level = [
            _combine(level[i], level[i + 1]) if i + 1 < len(level) else level[i]
            for i in range(0, len(level), 2)
        ]
    return level[0].best if level and level[0] is not None else 0
