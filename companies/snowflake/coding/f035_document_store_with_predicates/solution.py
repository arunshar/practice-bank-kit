"""f035: Document store with predicate queries."""

from __future__ import annotations

import heapq
import zlib
from typing import Callable

ReadFile = Callable[[str], str]

_BINDING = {"||": 1, "&&": 2, "!": 3}
_NO_FILES: frozenset[str] = frozenset()


def _is_word_char(ch: str) -> bool:
    return ch.isalnum() or ch == "_"


def split_words(text: str) -> list[str]:
    """Return the words of text in order, repeats included.

    A word is a longest run of letters, digits and underscores. Each word is
    returned in case-folded form, so "Red" and "RED" both give "red".
    """
    words: list[str] = []
    start = -1  # Start of the current word, or -1 between words.
    for i, ch in enumerate(text):
        if _is_word_char(ch):
            if start < 0:
                start = i
        elif start >= 0:
            words.append(text[start:i].casefold())
            start = -1
    if start >= 0:
        words.append(text[start:].casefold())
    return words


def _tokenize(predicate: str, allow_grouping: bool) -> list[str]:
    """Split a predicate into terms and operators."""
    tokens: list[str] = []
    i = 0
    while i < len(predicate):
        ch = predicate[i]
        if ch.isspace():
            i += 1
        elif _is_word_char(ch):
            start = i
            while i < len(predicate) and _is_word_char(predicate[i]):
                i += 1
            tokens.append(predicate[start:i].casefold())
        elif predicate.startswith(("&&", "||"), i):
            tokens.append(predicate[i : i + 2])
            i += 2
        elif allow_grouping and ch in "()!":
            tokens.append(ch)
            i += 1
        else:
            raise ValueError(f"unexpected character {ch!r} at index {i}")
    return tokens


def _to_postfix(predicate: str, allow_grouping: bool) -> list[str]:
    """Check the predicate and return it in postfix order (shunting-yard).

    Terms hold only word characters, so a term never equals an operator and
    plain strings are enough to tell them apart.
    """
    output: list[str] = []
    pending: list[str] = []  # Operators and "(" that wait for their right side.
    need_operand = True
    for token in _tokenize(predicate, allow_grouping):
        if need_operand:
            if token in ("!", "("):
                pending.append(token)
            elif token in ("&&", "||", ")"):
                raise ValueError(f"expected a term before {token!r}")
            else:
                output.append(token)
                need_operand = False
        elif token in ("&&", "||"):
            # An operator that binds at least as tightly on the left goes first.
            while pending and pending[-1] != "(" and (
                _BINDING[pending[-1]] >= _BINDING[token]
            ):
                output.append(pending.pop())
            pending.append(token)
            need_operand = True
        elif token == ")":
            while pending and pending[-1] != "(":
                output.append(pending.pop())
            if not pending:
                raise ValueError("')' has no matching '('")
            pending.pop()
        else:
            raise ValueError(f"expected an operator before {token!r}")
    if need_operand:
        raise ValueError("the predicate is empty or ends too early")
    while pending:
        operator = pending.pop()
        if operator == "(":
            raise ValueError("'(' has no matching ')'")
        output.append(operator)
    return output


class DocumentStore:
    """Stores documents by file name and answers predicates over their words.

    read_file(filename) returns the text of a file. With allow_grouping=True,
    a predicate may also use parentheses and a prefix "!".
    """

    def __init__(self, read_file: ReadFile, allow_grouping: bool = False) -> None:
        self._read_file = read_file
        self._allow_grouping = allow_grouping
        self._words_of: dict[str, set[str]] = {}  # file name -> its words
        self._files_with: dict[str, set[str]] = {}  # word -> names of its files

    def insert_doc(self, filename: str) -> None:
        """Read the file and add it to the store.

        A second insert of the same name replaces the earlier version.
        Raises ValueError for an empty name. When read_file raises, the error
        passes through and the store does not change.
        """
        if not filename:
            raise ValueError("the file name is empty")
        new_words = set(split_words(self._read_file(filename)))
        old_words = self._words_of.get(filename, set())
        for word in old_words - new_words:
            files = self._files_with[word]
            files.remove(filename)
            if not files:
                del self._files_with[word]
        for word in new_words - old_words:
            self._files_with.setdefault(word, set()).add(filename)
        self._words_of[filename] = new_words

    def check_contains(self, filename: str, predicate: str) -> bool:
        """Return whether the words of the stored file satisfy the predicate.

        Raises ValueError for a malformed predicate, and otherwise KeyError
        for a file that was never inserted.
        """
        postfix = _to_postfix(predicate, self._allow_grouping)
        words = self._words_of[filename]
        stack: list[bool] = []
        for token in postfix:
            if token == "!":
                stack.append(not stack.pop())
            elif token in _BINDING:
                right, left = stack.pop(), stack.pop()
                stack.append(left and right if token == "&&" else left or right)
            else:
                stack.append(token in words)
        return stack[0]

    def get_all_files(self, predicate: str) -> list[str]:
        """Return the sorted names of all stored files that satisfy the predicate.

        Raises ValueError for a malformed predicate.
        """
        # The stack holds sets of matching files. The sets of the index are
        # shared, so every operator builds a new set and never changes one.
        stack: list[set[str] | frozenset[str]] = []
        for token in _to_postfix(predicate, self._allow_grouping):
            if token == "!":
                stack.append(self._words_of.keys() - stack.pop())
            elif token in _BINDING:
                right, left = stack.pop(), stack.pop()
                stack.append(left & right if token == "&&" else left | right)
            else:
                stack.append(self._files_with.get(token, _NO_FILES))
        return sorted(stack[0])


class ShardedDocumentStore:
    """Offers the DocumentStore methods over shard_count separate stores.

    Every file lives in exactly one shard. Raises ValueError when shard_count
    is below 1.
    """

    def __init__(
        self, read_file: ReadFile, shard_count: int, allow_grouping: bool = False
    ) -> None:
        if shard_count < 1:
            raise ValueError("shard_count must be at least 1")
        self._shards = [
            DocumentStore(read_file, allow_grouping) for _ in range(shard_count)
        ]

    def shard_of(self, filename: str) -> int:
        """Return the shard number of a file name, from 0 to shard_count - 1.

        The same name and shard_count give the same number in every process.
        """
        # The built-in hash() of a string changes between Python processes.
        # os.listdir can return names with lone surrogates, which strict UTF-8 refuses.
        data = filename.encode("utf-8", "surrogatepass")
        return zlib.crc32(data) % len(self._shards)

    def insert_doc(self, filename: str) -> None:
        """Add or replace a file, with the rules of DocumentStore.insert_doc."""
        self._shards[self.shard_of(filename)].insert_doc(filename)

    def check_contains(self, filename: str, predicate: str) -> bool:
        """Answer for one file, with the rules of DocumentStore.check_contains."""
        return self._shards[self.shard_of(filename)].check_contains(
            filename, predicate
        )

    def get_all_files(self, predicate: str) -> list[str]:
        """Return the sorted names of the matching files of all shards."""
        parts = [shard.get_all_files(predicate) for shard in self._shards]
        return list(heapq.merge(*parts))
