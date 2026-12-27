"""A dictionary of repeated words with deletion and one-letter wildcard search."""

import sys
from itertools import islice
from typing import Dict, Iterator, List, Optional, TextIO, Tuple

_WILDCARD = "?"
_DIGITS = frozenset("0123456789")


class _Node:
    """One trie node: the path from the root to it spells a prefix."""

    __slots__ = ("children", "copies", "word")

    def __init__(self) -> None:
        self.children: Dict[str, "_Node"] = {}
        self.copies = 0  # stored copies of the word that ends here
        self.word = ""  # that word, set while copies > 0


def _check_pattern(pattern: str) -> None:
    # split() returns [pattern] only for a non-empty string without whitespace.
    if not isinstance(pattern, str) or pattern.split() != [pattern]:
        raise ValueError(f"expected non-empty text without spaces: {pattern!r}")


def _check_word(word: str) -> None:
    _check_pattern(word)
    if _WILDCARD in word:
        raise ValueError(f"a word cannot contain {_WILDCARD!r}: {word!r}")


class WildcardDictionary:
    """A dictionary that keeps every copy of each word."""

    def __init__(self) -> None:
        # Invariant: every node except the root lies on the path of a stored
        # word, so no search branch is left over from deleted words.
        self._root = _Node()

    def add(self, word: str) -> None:
        """Store one more copy of `word`. Raise ValueError for a bad word."""
        _check_word(word)
        node = self._root
        for letter in word:
            child = node.children.get(letter)
            if child is None:
                child = node.children[letter] = _Node()
            node = child
        node.copies += 1
        node.word = word

    def delete(self, word: str) -> bool:
        """Remove one copy of `word`.

        Return True when a copy was removed and False when none was stored.
        Raise ValueError for a bad word.
        """
        _check_word(word)
        node = self._root
        path: List[Tuple[_Node, str]] = []
        for letter in word:
            child = node.children.get(letter)
            if child is None:
                return False
            path.append((node, letter))
            node = child
        if node.copies == 0:
            return False  # only a prefix of longer words
        node.copies -= 1
        if node.copies:
            return True
        node.word = ""
        # Cut unused nodes from the bottom up. Stop at the first node that
        # still ends a word or still leads to one.
        for parent, letter in reversed(path):
            child = parent.children[letter]
            if child.copies or child.children:
                break
            del parent.children[letter]
        return True

    def _walk(self, pattern: str) -> Iterator[Tuple[str, int]]:
        # Explicit stack: a word can be longer than the recursion limit.
        stack: List[Tuple[_Node, int]] = [(self._root, 0)]
        while stack:
            node, depth = stack.pop()
            if depth == len(pattern):
                if node.copies:
                    yield node.word, node.copies
                continue
            letter = pattern[depth]
            if letter == _WILDCARD:
                # Push in reverse order so the smallest letter is popped first.
                for key in sorted(node.children, reverse=True):
                    stack.append((node.children[key], depth + 1))
            else:
                child = node.children.get(letter)
                if child is not None:
                    stack.append((child, depth + 1))

    def match(self, pattern: str, limit: Optional[int] = None) -> List[str]:
        """Return the stored words that fit `pattern`, one entry per copy.

        The words are in lexicographic order. Each "?" stands for exactly one
        letter. With a limit, return only the first `limit` entries. Raise
        ValueError for a bad pattern or a bad limit.
        """
        _check_pattern(pattern)
        if limit is not None and (type(limit) is not int or limit < 0):
            raise ValueError(f"limit must be None or at least 0: {limit!r}")
        entries = (
            word
            for word, copies in self._walk(pattern)
            for _ in range(copies)
        )
        return list(entries if limit is None else islice(entries, limit))

    def match_counts(self, pattern: str) -> List[Tuple[str, int]]:
        """Return (word, copies) for each word that fits `pattern`, in order.

        Raise ValueError for a bad pattern.
        """
        _check_pattern(pattern)
        return list(self._walk(pattern))

    def count(self, pattern: str) -> int:
        """Return how many stored copies fit `pattern`."""
        _check_pattern(pattern)
        return sum(copies for _, copies in self._walk(pattern))

    def has_match(self, pattern: str) -> bool:
        """Return True when at least one stored word fits `pattern`."""
        _check_pattern(pattern)
        return next(self._walk(pattern), None) is not None

    def prefix_count(self) -> int:
        """Return how many different non-empty prefixes the stored words have."""
        total = 0
        todo = [self._root]
        while todo:
            node = todo.pop()
            total += len(node.children)
            todo.extend(node.children.values())
        return total


def run(text: str) -> str:
    """Return the program output for the whole program input.

    The first line is the number of operations. Each later line is "add w",
    "delete w" or "match p". Every match adds one output line, which is
    "EMPTY" when nothing fits. Raise ValueError for a bad input.
    """
    lines = text.split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        raise ValueError("missing count line")
    head = lines[0].strip()
    # str.isdigit would also accept non-ASCII digits.
    if not head or not set(head) <= _DIGITS:
        raise ValueError(f"invalid count: {head!r}")
    if int(head) != len(lines) - 1:
        raise ValueError("the count does not match the number of operations")

    words = WildcardDictionary()
    out: List[str] = []
    for line in lines[1:]:
        parts = line.split()
        if len(parts) != 2:
            raise ValueError(f"expected a name and one argument: {line!r}")
        name, argument = parts
        if name == "add":
            words.add(argument)
        elif name == "delete":
            words.delete(argument)
        elif name == "match":
            out.append(" ".join(words.match(argument)) or "EMPTY")
        else:
            raise ValueError(f"unknown operation: {name!r}")
    return "".join(line + "\n" for line in out)


def main(source: Optional[TextIO] = None, sink: Optional[TextIO] = None) -> None:
    """Read the program input from `source` and write the output to `sink`."""
    source = sys.stdin if source is None else source
    sink = sys.stdout if sink is None else sink
    sink.write(run(source.read()))


if __name__ == "__main__":
    main()
