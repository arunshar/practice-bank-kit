"""Stop a streamed answer at the first stop sequence.

The stop sequences are compiled into an Aho-Corasick automaton. Its depth after
each character says how much text to hold back, so a stop that is split over
several chunks is found without buffering the stream. The same rules apply to
text, to token ids and to raw UTF-8 bytes.
"""

from __future__ import annotations

import codecs
from collections import deque
from typing import Deque, Dict, Hashable, Iterable, Iterator, List, Optional, Sequence, Tuple


class _Automaton:
    """A trie of patterns with failure links. It is read-only once built."""

    def __init__(self, patterns: Iterable[Sequence[Hashable]]) -> None:
        self.children: List[Dict[Hashable, int]] = [{}]
        self.depth: List[int] = [0]
        self.ends: List[bool] = [False]
        for pattern in patterns:
            node = 0
            for symbol in pattern:
                child = self.children[node].get(symbol)
                if child is None:
                    child = len(self.children)
                    self.children[node][symbol] = child
                    self.children.append({})
                    self.depth.append(self.depth[node] + 1)
                    self.ends.append(False)
                node = child
            self.ends[node] = True

        # Breadth-first order finishes the shallower nodes first.
        self.fail: List[int] = [0] * len(self.children)
        queue: Deque[int] = deque(self.children[0].values())
        while queue:
            node = queue.popleft()
            for symbol, child in self.children[node].items():
                self.fail[child] = self.step(self.fail[node], symbol)
                queue.append(child)

    def step(self, node: int, symbol: Hashable) -> int:
        """Return the node of the longest suffix that is still a trie path."""
        while node and symbol not in self.children[node]:
            node = self.fail[node]
        return self.children[node].get(symbol, 0)


def _build_automaton(patterns: Iterable[Sequence[Hashable]]) -> _Automaton:
    """Build the automaton from the patterns that can end a stream.

    A pattern is dropped when another one ends inside it, because the inner
    pattern always ends the stream first.
    """
    unique = list(dict.fromkeys(tuple(pattern) for pattern in patterns))
    full = _Automaton(unique)
    reachable = []
    for pattern in unique:
        node = 0
        for symbol in pattern[:-1]:
            node = full.step(node, symbol)
            if full.ends[node]:
                break
        else:
            reachable.append(pattern)
    return _Automaton(reachable)


class _Matcher:
    """Per-stream state: one automaton node and the symbols held back."""

    def __init__(self, automaton: _Automaton) -> None:
        self.automaton = automaton
        self.node = 0
        self.held: Deque[Hashable] = deque()
        self.matched: Optional[List[Hashable]] = None

    def push(self, symbol: Hashable) -> List[Hashable]:
        """Take one symbol and return the symbols that became safe."""
        self.node = self.automaton.step(self.node, symbol)
        self.held.append(symbol)
        # Hold back the longest suffix that could still grow into a stop.
        keep = self.automaton.depth[self.node]
        released = [self.held.popleft() for _ in range(len(self.held) - keep)]
        if self.automaton.ends[self.node]:
            self.matched = list(self.held)
            self.held.clear()
        return released

    def flush(self) -> List[Hashable]:
        released = list(self.held)
        self.held.clear()
        return released


class StopSequenceFilter:
    """Pass streamed text through until a stop sequence appears.

    stopped is True once a stop sequence has appeared, and matched is then
    that sequence. Before that, matched is None.
    """

    def __init__(self, stop_sequences: Iterable[str], include_stop: bool = False) -> None:
        """Prepare one stream.

        Raise ValueError when stop_sequences is a single string, or when an
        entry is empty or is not a string.
        """
        if isinstance(stop_sequences, (str, bytes)):
            raise ValueError("stop_sequences must be a collection of strings")
        stops = list(stop_sequences)
        for stop in stops:
            if not isinstance(stop, str) or not stop:
                raise ValueError("each stop sequence must be a non-empty string")
        self.stopped: bool = False
        self.matched: Optional[str] = None
        self._include_stop = include_stop
        self._finished = False
        self._matcher = _Matcher(_build_automaton(stops))

    def feed(self, chunk: str) -> str:
        """Take the next chunk and return the text that can be shown now.

        Return "" for every chunk after the stop. Raise ValueError when the
        chunk is not a string or when finish was already called.
        """
        if not isinstance(chunk, str):
            raise ValueError("chunk must be a string")
        if self._finished:
            raise ValueError("feed was called after finish")
        if self.stopped:
            return ""
        matcher = self._matcher
        released: List[str] = []
        for position, char in enumerate(chunk):
            released.extend(matcher.push(char))
            if matcher.matched is not None:
                self.stopped = True
                self.matched = "".join(matcher.matched)
                if self._include_stop:
                    return chunk[: position + 1]
                return "".join(released)
        if self._include_stop:
            return chunk  # The stop is shown too, so nothing has to wait.
        return "".join(released)

    def finish(self) -> str:
        """Report the end of the stream and return the text not yet returned.

        Return "" after a stop, and also on a second call.
        """
        if self._finished:
            return ""
        self._finished = True
        rest = "".join(self._matcher.flush())
        return "" if self._include_stop else rest


def stream_until_stop(
    chunks: Iterable[str], stop_sequences: Iterable[str], include_stop: bool = False
) -> Iterator[str]:
    """Yield the non-empty pieces of text to show, each as early as allowed.

    Do not read another chunk once a stop sequence has appeared.
    """
    text_filter = StopSequenceFilter(stop_sequences, include_stop)
    return _drive(chunks, text_filter)


def _drive(chunks: Iterable[str], text_filter: StopSequenceFilter) -> Iterator[str]:
    for chunk in chunks:
        if text_filter.stopped:
            return
        piece = text_filter.feed(chunk)
        if piece:
            yield piece
    tail = text_filter.finish()
    if tail:
        yield tail


def stream_token_ids_until_stop(
    token_ids: Iterable[int], stop_sequences: Iterable[Sequence[int]]
) -> Iterator[int]:
    """Yield token ids up to the first stop sequence of ids, which is left out.

    Do not read another id once a stop sequence has appeared. Raise ValueError
    for an empty stop sequence and for an id that is not an integer >= 0.
    """
    stops = [tuple(stop) for stop in stop_sequences]
    for stop in stops:
        if not stop:
            raise ValueError("each stop sequence must be non-empty")
        for token in stop:
            _check_token_id(token)
    return _drive_ids(token_ids, list(dict.fromkeys(stops)))


def _check_token_id(token: object) -> None:
    if isinstance(token, bool) or not isinstance(token, int) or token < 0:
        raise ValueError("a token id must be an integer >= 0")


def _drive_ids(token_ids: Iterable[int], stops: List[Tuple[int, ...]]) -> Iterator[int]:
    """Slide a window over the ids. It is just long enough to hold any stop."""
    longest = max(map(len, stops), default=1)
    window: List[int] = []
    for token in token_ids:
        _check_token_id(token)
        window.append(token)
        matched = max((len(stop) for stop in stops if tuple(window[-len(stop):]) == stop), default=0)
        if matched:
            yield from window[:-matched]
            return
        if len(window) >= longest:
            yield window.pop(0)
    yield from window


def stream_bytes_until_stop(
    byte_chunks: Iterable[bytes], stop_sequences: Iterable[str]
) -> Iterator[str]:
    """Yield text from UTF-8 chunks that may split a character.

    The stop rules match stream_until_stop. Invalid bytes become U+FFFD.
    """
    text_filter = StopSequenceFilter(stop_sequences)
    return _drive(_decode(byte_chunks), text_filter)


def _decode(byte_chunks: Iterable[bytes]) -> Iterator[str]:
    decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
    for chunk in byte_chunks:
        yield decoder.decode(chunk)
    yield decoder.decode(b"", final=True)
