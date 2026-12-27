"""a105: Find anagrams of a word in a character stream.

Rules shared by every function (see Assumptions in question.md):
  * Positions are zero-based and count every accepted stream character.
  * Matching is exact unless a function says otherwise.
  * Bad input raises ValueError.
"""

from __future__ import annotations

import random
from collections import Counter, deque
from typing import Iterable, Iterator, Optional


# --------------------------------------------------------------------------
# Input checks
# --------------------------------------------------------------------------
def _check_target(target: str) -> None:
    if not isinstance(target, str) or not target:
        raise ValueError(f"target must be a non-empty string, got {target!r}")


def _check_char(char: str) -> None:
    if not isinstance(char, str) or len(char) != 1:
        raise ValueError(f"expected one character, got {char!r}")


# --------------------------------------------------------------------------
# Shared core: the last len(target) symbols and how far they are from a match
# --------------------------------------------------------------------------
class _Window:
    """Holds the most recent symbols and the number of target symbols missing.

    need[s] = (copies of s in the target) - (copies of s in the window).
    missing = sum of the positive values of need.
    """

    __slots__ = ("size", "_target_counts", "need", "missing", "recent")

    def __init__(self, target: Iterable[str]) -> None:
        self._target_counts = Counter(target)
        self.size = sum(self._target_counts.values())
        self.clear()

    def clear(self) -> None:
        self.need = dict(self._target_counts)
        self.missing = self.size
        self.recent: deque[str] = deque()

    def push(self, symbol: str) -> None:
        # Drop the oldest symbol first, so the window never exceeds its size.
        if len(self.recent) == self.size:
            old = self.recent.popleft()
            if old in self.need:
                self.need[old] += 1
                if self.need[old] > 0:  # a copy that the target needed
                    self.missing += 1
        self.recent.append(symbol)
        # Symbols outside the target get no entry, so memory stays bounded.
        if symbol in self.need:
            if self.need[symbol] > 0:
                self.missing -= 1
            self.need[symbol] -= 1

    def is_full(self) -> bool:
        return len(self.recent) == self.size


# --------------------------------------------------------------------------
# Base problem and variant 1 (chunks)
# --------------------------------------------------------------------------
class AnagramStream:
    """Watches a character stream for anagrams of one fixed target word."""

    def __init__(self, target: str) -> None:
        """Start with an empty stream. Raise ValueError for a bad target."""
        _check_target(target)
        self._window = _Window(target)
        self._count = 0  # characters accepted so far

    def feed(self, char: str) -> Optional[int]:
        """Accept the next character of the stream.

        Return the start position of the anagram that ends at this character,
        or None when there is none. Raise ValueError, and leave the stream as
        it was, when char is not a string of length 1.
        """
        _check_char(char)
        self._window.push(char)
        self._count += 1
        # missing == 0 can only happen when the window is full.
        return self._count - self._window.size if self._window.missing == 0 else None

    def feed_text(self, chunk: str) -> list[int]:
        """Accept a string of zero or more characters.

        Return, in increasing order, the start positions of all anagrams that
        end inside this chunk. Positions count from the start of the stream.
        Raise ValueError when chunk is not a string.
        """
        if not isinstance(chunk, str):
            raise ValueError(f"chunk must be a string, got {chunk!r}")
        starts = (self.feed(char) for char in chunk)
        return [start for start in starts if start is not None]


def find_anagrams(target: str, stream: Iterable[str]) -> Iterator[int]:
    """Yield the start position of every anagram of target in the stream.

    Each position is yielded before the next character is read. Overlapping
    anagrams are all reported. A bad target raises ValueError at the call.
    """
    detector = AnagramStream(target)

    def run() -> Iterator[int]:
        for char in stream:
            start = detector.feed(char)
            if start is not None:
                yield start

    return run()


# --------------------------------------------------------------------------
# Variant 2: occurrences that share no character
# --------------------------------------------------------------------------
def find_disjoint_anagrams(target: str, stream: Iterable[str]) -> Iterator[int]:
    """Yield start positions of anagrams that do not overlap each other.

    The stream is read from the left, and each anagram is taken as soon as it
    completes. The next one may start right after it. A bad target raises
    ValueError at the call.
    """
    _check_target(target)
    window = _Window(target)

    def run() -> Iterator[int]:
        for position, char in enumerate(stream):
            _check_char(char)
            window.push(char)
            if window.missing == 0:
                window.clear()  # its characters cannot be used again
                yield position - window.size + 1

    return run()


# --------------------------------------------------------------------------
# Variant 3: at most max_changes replacements
# --------------------------------------------------------------------------
def find_near_anagrams(
    target: str, stream: Iterable[str], max_changes: int
) -> Iterator[int]:
    """Yield the start of every run that is within max_changes of an anagram.

    A run has the length of target. It counts when replacing at most
    max_changes of its characters gives an anagram of target. A bad target, or
    a max_changes that is not an integer of 0 or more, raises ValueError at the
    call.
    """
    _check_target(target)
    if isinstance(max_changes, bool) or not isinstance(max_changes, int) or max_changes < 0:
        raise ValueError(f"max_changes must be an integer >= 0, got {max_changes!r}")
    window = _Window(target)

    def run() -> Iterator[int]:
        for position, char in enumerate(stream):
            _check_char(char)
            window.push(char)
            # The full test matters here: a short window can miss few symbols.
            if window.is_full() and window.missing <= max_changes:
                yield position - window.size + 1

    return run()


# --------------------------------------------------------------------------
# Variant 4: phrases
# --------------------------------------------------------------------------
def find_phrase_anagrams(
    target: str, stream: Iterable[str]
) -> Iterator[tuple[int, int]]:
    """Yield (first, last) stream positions of every phrase anagram.

    Only letters count, and letter case is ignored. Both positions are
    inclusive, both hold letters, and they count the skipped characters too.
    A target that is not a string or has no letter raises ValueError at the
    call.
    """
    _check_target(target)
    letters = [char.casefold() for char in target if char.isalpha()]
    if not letters:
        raise ValueError("target must contain at least one letter")
    window = _Window(letters)
    positions: deque[int] = deque(maxlen=window.size)

    def run() -> Iterator[tuple[int, int]]:
        for position, char in enumerate(stream):
            _check_char(char)
            if not char.isalpha():
                continue
            window.push(char.casefold())
            positions.append(position)
            if window.missing == 0:
                yield positions[0], position

    return run()


# --------------------------------------------------------------------------
# Variant 5: many targets
# --------------------------------------------------------------------------
class _LengthGroup:
    """All targets of one length, plus the counts of the current window."""

    __slots__ = ("size", "by_print", "counts", "fingerprint")

    def __init__(self, size: int) -> None:
        self.size = size
        # fingerprint -> list of (target counts, targets with those counts)
        self.by_print: dict[int, list[tuple[dict[str, int], list[str]]]] = {}
        self.counts: dict[str, int] = {}
        self.fingerprint = 0


class MultiAnagramStream:
    """Watches a character stream for anagrams of several target words."""

    def __init__(self, targets: Iterable[str]) -> None:
        """Start with an empty stream.

        Repeated targets count once. Raise ValueError for a single string, an
        empty collection, or a bad target.
        """
        if isinstance(targets, str):
            raise ValueError("expected a collection of targets, got a string")
        unique: list[str] = []
        seen: set[str] = set()
        for target in targets:
            _check_target(target)
            if target not in seen:
                seen.add(target)
                unique.append(target)
        if not unique:
            raise ValueError("at least one target is required")

        # Each target character gets a random 64-bit value. The sum of the
        # values does not depend on order, so anagrams share a sum.
        self._value = {
            char: random.getrandbits(64)
            for char in sorted({char for target in unique for char in target})
        }
        groups: dict[int, _LengthGroup] = {}
        for target in unique:
            group = groups.setdefault(len(target), _LengthGroup(len(target)))
            counts = dict(Counter(target))
            fingerprint = sum(self._value[char] for char in target)
            bucket = group.by_print.setdefault(fingerprint, [])
            for known_counts, names in bucket:
                if known_counts == counts:
                    names.append(target)
                    break
            else:
                bucket.append((counts, [target]))
        self._groups = [groups[size] for size in sorted(groups)]
        self._ring = [""] * self._groups[-1].size  # the most recent characters
        self._count = 0

    def feed(self, char: str) -> list[tuple[int, str]]:
        """Accept the next character of the stream.

        Return a (start, target) pair for every target that has an anagram
        ending at this character. Shorter targets come first, and targets of
        equal length keep their input order. Raise ValueError, and leave the
        stream as it was, when char is not a string of length 1.
        """
        _check_char(char)
        ring, value = self._ring, self._value
        found: list[tuple[int, str]] = []
        for group in self._groups:
            counts = group.counts
            if self._count >= group.size:
                # Read the leaving character before the ring is overwritten.
                old = ring[(self._count - group.size) % len(ring)]
                group.fingerprint -= value.get(old, 0)
                if counts[old] == 1:
                    del counts[old]  # keep equality tests exact
                else:
                    counts[old] -= 1
            counts[char] = counts.get(char, 0) + 1
            group.fingerprint += value.get(char, 0)
            start = self._count + 1 - group.size
            # A short window can never equal the counts of a full target.
            for target_counts, names in group.by_print.get(group.fingerprint, ()):
                if target_counts == counts:  # rules out a chance collision
                    found.extend((start, name) for name in names)
        ring[self._count % len(ring)] = char
        self._count += 1
        return found
