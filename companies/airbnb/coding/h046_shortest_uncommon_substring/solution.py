"""h046: for each word, find its shortest substring that no other word contains."""

from __future__ import annotations

from collections.abc import Iterator, Sequence

_SHARED = -1  # marks a substring that at least two different words contain


def _check_word(word: str) -> None:
    """Raise ValueError unless word is a string."""
    if not isinstance(word, str):
        raise ValueError("every word must be a string")


def _check_words(words: Sequence[str]) -> None:
    """Raise ValueError unless words is a list or tuple of strings."""
    if not isinstance(words, (list, tuple)):
        raise ValueError("words must be a list or a tuple of strings")
    for word in words:
        _check_word(word)


def _check_count(value: int, name: str) -> None:
    """Raise ValueError unless value is a real int that is at least 0."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be an integer that is at least 0")


def _substrings(word: str) -> Iterator[str]:
    """Yield every non-empty substring of word, with repeats."""
    for start in range(len(word)):
        for end in range(start + 1, len(word) + 1):
            yield word[start:end]


def _best(candidates: Iterator[str]) -> str:
    """Return the shortest candidate, then the smallest, or "" for no candidates."""
    return min(candidates, key=lambda text: (len(text), text), default="")


def shortest_uncommon_substrings(words: Sequence[str]) -> list[str]:
    """Return, for each word, its shortest substring that no other word contains.

    The result follows the input order. Equal lengths are settled by taking the
    lexicographically smallest substring. The entry is "" when no substring
    qualifies. Raise ValueError when words is not a list or tuple of strings.
    """
    _check_words(words)
    owner: dict[str, int] = {}
    for index, word in enumerate(words):
        for text in _substrings(word):
            # The first word to show a substring owns it. A second word spoils it.
            if owner.setdefault(text, index) != index:
                owner[text] = _SHARED
    return [
        _best(text for text in _substrings(word) if owner[text] == index)
        for index, word in enumerate(words)
    ]


def shortest_rare_substrings(words: Sequence[str], max_others: int) -> list[str]:
    """Return, for each word, its shortest substring found in few other words.

    A substring qualifies when at most max_others other words contain it. The
    order, the tie rule and the "" entry match shortest_uncommon_substrings.
    Raise ValueError when words is not a list or tuple of strings, or when
    max_others is not an integer that is at least 0.
    """
    _check_words(words)
    _check_count(max_others, "max_others")
    word_count: dict[str, int] = {}
    for word in words:
        for text in set(_substrings(word)):  # one vote per word
            word_count[text] = word_count.get(text, 0) + 1
    limit = max_others + 1  # the word itself is one of the counted words
    return [
        _best(text for text in _substrings(word) if word_count[text] <= limit)
        for word in words
    ]


def shortest_uncommon_between(first: str, second: str) -> str:
    """Return the shortest string that is a substring of exactly one argument.

    Equal lengths are settled by taking the lexicographically smallest string.
    Return "" when the arguments are equal. Raise ValueError when an argument
    is not a string.
    """
    answers = shortest_uncommon_substrings([first, second])
    return _best(text for text in answers if text)


class WordCollection:
    """A changing collection of words that answers the question for one word."""

    def __init__(self) -> None:
        """Start with no words."""
        self._words: dict[int, str] = {}
        self._word_count: dict[str, int] = {}
        self._next_id = 0

    def add(self, word: str) -> int:
        """Store word and return its id.

        Ids are 0, 1, 2 and so on, and a removed id is never used again.
        Raise ValueError when word is not a string.
        """
        _check_word(word)
        for text in set(_substrings(word)):
            self._word_count[text] = self._word_count.get(text, 0) + 1
        word_id = self._next_id
        self._words[word_id] = word
        self._next_id += 1
        return word_id

    def _lookup(self, word_id: int) -> str:
        """Return the stored word, or raise ValueError for an unknown id."""
        _check_count(word_id, "word_id")
        if word_id not in self._words:
            raise ValueError(f"no stored word has id {word_id}")
        return self._words[word_id]

    def remove(self, word_id: int) -> None:
        """Remove the word with this id.

        Raise ValueError when no stored word has this id.
        """
        word = self._lookup(word_id)
        for text in set(_substrings(word)):
            self._word_count[text] -= 1
            if self._word_count[text] == 0:
                del self._word_count[text]
        del self._words[word_id]

    def shortest_uncommon(self, word_id: int) -> str:
        """Return the shortest substring of this word that no other stored word has.

        Equal lengths are settled by taking the lexicographically smallest one.
        Return "" when no substring qualifies. Raise ValueError when no stored
        word has this id.
        """
        word = self._lookup(word_id)
        return _best(t for t in _substrings(word) if self._word_count[t] == 1)


def _suffix_order(symbols: list[int]) -> list[int]:
    """Return the start positions of all suffixes in sorted order.

    The last symbol must be unique, so that all suffixes differ.
    """
    size = len(symbols)
    order = sorted(range(size), key=symbols.__getitem__)
    rank = [0] * size
    for before, here in zip(order, order[1:]):
        rank[here] = rank[before] + (symbols[here] != symbols[before])
    width = 1  # rank compares the first `width` symbols of each suffix
    while rank[order[-1]] < size - 1:
        # A pair of ranks compares 2 * width symbols. It is packed in one int.
        keys = [
            rank[i] * (size + 1) + (rank[i + width] + 1 if i + width < size else 0)
            for i in range(size)
        ]
        order.sort(key=keys.__getitem__)
        rank = [0] * size
        for before, here in zip(order, order[1:]):
            rank[here] = rank[before] + (keys[here] != keys[before])
        width *= 2
    return order


def _neighbor_overlaps(symbols: list[int], order: list[int]) -> list[int]:
    """Return overlaps, where entry r is the common prefix length of ranks r-1 and r."""
    size = len(symbols)
    rank = [0] * size
    for position, start in enumerate(order):
        rank[start] = position
    overlaps = [0] * size
    length = 0
    for start in range(size):
        if rank[start] == 0:
            length = 0
            continue
        other = order[rank[start] - 1]
        while (
            start + length < size
            and other + length < size
            and symbols[start + length] == symbols[other + length]
        ):
            length += 1
        overlaps[rank[start]] = length
        length = max(length - 1, 0)
    return overlaps


def shortest_uncommon_substrings_long(words: Sequence[str]) -> list[str]:
    """Return the same result as shortest_uncommon_substrings, for long words.

    The order, the tie rule, the "" entry and the errors are identical.
    """
    _check_words(words)
    if not words:
        return []
    # Join the words. Each word ends with its own marker, so no match can
    # run past the end of a word. Markers sort before every character.
    symbols: list[int] = []
    owner: list[int] = []
    word_end: list[int] = []
    for index, word in enumerate(words):
        symbols.extend(ord(char) + len(words) for char in word)
        symbols.append(index)
        owner.extend([index] * (len(word) + 1))
        word_end.append(len(symbols) - 1)

    order = _suffix_order(symbols)
    overlaps = _neighbor_overlaps(symbols, order)
    size = len(order)

    # shared[r] is the longest prefix of suffix r that another word contains.
    shared = [0] * size
    overlap = 0
    for r in range(1, size):  # nearest suffix of another word, above
        same = owner[order[r - 1]] == owner[order[r]]
        overlap = min(overlap, overlaps[r]) if same else overlaps[r]
        shared[r] = overlap
    overlap = 0
    for r in range(size - 2, -1, -1):  # nearest suffix of another word, below
        same = owner[order[r + 1]] == owner[order[r]]
        overlap = min(overlap, overlaps[r + 1]) if same else overlaps[r + 1]
        shared[r] = max(shared[r], overlap)

    best_length = [0] * len(words)  # 0 means that nothing was found yet
    best_start = [0] * len(words)
    for r, start in enumerate(order):
        index = owner[start]
        length = shared[r] + 1
        if start + length > word_end[index]:
            continue  # the whole suffix is inside another word
        # Suffixes arrive in sorted order, so the first of a length is smallest.
        if best_length[index] == 0 or length < best_length[index]:
            best_length[index] = length
            best_start[index] = start
    result = []
    for index, word in enumerate(words):
        begin = best_start[index] - (word_end[index] - len(word))
        length = best_length[index]
        result.append(word[begin : begin + length] if length else "")
    return result
