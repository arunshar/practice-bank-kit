"""i012: Prefix search and autocomplete."""
from __future__ import annotations

from typing import Iterable, Optional, Sequence

DEFAULT_LIMIT = 3
DEFAULT_TERMINATOR = "#"
NOT_FOUND = -1


def _check_word(word: str) -> None:
    """Raise ValueError unless the word is a string with at least one character."""
    if not isinstance(word, str) or not word:
        raise ValueError("a word must be a string and must not be empty")


def _check_limit(limit: int) -> None:
    """Raise ValueError unless the limit is an integer of at least 1."""
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError("limit must be an integer of at least 1")


def _check_frequency(frequency: int) -> None:
    """Raise ValueError unless the frequency is an integer of at least 1."""
    # bool is a subclass of int, so True needs its own test.
    if isinstance(frequency, bool) or not isinstance(frequency, int) or frequency < 1:
        raise ValueError("a frequency must be an integer of at least 1")


# ---------------------------------------------------------------- base problem


class _WordNode:
    """One trie node. The path from the root spells its prefix."""

    __slots__ = ("children", "word")

    def __init__(self) -> None:
        # This must be an instance field. A class field would be shared by all nodes.
        self.children: dict[str, _WordNode] = {}
        self.word: Optional[str] = None  # The full word, when one ends here.


class WordSuggester:
    """A dictionary of distinct words that answers prefix questions.

    Raise ValueError when any given word is empty.
    """

    def __init__(self, words: Iterable[str] = ()) -> None:
        self._root = _WordNode()
        for word in words:
            self.insert(word)

    def insert(self, word: str) -> None:
        """Add one word. Adding it again changes nothing.

        Raise ValueError when the word is empty.
        """
        _check_word(word)
        node = self._root
        for char in word:
            child = node.children.get(char)
            if child is None:
                child = node.children[char] = _WordNode()
            node = child
        node.word = word

    def _find(self, prefix: str) -> Optional[_WordNode]:
        """Return the node for this prefix, or None when no word has it."""
        node = self._root
        for char in prefix:
            child = node.children.get(char)
            if child is None:
                return None
            node = child
        return node

    def search(self, word: str) -> bool:
        """Return True when exactly this word is in the dictionary."""
        node = self._find(word)
        return node is not None and node.word is not None

    def starts_with(self, prefix: str) -> bool:
        """Return True when at least one word begins with prefix.

        For the empty prefix, return True only when the dictionary has a word.
        """
        node = self._find(prefix)
        # Every node except the root lies on the path of some word.
        return node is not None and (node.word is not None or bool(node.children))

    def suggest(self, prefix: str) -> list[str]:
        """Return every word that begins with prefix, in alphabetical order.

        Return an empty list when no word matches. The empty prefix matches all words.
        """
        start = self._find(prefix)
        if start is None:
            return []
        matches: list[str] = []
        stack = [start]  # An explicit stack is safe for very long words.
        while stack:
            node = stack.pop()
            if node.word is not None:
                matches.append(node.word)  # A word comes before its extensions.
            # Push in reverse order, so the smallest character is popped first.
            for char in sorted(node.children, reverse=True):
                stack.append(node.children[char])
        return matches


# ------------------------------------------- variant 1: first index with a prefix


def first_indices_with_prefix(
    words: Sequence[str], prefixes: Sequence[str]
) -> list[int]:
    """Return one index for each prefix, in the order of prefixes.

    Each index is the position of the first word in words that begins with that
    prefix, or NOT_FOUND when there is no such word.
    Raise ValueError when any word is empty.
    """
    for word in words:
        _check_word(word)
    answer: list[int] = []
    for prefix in prefixes:
        found = NOT_FOUND
        for index, word in enumerate(words):
            if word.startswith(prefix):
                found = index
                break
        answer.append(found)
    return answer


class _IndexNode:
    """One trie node that remembers the first word that passed through it."""

    __slots__ = ("children", "first")

    def __init__(self, first: int) -> None:
        self.children: dict[str, _IndexNode] = {}
        self.first = first


class FirstIndexLookup:
    """Answer many prefix queries over one fixed list of words.

    Raise ValueError when any word is empty.
    """

    def __init__(self, words: Sequence[str]) -> None:
        self._root = _IndexNode(0 if words else NOT_FOUND)
        for index, word in enumerate(words):
            _check_word(word)
            node = self._root
            for char in word:
                child = node.children.get(char)
                if child is None:
                    # Indices only grow, so the creator has the smallest one.
                    child = node.children[char] = _IndexNode(index)
                node = child

    def first_index(self, prefix: str) -> int:
        """Return the position of the first word that begins with prefix.

        Return NOT_FOUND when there is no such word.
        """
        node = self._root
        for char in prefix:
            child = node.children.get(char)
            if child is None:
                return NOT_FOUND
            node = child
        return node.first


# ---------------------------- variant 2 and follow-up 1: ranking by frequency


class _RankedNode:
    """One trie node that stores the best words below it, best first."""

    __slots__ = ("children", "best")

    def __init__(self) -> None:
        self.children: dict[str, _RankedNode] = {}
        self.best: list[str] = []


class _RankedTrie:
    """A trie whose nodes each hold the best `limit` words for their prefix."""

    def __init__(self, limit: int) -> None:
        _check_limit(limit)
        self.root = _RankedNode()
        self._limit = limit
        self._total: dict[str, int] = {}

    def _rank(self, word: str) -> tuple[int, str]:
        """Return the sort key. A smaller key is a better word."""
        return (-self._total[word], word)

    def add(self, word: str, frequency: int) -> None:
        """Raise the total of one word and repair every node on its path."""
        self._total[word] = self._total.get(word, 0) + frequency
        self._offer(self.root, word)
        node = self.root
        for char in word:
            child = node.children.get(char)
            if child is None:
                child = node.children[char] = _RankedNode()
            node = child
            self._offer(node, word)

    def _offer(self, node: _RankedNode, word: str) -> None:
        """Put the word into the stored list when it is now good enough.

        Totals never fall, so a word that is not listed can enter only when its own
        total grows. The old list and this word are the only candidates.
        """
        best = node.best
        if word not in best:
            best.append(word)
        best.sort(key=self._rank)
        del best[self._limit:]


class TopSuggester:
    """Return the best few words for a prefix, ranked by total frequency.

    Raise ValueError when limit is not an integer of at least 1.
    """

    def __init__(self, limit: int = DEFAULT_LIMIT) -> None:
        self._trie = _RankedTrie(limit)

    def insert(self, word: str, frequency: int = 1) -> None:
        """Add frequency to the total of this word, which starts at 0.

        Raise ValueError when the word is empty, or when frequency is not an integer
        of at least 1.
        """
        _check_word(word)
        _check_frequency(frequency)
        self._trie.add(word, frequency)

    def suggest(self, prefix: str) -> list[str]:
        """Return at most `limit` words that begin with prefix, best first.

        A higher total comes first. Equal totals are in alphabetical order.
        """
        node = self._trie.root
        for char in prefix:
            child = node.children.get(char)
            if child is None:
                return []
            node = child
        return list(node.best)  # A copy keeps callers away from the stored list.


class AutocompleteSystem:
    """Suggest stored sentences while a user types one character at a time.

    times[i] is the frequency of sentences[i]. The times of a repeated sentence are
    added together.
    Raise ValueError when the two arrays have different lengths, when a sentence is
    empty or contains the terminator, when a time is not an integer of at least 1,
    when limit is not an integer of at least 1, or when terminator is not exactly one character.
    """

    def __init__(
        self,
        sentences: Sequence[str],
        times: Sequence[int],
        limit: int = DEFAULT_LIMIT,
        terminator: str = DEFAULT_TERMINATOR,
    ) -> None:
        if len(sentences) != len(times):
            raise ValueError("sentences and times must have the same length")
        if not isinstance(terminator, str) or len(terminator) != 1:
            raise ValueError("terminator must be exactly one character")
        self._terminator = terminator
        self._trie = _RankedTrie(limit)
        for sentence, frequency in zip(sentences, times):
            _check_word(sentence)
            _check_frequency(frequency)
            if terminator in sentence:
                raise ValueError("a sentence must not contain the terminator")
            self._trie.add(sentence, frequency)
        self._typed: list[str] = []
        self._node: Optional[_RankedNode] = self._trie.root

    def input(self, char: str) -> list[str]:
        """Take one typed character and return the current suggestions.

        For a normal character, return at most `limit` stored sentences that begin
        with the text typed so far. A higher frequency comes first, and equal
        frequencies are in alphabetical order.
        For the terminator, add 1 to the frequency of the typed sentence, start a new
        sentence, and return an empty list. Save nothing when no text was typed.
        Raise ValueError when char is not exactly one character.
        """
        if not isinstance(char, str) or len(char) != 1:
            raise ValueError("char must be exactly one character")
        if char == self._terminator:
            if self._typed:
                self._trie.add("".join(self._typed), 1)
            self._typed = []
            self._node = self._trie.root
            return []
        self._typed.append(char)
        if self._node is not None:
            # A miss stays None until the terminator, so later answers are empty.
            self._node = self._node.children.get(char)
        return list(self._node.best) if self._node is not None else []
