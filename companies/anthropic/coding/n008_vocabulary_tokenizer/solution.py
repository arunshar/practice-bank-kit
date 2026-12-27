"""Turn text into vocabulary ids by taking the longest token at each position."""

from __future__ import annotations

import codecs
import heapq
from functools import partial
from typing import Callable, Iterable, Mapping, Sequence

# The vocabulary key that holds the id for unknown characters.
UNK = "UNK"


def check_vocab(vocab: Mapping[str, int]) -> None:
    """Return None for a valid vocabulary and raise ValueError otherwise.

    Each key must be a non-empty string. Each id must be an int, and a bool is
    not accepted. No two keys may share an id. The key UNK may be missing.
    """
    seen: set[int] = set()
    for token, token_id in vocab.items():
        if not isinstance(token, str) or token == "":
            raise ValueError(f"token must be a non-empty string: {token!r}")
        if not isinstance(token_id, int) or isinstance(token_id, bool):
            raise ValueError(f"id of {token!r} must be an int: {token_id!r}")
        if token_id in seen:
            raise ValueError(f"id {token_id} is used by more than one token")
        seen.add(token_id)


def _unknown_id(vocab: Mapping[str, int]) -> int:
    """Look up the unknown id at the moment it is needed."""
    if UNK not in vocab:
        raise ValueError("the text needs an unknown id, but UNK is missing")
    return vocab[UNK]


def tokenize(text: str, vocab: Mapping[str, int]) -> list[int]:
    """Return the ids of the longest-match split of text, from left to right.

    An unmatched character gives vocab[UNK] and uses up one character. The key
    UNK itself never matches text. Raise ValueError for an invalid vocabulary,
    or when an unknown id is needed and UNK is missing.
    """
    check_vocab(vocab)
    # Leaving the sentinel out here means that no later line can match it.
    tokens = {token: i for token, i in vocab.items() if token != UNK}
    max_len = max(map(len, tokens), default=0)

    ids: list[int] = []
    start = 0
    while start < len(text):
        # Try the longest candidate first, so the first hit is the answer.
        for end in range(min(len(text), start + max_len), start, -1):
            token_id = tokens.get(text[start:end])
            if token_id is not None:  # An id of 0 is a real id.
                ids.append(token_id)
                start = end
                break
        else:
            ids.append(_unknown_id(vocab))
            start += 1
    return ids


def collapse_unknown(ids: Iterable[int], unknown_id: int) -> list[int]:
    """Return ids with each run of adjacent unknown_id values cut to one.

    Repeats of any other id stay as they are.
    """
    result: list[int] = []
    for token_id in ids:
        if token_id == unknown_id and result and result[-1] == unknown_id:
            continue
        result.append(token_id)
    return result


def tokenize_merged(text: str, vocab: Mapping[str, int]) -> list[int]:
    """Return tokenize(text, vocab) with each run of unknown ids cut to one.

    The runs are merged while the text is read, without a second pass. The
    errors are the same as for tokenize.
    """
    check_vocab(vocab)
    tokens = {token: i for token, i in vocab.items() if token != UNK}
    max_len = max(map(len, tokens), default=0)

    ids: list[int] = []
    in_unknown_run = False
    start = 0
    while start < len(text):
        for end in range(min(len(text), start + max_len), start, -1):
            token_id = tokens.get(text[start:end])
            if token_id is not None:
                ids.append(token_id)
                in_unknown_run = False
                start = end
                break
        else:
            if not in_unknown_run:
                ids.append(_unknown_id(vocab))
                in_unknown_run = True
            start += 1
    return ids


def detokenize(
    ids: Iterable[int], vocab: Mapping[str, int], unknown_text: str = UNK
) -> str:
    """Return the joined token strings for ids.

    The id vocab[UNK] becomes unknown_text. Raise ValueError for an invalid
    vocabulary or for an id that the vocabulary does not hold.
    """
    check_vocab(vocab)
    text_of = {token_id: token for token, token_id in vocab.items()}
    if UNK in vocab:
        text_of[vocab[UNK]] = unknown_text
    pieces: list[str] = []
    for token_id in ids:
        if token_id not in text_of:
            raise ValueError(f"id {token_id!r} is not in the vocabulary")
        pieces.append(text_of[token_id])
    return "".join(pieces)


class _Trie:
    """Trie nodes are numbers, and node 0 is the root."""

    def __init__(self, vocab: Mapping[str, int]) -> None:
        self.children: list[dict[str, int]] = [{}]
        self.token_id: list[int | None] = [None]
        for token, token_id in vocab.items():
            if token == UNK:
                continue
            node = 0
            for char in token:
                child = self.children[node].get(char)
                if child is None:
                    child = len(self.children)
                    self.children[node][char] = child
                    self.children.append({})
                    self.token_id.append(None)
                node = child
            self.token_id[node] = token_id


class Tokenizer:
    """A vocabulary that is prepared once and then used for many texts."""

    def __init__(self, vocab: Mapping[str, int]) -> None:
        """Prepare a copy of vocab. Raise ValueError when it is invalid."""
        check_vocab(vocab)
        self._vocab = dict(vocab)
        self._trie = _Trie(self._vocab)

    def encode(self, text: str) -> list[int]:
        """Return the same ids and raise the same errors as tokenize."""
        children, token_id = self._trie.children, self._trie.token_id
        ids: list[int] = []
        start = 0
        while start < len(text):
            node = 0
            best_id: int | None = None
            best_end = start + 1  # An unknown uses up one character.
            for position in range(start, len(text)):
                child = children[node].get(text[position])
                if child is None:
                    break  # No longer token can start here.
                node = child
                if token_id[node] is not None:
                    best_id, best_end = token_id[node], position + 1
            ids.append(_unknown_id(self._vocab) if best_id is None else best_id)
            start = best_end
        return ids


class StreamTokenizer:
    """A tokenizer for UTF-8 bytes that arrive in chunks of any size."""

    def __init__(
        self, vocab: Mapping[str, int], merge_unknown: bool = False
    ) -> None:
        """Prepare an empty stream. Raise ValueError when vocab is invalid.

        With merge_unknown, each run of unknown ids is cut to one, also when
        the run crosses a chunk border.
        """
        check_vocab(vocab)
        self._vocab = dict(vocab)
        self._merge = merge_unknown
        trie = _Trie(self._vocab)
        self._children = trie.children
        # When the text leaves the trie at node v, the ids in _emit[v] are
        # settled, and the characters that remain spell the node _fall[v].
        # None stands for an unknown character.
        size = len(self._children)
        self._emit: list[list[int | None]] = [[] for _ in range(size)]
        self._fall = [0] * size
        self._link(trie.token_id)
        self._decoder = codecs.getincrementaldecoder("utf-8")()
        self._node = 0
        self._in_unknown_run = False
        self._finished = False

    def _link(self, token_id: list[int | None]) -> None:
        """Fill _emit and _fall from shallow nodes to deep nodes."""
        queue = [0]
        for parent in queue:  # The list grows while the loop reads it.
            for char, node in self._children[parent].items():
                queue.append(node)
                own_id = token_id[node]
                if own_id is not None:
                    # The whole path is a token, so it is the longest match.
                    self._emit[node] = [own_id]
                    continue
                if parent == 0:
                    # One character that is not a token is one unknown.
                    self._emit[node] = [None]
                    continue
                # The path is the parent's path plus char. Settle what the
                # parent settles, then keep falling until char fits.
                emitted = list(self._emit[parent])
                state = self._fall[parent]
                while state != 0 and char not in self._children[state]:
                    emitted += self._emit[state]
                    state = self._fall[state]
                if char in self._children[state]:
                    self._fall[node] = self._children[state][char]
                else:
                    emitted.append(None)
                self._emit[node] = emitted

    def _put(self, settled: Iterable[int | None], out: list[int]) -> None:
        for token_id in settled:
            if token_id is not None:
                out.append(token_id)
                self._in_unknown_run = False
            elif not (self._merge and self._in_unknown_run):
                out.append(_unknown_id(self._vocab))
                self._in_unknown_run = True

    def _read(self, text: str, out: list[int]) -> None:
        for char in text:
            while self._node != 0 and char not in self._children[self._node]:
                self._put(self._emit[self._node], out)
                self._node = self._fall[self._node]
            child = self._children[self._node].get(char)
            if child is None:
                self._put([None], out)
                continue
            self._node = child
            if not self._children[child]:
                # Nothing longer exists below a leaf, so do not wait.
                self._put(self._emit[child], out)
                self._node = self._fall[child]

    def feed(self, chunk: bytes) -> list[int]:
        """Return the ids that chunk settles, in text order.

        An id is settled as soon as no later character can change it. The
        bytes of an incomplete character wait for the rest. Raise ValueError for
        bytes that are not UTF-8, when an unknown id is needed and UNK is
        missing, or after finish. Do not use the stream again after an error.
        """
        if self._finished:
            raise ValueError("the stream is finished")
        out: list[int] = []
        self._read(self._decoder.decode(chunk), out)
        return out

    def finish(self) -> list[int]:
        """Return the remaining ids and close the stream.

        The results of all feed calls plus this result equal the ids of the
        whole text. Raise ValueError when the last character is incomplete, or
        when the stream is already finished.
        """
        if self._finished:
            raise ValueError("the stream is finished")
        self._finished = True
        out: list[int] = []
        self._read(self._decoder.decode(b"", final=True), out)
        while self._node != 0:
            self._put(self._emit[self._node], out)
            self._node = self._fall[self._node]
        return out


def balanced_batches(sizes: Sequence[int], batch_count: int) -> list[list[int]]:
    """Return batch_count lists that together hold each index of sizes once.

    The largest batch total is at most 4/3 of the smallest possible largest
    total. Indices ascend inside a batch, and a batch may be empty. Raise
    ValueError when batch_count is below 1 or a size is negative.
    """
    if batch_count < 1:
        raise ValueError("batch_count must be at least 1")
    if any(size < 0 for size in sizes):
        raise ValueError("sizes must not be negative")
    batches: list[list[int]] = [[] for _ in range(batch_count)]
    loads = [(0, batch) for batch in range(batch_count)]
    # Place big items first, each one into the lightest batch so far.
    for index in sorted(range(len(sizes)), key=lambda i: -sizes[i]):
        load, batch = heapq.heappop(loads)
        batches[batch].append(index)
        heapq.heappush(loads, (load + sizes[index], batch))
    for batch_items in batches:
        batch_items.sort()
    return batches


def _encode_batch(
    vocab: Mapping[str, int], texts: Sequence[str]
) -> list[list[int]]:
    """Encode one batch. It is a top-level function so that it can be pickled."""
    tokenizer = Tokenizer(vocab)
    return [tokenizer.encode(text) for text in texts]


def tokenize_many(
    texts: Sequence[str],
    vocab: Mapping[str, int],
    batch_count: int = 1,
    run_map: Callable[..., Iterable[list[list[int]]]] = map,
) -> list[list[int]]:
    """Return [tokenize(text, vocab) for text in texts], in the input order.

    The texts are split into batch_count batches. run_map(function, batches)
    runs them and returns the results in batch order, as the built-in map and
    the map method of an executor do. Raise ValueError when batch_count is
    below 1 or vocab is invalid.
    """
    check_vocab(vocab)
    batches = balanced_batches([len(text) for text in texts], batch_count)
    batches = [batch for batch in batches if batch]
    work = [[texts[index] for index in batch] for batch in batches]
    results: list[list[int]] = [[] for _ in texts]
    for batch, encoded in zip(batches, run_map(partial(_encode_batch, dict(vocab)), work)):
        for index, ids in zip(batch, encoded):
            results[index] = ids
    return results
