"""Cut text at the first stop sequence, for whole strings and for streams.

The whole-string version uses str.find. The streaming version runs an
Aho-Corasick automaton, so each character costs amortized constant time and
only text that may still belong to a stop sequence is held back.
"""

from __future__ import annotations

import codecs
from collections import deque
from typing import Deque, Dict, Hashable, Iterable, Iterator, List, Optional, Sequence

Pattern = Sequence[Hashable]


def _validate_stops(stop_sequences: Iterable[str]) -> List[str]:
    """Return the stop sequences as a list, or raise ValueError."""
    if isinstance(stop_sequences, (str, bytes)):
        raise ValueError("stop_sequences must be a collection of strings")
    stops = list(stop_sequences)
    if any(not isinstance(stop, str) or not stop for stop in stops):
        raise ValueError("each stop sequence must be a non-empty string")
    return stops


def _validate_text(text: object) -> None:
    if not isinstance(text, str):
        raise ValueError("text must be a string")


def text_before_stop(text: str, stop_sequences: Iterable[str]) -> str:
    """Return the text before the stop sequence that begins earliest."""
    _validate_text(text)
    cut = len(text)
    for stop in _validate_stops(stop_sequences):
        # Text after the best cut so far cannot improve the answer.
        start = text.find(stop, 0, cut)
        if start != -1:
            cut = start
    return text[:cut]


class _StopTrie:
    """A trie over the stop sequences with Aho-Corasick failure links."""

    def __init__(self, patterns: Sequence[Pattern]) -> None:
        self.patterns = patterns
        self.children: List[Dict[Hashable, int]] = [{}]
        self.depth: List[int] = [0]
        self.match: List[Optional[int]] = [None]  # Pattern found at each node.
        for index, pattern in enumerate(patterns):
            self._insert(index, pattern)
        self.fail: List[int] = [0] * len(self.children)
        self._link()

    def _insert(self, index: int, pattern: Pattern) -> None:
        node = 0
        for symbol in pattern:
            if symbol not in self.children[node]:
                self.children[node][symbol] = len(self.children)
                self.children.append({})
                self.depth.append(self.depth[node] + 1)
                self.match.append(None)
            node = self.children[node][symbol]
        self.match[node] = index

    def _link(self) -> None:
        """Fill in the failure links in breadth-first order."""
        queue: Deque[int] = deque(self.children[0].values())
        while queue:
            node = queue.popleft()
            for symbol, child in self.children[node].items():
                self.fail[child] = self.advance(self.fail[node], symbol)
                queue.append(child)

    def advance(self, node: int, symbol: Hashable) -> int:
        """Return the node reached from node after reading symbol."""
        while node and symbol not in self.children[node]:
            node = self.fail[node]
        return self.children[node].get(symbol, 0)


def _reachable_patterns(patterns: List[Pattern]) -> List[Pattern]:
    """Keep the patterns that can win when the first one to end wins.

    A pattern with another pattern ending before its last symbol never wins,
    so keeping it would only delay the output.
    """
    trie = _StopTrie(patterns)
    kept: List[Pattern] = []
    for pattern in patterns:
        node = 0
        beaten = False
        for symbol in pattern[:-1]:
            node = trie.advance(node, symbol)
            if trie.match[node] is not None:
                beaten = True
                break
        if not beaten:
            kept.append(pattern)
    return kept


class _StreamMatcher:
    """Matching state for one stream of characters or token ids."""

    def __init__(self, patterns: Iterable[Pattern], first_to_end: bool = False) -> None:
        unique = list(dict.fromkeys(patterns))
        if first_to_end:
            unique = _reachable_patterns(unique)
        self.trie = _StopTrie(unique)
        self.first_to_end = first_to_end
        self.node = 0
        self.position = 0
        self.pending: Deque[Hashable] = deque()
        self.cut: Optional[int] = None
        self.winner: Optional[Pattern] = None
        self.done = False

    def push(self, symbol: Hashable) -> List[Hashable]:
        """Read one symbol and return the symbols that are now safe to emit."""
        self.pending.append(symbol)
        self.position += 1
        self.node = self.trie.advance(self.node, symbol)

        index = self.trie.match[self.node]
        if index is not None:
            pattern = self.trie.patterns[index]
            start = self.position - len(pattern)
            if self.cut is None or start < self.cut:
                self.cut = start
                self.winner = pattern

        # A stop sequence may still be in progress from this position.
        open_start = self.position - self.trie.depth[self.node]
        if self.cut is not None and (self.first_to_end or self.cut <= open_start):
            return self._close()
        return self._emit_until(open_start)

    def finish(self) -> List[Hashable]:
        """End the stream and return the symbols that are still owed."""
        if self.cut is not None:
            return self._close()
        return self._emit_until(self.position)

    def _emit_until(self, end: int) -> List[Hashable]:
        begin = self.position - len(self.pending)
        return [self.pending.popleft() for _ in range(end - begin)]

    def _close(self) -> List[Hashable]:
        assert self.cut is not None
        emitted = self._emit_until(self.cut)
        self.pending.clear()
        self.done = True
        return emitted


class StopSequenceFilter:
    """Pass streamed text through until the first stop sequence.

    The stop sequence that begins earliest wins. With first_to_end=True, the
    one that is complete first wins, and the longest wins a tie.
    """

    def __init__(self, stop_sequences: Iterable[str], first_to_end: bool = False) -> None:
        self.stopped: bool = False
        self.matched: Optional[str] = None
        self._finished = False
        self._matcher = _StreamMatcher(_validate_stops(stop_sequences), first_to_end)

    def feed(self, chunk: str) -> str:
        """Take the next chunk and return the text that can be shown now."""
        _validate_text(chunk)
        if self._finished:
            raise ValueError("feed was called after finish")
        if self.stopped:
            return ""
        shown: List[Hashable] = []
        for char in chunk:
            shown.extend(self._matcher.push(char))
            if self._matcher.done:
                self._record_stop()
                break
        return "".join(shown)  # type: ignore[arg-type]

    def finish(self) -> str:
        """Report the end of the stream and return the text still owed."""
        if self._finished or self.stopped:
            self._finished = True
            return ""
        self._finished = True
        rest = "".join(self._matcher.finish())  # type: ignore[arg-type]
        if self._matcher.done:
            self._record_stop()
        return rest

    def _record_stop(self) -> None:
        self.stopped = True
        self.matched = self._matcher.winner  # type: ignore[assignment]


def stream_before_stop(
    chunks: Iterable[str], stop_sequences: Iterable[str], first_to_end: bool = False
) -> Iterator[str]:
    """Return an iterator over the non-empty pieces of output.

    Stop sequences are validated right away. No chunk is read after the end of
    the output is settled.
    """
    return _run_filter(chunks, StopSequenceFilter(stop_sequences, first_to_end))


def _run_filter(chunks: Iterable[str], text_filter: StopSequenceFilter) -> Iterator[str]:
    for chunk in chunks:
        piece = text_filter.feed(chunk)
        if piece:
            yield piece
        if text_filter.stopped:
            return
    tail = text_filter.finish()
    if tail:
        yield tail


def stream_before_stop_relaxed(
    chunks: Iterable[str], stop_sequences: Iterable[str]
) -> Iterator[str]:
    """Return an iterator with the same joined output as stream_before_stop.

    A character may wait until L - 1 more characters have arrived, where L is
    the length of the longest stop sequence.
    """
    stops = _validate_stops(stop_sequences)
    longest = max((len(stop) for stop in stop_sequences), default=1)
    return _run_relaxed(chunks, stops, longest)


def _run_relaxed(chunks: Iterable[str], stops: List[str], longest: int) -> Iterator[str]:
    options = tuple(stops)
    window = ""
    for chunk in chunks:
        _validate_text(chunk)
        window += chunk
        # Every position with `longest` characters in view can be decided.
        decided = max(0, len(window) - longest + 1)
        for start in range(decided):
            if window.startswith(options, start):
                if start:
                    yield window[:start]
                return
        if decided:
            yield window[:decided]
            window = window[decided:]
    tail = text_before_stop(window, stops)
    if tail:
        yield tail


def stream_bytes_before_stop(
    byte_chunks: Iterable[bytes], stop_sequences: Iterable[str]
) -> Iterator[str]:
    """Return an iterator over text from UTF-8 chunks that may split a character.

    Invalid or unfinished bytes become U+FFFD.
    """
    return _run_filter(_decode(byte_chunks), StopSequenceFilter(stop_sequences))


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
    """Return an iterator over the ids before the stop that begins earliest."""
    stops: List[Pattern] = []
    for stop in stop_sequences:
        if not isinstance(stop, (list, tuple)) or not stop:
            raise ValueError("each stop sequence must be a non-empty list or tuple of ids")
        for token in stop:
            _validate_token_id(token)
        stops.append(tuple(stop))
    return _run_ids(token_ids, _StreamMatcher(stops))


def _validate_token_id(token: object) -> None:
    if isinstance(token, bool) or not isinstance(token, int) or token < 0:
        raise ValueError("a token id must be an integer >= 0")


def _run_ids(token_ids: Iterable[int], matcher: _StreamMatcher) -> Iterator[int]:
    for token in token_ids:
        _validate_token_id(token)
        yield from matcher.push(token)  # type: ignore[misc]
        if matcher.done:
            return
    yield from matcher.finish()  # type: ignore[misc]
