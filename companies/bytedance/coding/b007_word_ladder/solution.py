"""b007: shortest chain of one-letter word changes.

Two words are neighbours when they have the same length and differ at exactly one position.
Every function treats the words as graph nodes and runs breadth-first search (BFS).

Neighbours are found through "patterns". The pattern of a word at position i is the word with
letter i removed, stored as the pair (letters before i, letters after i). Two different words of
equal length share a pattern exactly when they are neighbours, so no alphabet is needed.

Shared rules:
  * The answer counts words and includes both ends.
  * The end word must be in the word list. If it is missing or unreachable, the result is 0 or [].
  * That check comes first. After it, equal start and end words give a chain of one word.
  * The start word may be missing from the list. Duplicate list entries have no effect.
  * An empty start word, or a word of a different length, raises ValueError.
"""
from collections import defaultdict, deque
from collections.abc import Iterable, Iterator

_Pattern = tuple[str, str]


def _patterns(word: str) -> Iterator[_Pattern]:
    """Yield the pattern of word at each position. The prefix length identifies the position."""
    for i in range(len(word)):
        yield word[:i], word[i + 1:]


def _checked_words(begin_word: str, end_word: str, word_list: Iterable[str]) -> dict[str, None]:
    """Validate the input and return the distinct list words in their first-seen order."""
    words = dict.fromkeys(word_list)
    if not begin_word:
        raise ValueError("words must not be empty")
    length = len(begin_word)
    if len(end_word) != length or any(len(word) != length for word in words):
        raise ValueError("all words must have the same length")
    return words


def _build_buckets(words: Iterable[str]) -> dict[_Pattern, list[str]]:
    """Map each pattern to the words that have it."""
    buckets: dict[_Pattern, list[str]] = defaultdict(list)
    for word in words:
        for pattern in _patterns(word):
            buckets[pattern].append(word)
    return buckets


def ladder_length(begin_word: str, end_word: str, word_list: Iterable[str]) -> int:
    """Return the number of words in a shortest chain, or 0 when no chain exists.

    Time O(N * L^2) and space O(N * L^2) for N words of length L.
    """
    words = _checked_words(begin_word, end_word, word_list)
    if end_word not in words:
        return 0
    if begin_word == end_word:
        return 1

    buckets = _build_buckets(words)
    seen = {begin_word}
    queue = deque([(begin_word, 1)])  # (word, number of words in the chain so far)
    while queue:
        word, count = queue.popleft()
        for pattern in _patterns(word):
            # The first visit to a bucket reaches all of its words, so it is removed for good.
            for neighbour in buckets.pop(pattern, ()):
                if neighbour == end_word:
                    return count + 1
                if neighbour not in seen:
                    seen.add(neighbour)
                    queue.append((neighbour, count + 1))
    return 0


def shortest_ladder(begin_word: str, end_word: str, word_list: Iterable[str]) -> list[str]:
    """Variant 1: Return one shortest chain as a list of words, or [] when no chain exists."""
    words = _checked_words(begin_word, end_word, word_list)
    if end_word not in words:
        return []

    buckets = _build_buckets(words)
    parent: dict[str, str | None] = {begin_word: None}  # it also serves as the visited set
    queue = deque([begin_word])
    while queue and end_word not in parent:
        word = queue.popleft()
        for pattern in _patterns(word):
            for neighbour in buckets.pop(pattern, ()):
                if neighbour not in parent:
                    parent[neighbour] = word
                    queue.append(neighbour)
    if end_word not in parent:
        return []

    chain: list[str] = []
    current: str | None = end_word
    while current is not None:
        chain.append(current)
        current = parent[current]
    chain.reverse()
    return chain


def ladder_length_large(begin_word: str, end_word: str, word_list: Iterable[str]) -> int:
    """Variant 2: Return the same value as ladder_length.

    This version runs BFS from both ends, so it can visit far fewer words.
    Each round expands one whole layer of the smaller frontier.
    """
    words = _checked_words(begin_word, end_word, word_list)
    if end_word not in words:
        return 0
    if begin_word == end_word:
        return 1

    buckets = _build_buckets(words)
    # The start side moves first, so the end side never has to find the start word in a bucket.
    frontier, other_frontier = {begin_word}, {end_word}
    # Both sides share the visited set and the buckets. If one side needed a word or a bucket
    # that the other side had already read, the two searches would have met before that.
    seen = {begin_word, end_word}
    count = 2  # words in a chain whose two frontiers are joined by one more change
    while frontier and other_frontier:
        if len(frontier) > len(other_frontier):
            frontier, other_frontier = other_frontier, frontier
        next_frontier: set[str] = set()
        for word in frontier:
            for pattern in _patterns(word):
                for neighbour in buckets.pop(pattern, ()):
                    if neighbour in other_frontier:
                        return count
                    if neighbour not in seen:
                        seen.add(neighbour)
                        next_frontier.add(neighbour)
        frontier = next_frontier
        count += 1
    return 0


def all_shortest_ladders(
    begin_word: str, end_word: str, word_list: Iterable[str]
) -> list[list[str]]:
    """Follow-up 1: Return every shortest chain once, or [] when no chain exists.

    The chains come in no promised order.

    BFS from the end word labels each word with its distance to the end. The walk from the
    start word then follows only labels that drop by one, so it never enters a dead end.
    The walk uses an explicit stack, so a long chain cannot exceed the recursion limit.
    """
    words = _checked_words(begin_word, end_word, word_list)
    if end_word not in words:
        return []

    words[begin_word] = None  # the start word is a node even when the list omits it
    buckets = _build_buckets(words)
    distance = {end_word: 0}
    used: set[_Pattern] = set()
    queue = deque([end_word])
    while queue and begin_word not in distance:
        word = queue.popleft()
        for pattern in _patterns(word):
            if pattern in used:
                continue
            used.add(pattern)
            for neighbour in buckets[pattern]:
                if neighbour not in distance:
                    distance[neighbour] = distance[word] + 1
                    queue.append(neighbour)
    if begin_word not in distance:
        return []

    def closer_words(word: str) -> Iterator[str]:
        """Yield the neighbours of word that are one step closer to the end word."""
        for pattern in _patterns(word):
            for neighbour in buckets[pattern]:
                if distance.get(neighbour) == distance[word] - 1:
                    yield neighbour

    chains: list[list[str]] = []
    path = [begin_word]
    choices = [closer_words(begin_word)]  # choices[k] lists the untried words after path[k]
    while path:
        if path[-1] == end_word:
            chains.append(path.copy())
            following = None
        else:
            following = next(choices[-1], None)
        if following is None:
            path.pop()
            choices.pop()
        else:
            path.append(following)
            choices.append(closer_words(following))
    return chains
