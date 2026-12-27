"""p034: Alias group mapping, with four practice variants."""

from __future__ import annotations

from collections import deque
from typing import Sequence

Pair = Sequence[str]


def _check_word(word: object) -> None:
    if not isinstance(word, str) or not word:
        raise ValueError(f"a word must be a non-empty string, got {word!r}")


def _check_pair(pair: object) -> tuple[str, str]:
    # The type check matters: the string "ab" would unpack into "a" and "b".
    if not isinstance(pair, (list, tuple)) or len(pair) != 2:
        raise ValueError(f"expected a list of two words, got {pair!r}")
    _check_word(pair[0])
    _check_word(pair[1])
    return pair[0], pair[1]


def _find(parent: dict[str, str], word: str) -> str:
    """Return the root of word, and shorten the path on the way (path halving)."""
    while parent[word] != word:
        parent[word] = parent[parent[word]]
        word = parent[word]
    return word


def _build_parent(pairs: Sequence[Pair]) -> dict[str, str]:
    """Union-find forest over every word in pairs, with union by size."""
    parent: dict[str, str] = {}
    size: dict[str, int] = {}
    for pair in pairs:
        first, second = _check_pair(pair)
        for word in (first, second):
            if word not in parent:
                parent[word] = word
                size[word] = 1
        big, small = _find(parent, first), _find(parent, second)
        if big == small:
            continue
        if size[big] < size[small]:
            big, small = small, big
        parent[small] = big
        size[big] += size[small]
    return parent


def group_aliases(pairs: Sequence[Pair]) -> dict[str, list[str]]:
    """Return a map from the smallest word of each alias group to the whole group.

    Keys appear in ascending order. Raise ValueError if an entry is not a list
    or tuple of exactly two non-empty strings.
    """
    parent = _build_parent(pairs)
    members: dict[str, list[str]] = {}
    # One global sort is enough. Each group receives its words in ascending
    # order, so its first word is its smallest word.
    for word in sorted(parent):
        members.setdefault(_find(parent, word), []).append(word)
    # Groups were created in the order of their smallest words.
    return {group[0]: group for group in members.values()}


def canonical_names(pairs: Sequence[Pair]) -> dict[str, str]:
    """Return a map from every word to the smallest word of its alias group.

    Raise ValueError for a bad entry, as group_aliases does.
    """
    parent = _build_parent(pairs)
    smallest: dict[str, str] = {}
    for word in parent:
        root = _find(parent, word)
        if root not in smallest or word < smallest[root]:
            smallest[root] = word
    return {word: smallest[_find(parent, word)] for word in parent}


class AliasIndex:
    """Alias groups that grow one pair at a time.

    Every question about a word that was never added raises KeyError.
    """

    def __init__(self) -> None:
        self._parent: dict[str, str] = {}
        # These two maps hold an entry for each root only.
        self._members: dict[str, list[str]] = {}
        self._smallest: dict[str, str] = {}

    def add(self, first: str, second: str) -> bool:
        """Return True if the two words were not aliases before this call, else False.

        The call records that they are aliases.
        Raise ValueError, and change nothing, if a word is not a non-empty string.
        """
        _check_word(first)
        _check_word(second)
        for word in (first, second):
            if word not in self._parent:
                self._parent[word] = word
                self._members[word] = [word]
                self._smallest[word] = word
        big, small = _find(self._parent, first), _find(self._parent, second)
        if big == small:
            return False
        if len(self._members[big]) < len(self._members[small]):
            big, small = small, big
        self._parent[small] = big
        # Move the shorter list, so one word moves at most log2(W) times.
        self._members[big].extend(self._members.pop(small))
        self._smallest[big] = min(self._smallest[big], self._smallest.pop(small))
        return True

    def smallest(self, word: str) -> str:
        """Return the smallest word in the group of word."""
        return self._smallest[_find(self._parent, word)]

    def group(self, word: str) -> list[str]:
        """Return a new ascending list of all words in the group of word."""
        return sorted(self._members[_find(self._parent, word)])

    def are_aliases(self, first: str, second: str) -> bool:
        """Return whether two known words are in the same group."""
        return _find(self._parent, first) == _find(self._parent, second)

    def groups(self) -> dict[str, list[str]]:
        """Return the same map that group_aliases returns for all pairs so far."""
        roots = sorted(self._members, key=self._smallest.__getitem__)
        return {self._smallest[root]: sorted(self._members[root]) for root in roots}


def alias_chain(pairs: Sequence[Pair], start: str, end: str) -> list[str]:
    """Return a shortest list of words from start to end.

    Each two neighbors in the list come from one input pair, in either order.
    Among shortest lists, return the lexicographically smallest. Return an
    empty list if the words are not aliases. Raise KeyError if no pair contains
    start or end, and ValueError for a bad entry.
    """
    neighbors: dict[str, set[str]] = {}
    for pair in pairs:
        first, second = _check_pair(pair)
        neighbors.setdefault(first, set()).add(second)
        neighbors.setdefault(second, set()).add(first)
    for word in (start, end):
        if word not in neighbors:
            raise KeyError(word)

    came_from: dict[str, str | None] = {start: None}
    queue = deque([start])
    while queue and end not in came_from:
        word = queue.popleft()
        # Sorted neighbors make the first path found the smallest one.
        for other in sorted(neighbors[word]):
            if other not in came_from:
                came_from[other] = word
                queue.append(other)
    if end not in came_from:
        return []
    chain: list[str] = []
    current: str | None = end
    while current is not None:
        chain.append(current)
        current = came_from[current]
    chain.reverse()
    return chain


def first_conflict(pairs: Sequence[Pair], different: Sequence[Pair]) -> int:
    """Return the index of the first entry of different whose words are aliases.

    Return -1 if there is none. A word that pairs never mentions is an alias of
    itself only. Raise ValueError for a bad entry in either list.
    """
    parent = _build_parent(pairs)
    checked = [_check_pair(pair) for pair in different]
    for index, (first, second) in enumerate(checked):
        if first == second:
            return index
        if first in parent and second in parent:
            if _find(parent, first) == _find(parent, second):
                return index
    return -1
