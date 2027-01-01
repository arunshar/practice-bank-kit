"""Book title lookup when spaces may be extra or missing."""

from __future__ import annotations

from collections.abc import Iterable

SPACE = " "


def _letters_only(text: str) -> str:
    """Drop every plain space and keep all other characters in order."""
    return text.replace(SPACE, "")


class TitleLibrary:
    """A set of book titles that can be searched when spacing is unreliable.

    Only the plain space character counts as spacing. Matching is case-sensitive.
    """

    def __init__(self, titles: Iterable[str] = ()) -> None:
        """Create a library that holds the given titles.

        Raise ValueError when titles is one bare string, or when any title is
        invalid for add_title.
        """
        if isinstance(titles, str):
            raise ValueError("titles must be a collection of strings, not one string")
        self._stored: set[str] = set()
        # Base problem: spaceless form -> original titles, in insertion order.
        self._by_letters: dict[str, list[str]] = {}
        # "Entries stay intact" variant:
        # (first word, letter count) -> [(insertion number, title, its words)].
        self._by_first_word: dict[
            tuple[str, int], list[tuple[int, str, list[str]]]
        ] = {}
        # Word rule variant: every word of every title, and the longest length.
        self._words: set[str] = set()
        self._longest_word = 0
        for title in titles:
            self.add_title(title)

    def add_title(self, title: str) -> None:
        """Add one title. Adding the identical string again changes nothing.

        Raise ValueError when title is not a string or has no non-space character.
        """
        if not isinstance(title, str) or not _letters_only(title):
            raise ValueError("a title needs at least one non-space character")
        if title in self._stored:
            return
        number = len(self._stored)
        self._stored.add(title)
        self._by_letters.setdefault(_letters_only(title), []).append(title)

        # split(" ") yields empty strings for repeated spaces, so filter them.
        words = [word for word in title.split(SPACE) if word]
        key = (words[0], sum(map(len, words)))
        self._by_first_word.setdefault(key, []).append((number, title, words))
        self._words.update(words)
        self._longest_word = max(self._longest_word, max(map(len, words)))

    def has_title(self, query: str) -> bool:
        """Return True when some title equals query once spaces are ignored.

        A query with no non-space character returns False.
        """
        return _letters_only(query) in self._by_letters

    def find_titles(self, query: str) -> list[str]:
        """Return every title that equals query once spaces are ignored.

        Titles come back exactly as they were added, in the order they were
        added. Return an empty list when nothing matches.
        """
        return list(self._by_letters.get(_letters_only(query), ()))

    def find_titles_from_intact_entries(self, query: str) -> list[str]:
        """Return the same list as find_titles, under the "intact" variant.

        In that variant no library entry may be stored or rebuilt with its
        spaces removed. This class also keeps the index of the base problem,
        which this method never reads. A class written only for the variant
        would not build that index.
        """
        letters = _letters_only(query)
        matches: list[tuple[int, str]] = []
        # The first word of a matching title is some prefix of the query letters.
        for end in range(1, min(len(letters), self._longest_word) + 1):
            candidates = self._by_first_word.get((letters[:end], len(letters)), ())
            for number, title, words in candidates:
                offset = 0
                for word in words:
                    if not letters.startswith(word, offset):
                        break
                    offset += len(word)
                else:
                    # Letter counts agree, so the words used the whole query.
                    matches.append((number, title))
        matches.sort()
        return [title for _, title in matches]

    def is_made_of_library_words(self, query: str) -> bool:
        """Return True when query, with spaces ignored, can be cut into words
        that each appear in some title.

        The words may come from different titles, in any order, and may repeat.
        A query with no non-space character returns False.
        """
        letters = _letters_only(query)
        if not letters:
            return False
        # reachable[i]: letters[:i] can be cut into library words.
        reachable = [True] + [False] * len(letters)
        for end in range(1, len(letters) + 1):
            for start in range(max(0, end - self._longest_word), end):
                if reachable[start] and letters[start:end] in self._words:
                    reachable[end] = True
                    break
        return reachable[-1]

    def split_into_library_words(self, query: str) -> list[str] | None:
        """Return one cut of query, with spaces ignored, into library words.

        Return the cut with the fewest words. Among those, prefer the longest
        first word, then the longest second word, and so on. Return None when no
        cut exists or query has no non-space character.
        """
        letters = _letters_only(query)
        size = len(letters)
        if not size:
            return None
        # fewest[i]: fewest words that cover letters[i:], or None if none do.
        fewest: list[int | None] = [None] * size + [0]
        next_cut = [size] * (size + 1)
        for start in range(size - 1, -1, -1):
            # Ends are tried in rising order, so "<=" keeps the longest word.
            for end in range(start + 1, min(size, start + self._longest_word) + 1):
                rest = fewest[end]
                if rest is None or letters[start:end] not in self._words:
                    continue
                best = fewest[start]
                if best is None or rest + 1 <= best:
                    fewest[start] = rest + 1
                    next_cut[start] = end
        if fewest[0] is None:
            return None
        words: list[str] = []
        start = 0
        while start < size:
            words.append(letters[start : next_cut[start]])
            start = next_cut[start]
        return words
