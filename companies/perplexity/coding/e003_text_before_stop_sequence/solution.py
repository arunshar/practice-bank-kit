"""e003: return the text before the first stop sequence, whole or streamed."""

from __future__ import annotations

import codecs
from collections import deque
from typing import Deque, Dict, Hashable, Iterable, Iterator, List, Optional, Sequence


def _check_stops(stop_sequences: Iterable[str]) -> List[str]:
    if isinstance(stop_sequences, (str, bytes)):
        raise ValueError("stop_sequences must be a collection of strings")
    stops = list(stop_sequences)
    for stop in stops:
        if not isinstance(stop, str) or not stop:
            raise ValueError("each stop sequence must be a non-empty string")
    return stops


def _check_chunk(chunk: object) -> None:
    if not isinstance(chunk, str):
        raise ValueError("text must be a string")


# ---------------------------------------------------------------- Part 1


def text_before_stop(text: str, stop_sequences: Iterable[str]) -> str:
    """Return the text before the stop sequence that begins earliest.

    Return the whole text when no stop sequence occurs. Raise ValueError when
    text is not a string, when stop_sequences is a single string, or when an
    entry is empty or is not a string.
    """
    _check_chunk(text)
    cut = len(text)
    for stop in _check_stops(stop_sequences):
        # Only a start before the current cut can improve the answer, so the
        # search window ends where such a match would have to end.
        start = text.find(stop, 0, cut + len(stop) - 1)
        if start != -1:
            cut = start
    return text[:cut]


# ---------------------------------------------------------------- Part 2


class _Automaton:
    """Aho-Corasick automaton: a trie plus failure links. Read-only once built."""

    def __init__(self, patterns: Sequence[Sequence[Hashable]]) -> None:
        self.patterns = patterns
        self.children: List[Dict[Hashable, int]] = [{}]
        self.depth: List[int] = [0]
        # longest[v] is the index of the longest pattern that is a suffix of
        # node v's string, or None.
        self.longest: List[Optional[int]] = [None]
        for index, pattern in enumerate(patterns):
            node = 0
            for symbol in pattern:
                child = self.children[node].get(symbol)
                if child is None:
                    child = len(self.children)
                    self.children[node][symbol] = child
                    self.children.append({})
                    self.depth.append(self.depth[node] + 1)
                    self.longest.append(None)
                node = child
            self.longest[node] = index

        # Breadth-first order guarantees that a failure target, which is
        # shallower than its node, is finished before the node needs it.
        self.fail: List[int] = [0] * len(self.children)
        queue: Deque[int] = deque(self.children[0].values())
        while queue:
            node = queue.popleft()
            if self.longest[node] is None:
                self.longest[node] = self.longest[self.fail[node]]
            for symbol, child in self.children[node].items():
                self.fail[child] = self.step(self.fail[node], symbol)
                queue.append(child)

    def step(self, node: int, symbol: Hashable) -> int:
        """Return the node of the longest suffix that is still a trie path."""
        while node and symbol not in self.children[node]:
            node = self.fail[node]
        return self.children[node].get(symbol, 0)


def _without_beaten_patterns(patterns: Sequence[Sequence[Hashable]]) -> List[Sequence[Hashable]]:
    """Drop each pattern that has another one ending before its last symbol.

    Under the first-to-end rule such a pattern can never win. Keeping it would
    hold text back for no reason.
    """
    full = _Automaton(patterns)
    kept: List[Sequence[Hashable]] = []
    for pattern in patterns:
        node = 0
        for symbol in pattern[:-1]:
            node = full.step(node, symbol)
            if full.longest[node] is not None:
                break
        else:
            kept.append(pattern)
    return kept


class _Scanner:
    """State of one stream: a trie node, the held symbols and the best stop."""

    def __init__(self, patterns: Iterable[Sequence[Hashable]], first_to_end: bool = False) -> None:
        unique: List[Sequence[Hashable]] = list(dict.fromkeys(patterns))
        if first_to_end:
            unique = _without_beaten_patterns(unique)
        self.automaton = _Automaton(unique)
        self.first_to_end = first_to_end
        self.node = 0
        self.read = 0  # Number of symbols read so far.
        self.held: Deque[Hashable] = deque()  # The last symbols read.
        self.cut: Optional[int] = None  # Earliest start of a complete stop.
        self.winner: Optional[int] = None  # Index of that stop.
        self.settled = False

    def push(self, symbol: Hashable) -> List[Hashable]:
        """Take one symbol and return the symbols that became safe."""
        automaton = self.automaton
        self.node = automaton.step(self.node, symbol)
        self.held.append(symbol)
        self.read += 1

        found = automaton.longest[self.node]
        if found is not None:
            start = self.read - len(automaton.patterns[found])
            if self.cut is None or start < self.cut:
                self.cut, self.winner = start, found

        # The earliest position where a stop may still be in progress.
        open_start = self.read - automaton.depth[self.node]
        if self.cut is not None and (self.first_to_end or self.cut <= open_start):
            return self._settle(self.cut)
        return self._release_until(open_start)

    def finish(self) -> List[Hashable]:
        """End the stream and return the symbols still owed."""
        if self.cut is not None:
            return self._settle(self.cut)
        return self._release_until(self.read)

    def _release_until(self, position: int) -> List[Hashable]:
        first_held = self.read - len(self.held)
        return [self.held.popleft() for _ in range(position - first_held)]

    def _settle(self, cut: int) -> List[Hashable]:
        released = self._release_until(cut)
        self.held.clear()
        self.settled = True
        return released


class StopSequenceFilter:
    """Pass streamed text through until the first stop sequence.

    stopped is True once a stop sequence has settled the end of the output,
    and matched is then that sequence. Before that, matched is None.
    """

    def __init__(self, stop_sequences: Iterable[str], first_to_end: bool = False) -> None:
        """Prepare one stream.

        The stop sequence that begins earliest wins. With first_to_end=True,
        the one that is complete first wins, and the longest wins a tie. Raise
        ValueError when stop_sequences is a single string, or when an entry is
        empty or is not a string.
        """
        self.stopped: bool = False
        self.matched: Optional[str] = None
        self._finished = False
        self._scanner = _Scanner(_check_stops(stop_sequences), first_to_end)

    def feed(self, chunk: str) -> str:
        """Take the next chunk and return the text that can be shown now.

        Return "" once stopped is True. Raise ValueError when the chunk is not
        a string or when finish was already called.
        """
        _check_chunk(chunk)
        if self._finished:
            raise ValueError("feed was called after finish")
        if self.stopped:
            return ""
        released: List[Hashable] = []
        for char in chunk:
            released.extend(self._scanner.push(char))
            if self._scanner.settled:
                self._record_stop()
                break
        return "".join(released)  # type: ignore[arg-type]

    def finish(self) -> str:
        """Report the end of the stream and return the text still owed.

        Return "" when stopped was already True, and also on a second call.
        """
        if self._finished or self.stopped:
            self._finished = True
            return ""
        self._finished = True
        rest = "".join(self._scanner.finish())  # type: ignore[arg-type]
        if self._scanner.settled:
            self._record_stop()
        return rest

    def _record_stop(self) -> None:
        winner = self._scanner.winner
        assert winner is not None
        self.stopped = True
        self.matched = self._scanner.automaton.patterns[winner]  # type: ignore[assignment]


def stream_before_stop(
    chunks: Iterable[str], stop_sequences: Iterable[str], first_to_end: bool = False
) -> Iterator[str]:
    """Return an iterator over the non-empty pieces, each as early as allowed.

    Do not read another chunk once the end of the output is settled. The
    winner rule and the errors match StopSequenceFilter.
    """
    # The filter is built here, so bad stops raise before the first next().
    return _drive(chunks, StopSequenceFilter(stop_sequences, first_to_end))


def _drive(chunks: Iterable[str], text_filter: StopSequenceFilter) -> Iterator[str]:
    for chunk in chunks:
        piece = text_filter.feed(chunk)
        if piece:
            yield piece
        if text_filter.stopped:
            return
    tail = text_filter.finish()
    if tail:
        yield tail


# -------------------------------------------------------------- Variants


def stream_before_stop_relaxed(
    chunks: Iterable[str], stop_sequences: Iterable[str]
) -> Iterator[str]:
    """Return an iterator whose joined pieces equal those of stream_before_stop.

    A character may wait until L - 1 more characters have arrived, where L is
    the length of the longest stop sequence. No piece is empty. The errors
    match StopSequenceFilter.
    """
    return _drive_relaxed(chunks, _check_stops(stop_sequences))


def _drive_relaxed(chunks: Iterable[str], stops: List[str]) -> Iterator[str]:
    options = tuple(stops)
    longest = max(map(len, stops), default=1)
    held = ""
    for chunk in chunks:
        _check_chunk(chunk)
        held += chunk
        # A position with `longest` characters in view can be decided for good.
        decided = max(0, len(held) - longest + 1)
        for start in range(decided):
            if held.startswith(options, start):
                if start:
                    yield held[:start]
                return
        if decided:
            yield held[:decided]
            held = held[decided:]
    tail = text_before_stop(held, stops)
    if tail:
        yield tail


def stream_bytes_before_stop(
    byte_chunks: Iterable[bytes], stop_sequences: Iterable[str]
) -> Iterator[str]:
    """Return an iterator over text from UTF-8 chunks that may split a character.

    The stop rules match stream_before_stop. Invalid bytes become U+FFFD.
    Raise ValueError for a chunk that is not bytes.
    """
    return _drive(_decode(byte_chunks), StopSequenceFilter(stop_sequences))


def _decode(byte_chunks: Iterable[bytes]) -> Iterator[str]:
    decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
    for chunk in byte_chunks:
        if not isinstance(chunk, (bytes, bytearray)):
            raise ValueError("each chunk must be bytes")
        yield decoder.decode(chunk)
    yield decoder.decode(b"", final=True)


def stream_token_ids_before_stop(
    token_ids: Iterable[int], stop_sequences: Iterable[Sequence[int]]
) -> Iterator[int]:
    """Return an iterator over the ids before the stop that begins earliest.

    Do not read another id once the end of the output is settled. Raise
    ValueError for a stop sequence that is empty or is not a list or tuple,
    and for an id that is not an integer >= 0.
    """
    stops = []
    for stop in stop_sequences:
        if not isinstance(stop, (list, tuple)):
            raise ValueError("each stop sequence must be a list or tuple of ids")
        stops.append(tuple(stop))
    for stop in stops:
        if not stop:
            raise ValueError("each stop sequence must be non-empty")
        for token in stop:
            _check_token_id(token)
    return _drive_ids(token_ids, _Scanner(stops))


def _check_token_id(token: object) -> None:
    if isinstance(token, bool) or not isinstance(token, int) or token < 0:
        raise ValueError("a token id must be an integer >= 0")


def _drive_ids(token_ids: Iterable[int], scanner: _Scanner) -> Iterator[int]:
    for token in token_ids:
        _check_token_id(token)
        yield from scanner.push(token)  # type: ignore[misc]
        if scanner.settled:
            return
    yield from scanner.finish()  # type: ignore[misc]
