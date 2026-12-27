"""Reference solution for m046: smallest substring that covers another string."""

from collections import Counter, OrderedDict, deque
from typing import Deque, Dict, Iterable, Iterator, List, Mapping, Optional, Tuple

Span = Tuple[int, int]


def smallest_cover(s: str, t: str) -> str:
    """Return the shortest piece of s that holds every character of t.

    Repeated characters of t must appear at least as often in the piece.
    Return the leftmost piece on a tie, and "" when no piece qualifies.
    """
    if not t or len(t) > len(s):
        return ""
    return _first_shortest(s, Counter(t))


def smallest_cover_distinct(s: str, t: str) -> str:
    """Return the shortest piece of s with each distinct character of t.

    One copy of each character is enough, however often t repeats it.
    Return the leftmost piece on a tie, and "" when no piece qualifies.
    """
    if not t:
        return ""
    return _first_shortest(s, dict.fromkeys(t, 1))


def all_smallest_cover_starts(s: str, t: str) -> List[int]:
    """Return the start of every shortest piece of s that covers t.

    Repeated characters of t count, as in smallest_cover. The starts are in
    increasing order. Return [] when no piece qualifies. When t is empty,
    return every position from 0 to len(s).
    """
    if not t:
        return list(range(len(s) + 1))
    starts: List[int] = []
    best_length = len(s) + 1
    for start, end in _tight_windows(s, Counter(t)):
        if end - start < best_length:
            best_length = end - start
            starts = [start]
        elif end - start == best_length:
            starts.append(start)
    return starts


def smallest_cover_span_from_stream(
    characters: Iterable[str], t: str
) -> Optional[Span]:
    """Return (start, end) of the shortest covering piece of a stream.

    The end is exclusive, and positions count from 0. Repeated characters of
    t count, as in smallest_cover. Return the leftmost piece on a tie, None
    when no piece qualifies, and (0, 0) without reading when t is empty.
    Raise ValueError when an item that is read is not exactly one character.
    """
    if not t:
        return (0, 0)
    need = Counter(t)
    # For each needed character, keep only its latest need[c] positions.
    recent: Dict[str, Deque[int]] = {ch: deque() for ch in need}
    # The same positions in increasing order, so the oldest is at the front.
    kept: "OrderedDict[int, None]" = OrderedDict()
    best: Optional[Span] = None
    for i, ch in enumerate(characters):
        if len(ch) != 1:
            raise ValueError(f"item {i} is not a single character: {ch!r}")
        if ch not in need:
            continue
        positions = recent[ch]
        if len(positions) == need[ch]:
            del kept[positions.popleft()]
        positions.append(i)
        kept[i] = None
        if len(kept) == len(t):
            start = next(iter(kept))
            if best is None or i + 1 - start < best[1] - best[0]:
                best = (start, i + 1)
    return best


def smallest_cover_in_order(s: str, t: str) -> str:
    """Return the shortest piece of s that holds t's characters in order.

    Other characters may sit between them. Return the leftmost piece on a
    tie, and "" when no piece qualifies.
    """
    if not t or len(t) > len(s):
        return ""
    # Lengths of the prefixes of t that end in each character, longest first.
    prefix_lengths: Dict[str, List[int]] = {}
    for j in range(len(t), 0, -1):
        prefix_lengths.setdefault(t[j - 1], []).append(j)
    # latest[j] is the latest start p such that the text from p up to the
    # current character holds t[:j] in order. None means there is no start.
    latest: List[Optional[int]] = [None] * (len(t) + 1)
    best: Optional[Span] = None
    for i, ch in enumerate(s):
        latest[0] = i  # The empty prefix can start right here.
        # Longest first, so one character of s is not used twice.
        for j in prefix_lengths.get(ch, ()):
            latest[j] = latest[j - 1]
        start = latest[len(t)]
        if ch == t[-1] and start is not None:
            if best is None or i + 1 - start < best[1] - best[0]:
                best = (start, i + 1)
    return "" if best is None else s[best[0]:best[1]]


def _first_shortest(s: str, need: Mapping[str, int]) -> str:
    """Return the first shortest window from _tight_windows, or ""."""
    best: Optional[Span] = None
    for start, end in _tight_windows(s, need):
        if best is None or end - start < best[1] - best[0]:
            best = (start, end)
    return "" if best is None else s[best[0]:best[1]]


def _tight_windows(s: str, need: Mapping[str, int]) -> Iterator[Span]:
    """Yield, for each end that allows a cover, the shortest cover there.

    need must not be empty, and its counts must be positive.
    """
    # owed[c] > 0: copies still missing. owed[c] < 0: spare copies.
    owed = dict(need)
    missing = sum(owed.values())
    left = 0
    for right, ch in enumerate(s):
        if ch in owed:
            if owed[ch] > 0:
                missing -= 1
            owed[ch] -= 1
        if missing:
            continue
        # Drop left characters that are not needed or that have a spare copy.
        # The window covers t throughout, so missing stays at 0 from now on.
        while True:
            first = s[left]
            if first in owed:
                if owed[first] == 0:
                    break
                owed[first] += 1
            left += 1
        yield left, right + 1
