"""Build a target string from the fewest substrings of a source string.

A range (start, end) is 0-based and includes both ends, so it stands for
source[start:end + 1].
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple, Union

Range = Tuple[int, int]


def fewest_ranges(source: str, target: str) -> Optional[List[Range]]:
    """Return the fewest ranges of source whose substrings, joined in order,
    spell target. Return None when no list of ranges can spell it. An empty
    target returns [].

    When several shortest lists exist, return the one whose first piece is
    longest, then whose second piece is longest, and so on. When a piece occurs
    several times in source, return its leftmost occurrence.

    Both strings may hold up to 100,000 characters.
    """
    return SourceIndex(source).ranges(target)


def fewest_ranges_small(source: str, target: str) -> Optional[List[Range]]:
    """Return the same value as fewest_ranges. Both strings hold at most 200
    characters."""
    size = len(target)
    # best[i] is the fewest pieces that spell target[i:], or None.
    # piece_end[i] is where the first of those pieces ends (exclusive).
    best: List[Optional[int]] = [None] * size + [0]
    piece_end = [0] * size
    for start in range(size - 1, -1, -1):
        for end in range(start + 1, size + 1):
            if target[start:end] not in source:
                break  # A longer piece from here cannot occur either.
            rest = best[end]
            if rest is None:
                continue
            current = best[start]
            # "<=" lets a longer piece win a tie.
            if current is None or rest + 1 <= current:
                best[start] = rest + 1
                piece_end[start] = end
    if best[0] is None:
        return None
    ranges: List[Range] = []
    start = 0
    while start < size:
        end = piece_end[start]
        first = source.find(target[start:end])
        ranges.append((first, first + end - start - 1))
        start = end
    return ranges


def fewest_ranges_with_literals(
    source: str, target: str
) -> List[Union[Range, str]]:
    """Return the shortest list that spells target when a character that does
    not occur in source is written as itself.

    Each such character becomes its own one-character string in the list. Every
    other entry is a range of source. A character that does occur in source must
    be covered by a range. The tie rules of fewest_ranges apply. An empty target
    returns [].
    """
    index = SourceIndex(source)
    known = set(source)
    pieces: List[Union[Range, str]] = []
    start = 0
    while start < len(target):
        if target[start] not in known:
            pieces.append(target[start])
            start += 1
            continue
        piece = index._longest_piece(target, start)
        assert piece is not None  # target[start] occurs in source.
        pieces.append(piece)
        start += piece[1] - piece[0] + 1
    return pieces


def ranges_after_target_deletion(
    source: str, target: str, position: int
) -> Optional[List[Range]]:
    """Return fewest_ranges for the same source and for target without the
    character at position.

    Raise ValueError unless 0 <= position < len(target).
    """
    return fewest_ranges(source, _without(target, position))


def ranges_after_source_deletion(
    source: str, target: str, position: int
) -> Optional[List[Range]]:
    """Return fewest_ranges for the same target and for source without the
    character at position. The ranges refer to the shortened source.

    Raise ValueError unless 0 <= position < len(source).
    """
    return fewest_ranges(_without(source, position), target)


def counts_after_each_target_deletion(
    source: str, target: str
) -> List[Optional[int]]:
    """Return one entry per position of target. Entry i is the fewest pieces
    that spell target without its character at i, or None when no pieces can.

    An empty target returns [].
    """
    size = len(target)
    index = SourceIndex(source)
    # before[i] is the fewest pieces for target[:i].
    before = index._prefix_counts(target)
    # after_reversed[k] is the fewest pieces for the last k characters.
    after_reversed = SourceIndex(source[::-1])._prefix_counts(target[::-1])

    # Counts never fall as a prefix grows, so each count covers one block of
    # prefix lengths. Keep the longest prefix for each count.
    longest_before = _longest_prefix_per_count(before)
    longest_after = _longest_prefix_per_count(after_reversed)

    answers: List[Optional[int]] = []
    for position in range(size):
        left = before[position]
        right = after_reversed[size - position - 1]
        if left is None or right is None:
            answers.append(None)
            continue
        total = left + right
        if left and right:
            # One piece can be saved only if a single piece crosses the gap.
            # Test the shortest crossing piece that would save one.
            start = longest_before[left - 1]
            end = size - longest_after[right - 1]
            crossing = target[start:position] + target[position + 1:end]
            if index.contains(crossing):
                total -= 1
        answers.append(total)
    return answers


class SourceIndex:
    """Answers questions about one source and many targets."""

    def __init__(self, source: str) -> None:
        """Store what is needed to answer calls about this source."""
        # This is a suffix automaton. Every path from state 0 spells a substring of
        # source, and every substring of source has exactly one such path.
        self._next: List[Dict[str, int]] = [{}]
        self._link: List[int] = [-1]
        self._length: List[int] = [0]
        # Index in source where the first occurrence of the state's strings ends.
        self._first_end: List[int] = [-1]
        last = 0
        for position, letter in enumerate(source):
            last = self._extend(last, letter, position)

    def ranges(self, target: str) -> Optional[List[Range]]:
        """Return the same value as fewest_ranges for the stored source."""
        ranges: List[Range] = []
        start = 0
        while start < len(target):
            piece = self._longest_piece(target, start)
            if piece is None:
                return None
            ranges.append(piece)
            start += piece[1] - piece[0] + 1
        return ranges

    def contains(self, text: str) -> bool:
        """Return True if text is a substring of the stored source. An empty
        text returns True."""
        state = 0
        for letter in text:
            following = self._next[state].get(letter)
            if following is None:
                return False
            state = following
        return True

    def _add_state(
        self, edges: Dict[str, int], link: int, length: int, first_end: int
    ) -> int:
        self._next.append(edges)
        self._link.append(link)
        self._length.append(length)
        self._first_end.append(first_end)
        return len(self._next) - 1

    def _extend(self, last: int, letter: str, position: int) -> int:
        """Add one more source character and return the state of the whole
        prefix."""
        current = self._add_state({}, 0, position + 1, position)
        state = last
        while state != -1 and letter not in self._next[state]:
            self._next[state][letter] = current
            state = self._link[state]
        if state == -1:
            return current
        other = self._next[state][letter]
        if self._length[other] == self._length[state] + 1:
            self._link[current] = other
            return current
        # Split the shorter strings of `other` into a state of their own. They
        # have occurred before, so they keep the earlier first end.
        clone = self._add_state(
            dict(self._next[other]),
            self._link[other],
            self._length[state] + 1,
            self._first_end[other],
        )
        while state != -1 and self._next[state].get(letter) == other:
            self._next[state][letter] = clone
            state = self._link[state]
        self._link[other] = clone
        self._link[current] = clone
        return current

    def _longest_piece(self, target: str, start: int) -> Optional[Range]:
        """Return the leftmost range of the longest piece that matches target
        from start, or None when target[start] is not in source."""
        state = 0
        end = start
        while end < len(target):
            following = self._next[state].get(target[end])
            if following is None:
                break
            state = following
            end += 1
        if end == start:
            return None
        last = self._first_end[state]
        return (last - (end - start) + 1, last)

    def _prefix_counts(self, target: str) -> List[Optional[int]]:
        """Return the fewest pieces for every prefix of target."""
        counts: List[Optional[int]] = [0]
        pieces = 0
        start = 0
        while start < len(target):
            piece = self._longest_piece(target, start)
            if piece is None:
                # Every longer prefix also holds this missing character.
                counts.extend([None] * (len(target) - start))
                break
            pieces += 1
            length = piece[1] - piece[0] + 1
            counts.extend([pieces] * length)
            start += length
        return counts


def _without(text: str, position: int) -> str:
    # A negative index would silently count from the end, so reject it.
    if not 0 <= position < len(text):
        raise ValueError(f"position {position} is outside 0..{len(text) - 1}")
    return text[:position] + text[position + 1:]


def _longest_prefix_per_count(counts: List[Optional[int]]) -> List[int]:
    """Return, for each count, the longest prefix length that has it."""
    longest: List[int] = []
    for length, count in enumerate(counts):
        if count is None:
            break
        if count == len(longest):
            longest.append(length)
        else:
            longest[count] = length
    return longest
