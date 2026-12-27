"""x013: Find documents that contain a word or a phrase."""

from bisect import bisect_left, bisect_right
from collections import Counter
from collections.abc import Iterable, Iterator


class DocumentSearch:
    """A collection of documents that answers many word and phrase searches.

    The first document gets id 0, the next one id 1, and so on. An id is never
    used again, even after its document is removed.
    """

    def __init__(self, documents: Iterable[str] = ()) -> None:
        """Start with the given documents, in order.

        Raise ValueError when documents is a single string or holds a value
        that is not a string.
        """
        if isinstance(documents, str):
            raise ValueError("documents must be a list of strings")
        self._texts: dict[int, str] = {}
        # word -> {document id -> increasing positions of the word}
        # Ids only grow, so each inner dict is also in increasing id order.
        self._index: dict[str, dict[int, list[int]]] = {}
        self._next_id = 0
        for document in documents:
            self.add(document)

    def add(self, document: str) -> int:
        """Store one document and return its id.

        Raise ValueError when document is not a string.
        """
        if not isinstance(document, str):
            raise ValueError("a document must be a string")
        doc_id = self._next_id
        self._next_id += 1
        self._texts[doc_id] = document
        for position, word in enumerate(_words(document)):
            self._index.setdefault(word, {}).setdefault(doc_id, []).append(position)
        return doc_id

    def remove(self, doc_id: int) -> None:
        """Delete one document, so that no later search returns it.

        Raise ValueError when no stored document has this id.
        """
        # bool is a subclass of int, so True would otherwise mean id 1.
        if type(doc_id) is not int or doc_id not in self._texts:
            raise ValueError(f"no document has id {doc_id!r}")
        for word in set(_words(self._texts.pop(doc_id))):
            postings = self._index[word]
            del postings[doc_id]
            if not postings:
                del self._index[word]

    def search(self, phrase: str) -> list[str]:
        """Return the original text of every document that contains the phrase.

        The words must appear in order and side by side. Results are in
        increasing id order. Raise ValueError when phrase has no word.
        """
        words = _phrase_words(phrase)
        return [
            self._texts[doc_id]
            for doc_id in self._candidates(words)
            if next(self._starts(doc_id, words), None) is not None
        ]

    def find_phrase(self, phrase: str) -> dict[int, list[int]]:
        """Return {document id: word positions where the phrase starts}.

        Positions count words from 0 and are increasing. Overlapping matches
        all count. Documents without a match are left out. Raise ValueError
        when phrase has no word.
        """
        words = _phrase_words(phrase)
        found = {}
        for doc_id in self._candidates(words):
            starts = list(self._starts(doc_id, words))
            if starts:
                found[doc_id] = starts
        return found

    def search_in_order(self, phrase: str) -> list[str]:
        """Return the text of every document that has the words in order.

        Other words may stand between them. A repeated word needs a separate
        occurrence each time. Results are in increasing id order. Raise
        ValueError when phrase has no word.
        """
        words = _phrase_words(phrase)
        return [
            self._texts[doc_id]
            for doc_id in self._candidates(words)
            if self._has_in_order(doc_id, words)
        ]

    def search_all_words(self, phrase: str) -> list[str]:
        """Return the text of every document that has all the words, in any order.

        A word that the phrase repeats k times must occur at least k times.
        Results are in increasing id order. Raise ValueError when phrase has
        no word.
        """
        words = _phrase_words(phrase)
        needed = Counter(words)
        return [
            self._texts[doc_id]
            for doc_id in self._candidates(words)
            if all(len(self._index[w][doc_id]) >= k for w, k in needed.items())
        ]

    def _candidates(self, words: list[str]) -> list[int]:
        """Ids of the documents that hold every word, in increasing order."""
        postings = [self._index.get(word, {}) for word in set(words)]
        rarest = min(postings, key=len)
        return [d for d in rarest if all(d in other for other in postings)]

    def _starts(self, doc_id: int, words: list[str]) -> Iterator[int]:
        """Yield each start of the phrase in a document that holds every word."""
        positions = [self._index[word][doc_id] for word in words]
        # Anchor on the word with the fewest occurrences in this document.
        anchor = min(range(len(words)), key=lambda i: len(positions[i]))
        for position in positions[anchor]:
            start = position - anchor
            # A negative start fails here, because no position is negative.
            if all(_contains(row, start + i) for i, row in enumerate(positions)):
                yield start

    def _has_in_order(self, doc_id: int, words: list[str]) -> bool:
        """Take the earliest usable occurrence of each word in turn."""
        last = -1
        for word in words:
            row = self._index[word][doc_id]
            i = bisect_right(row, last)  # first position strictly after last
            if i == len(row):
                return False
            last = row[i]
        return True


def search_documents(documents: Iterable[str], phrase: str) -> list[str]:
    """Return the original text of every document that contains the phrase.

    The words must appear in order and side by side, and upper and lower case
    are equal. Results keep the input order. Raise ValueError when phrase has
    no word or when an input has the wrong type.
    """
    return DocumentSearch(documents).search(phrase)


def _words(text: str) -> list[str]:
    """Split on whitespace and remove case differences."""
    return [word.casefold() for word in text.split()]


def _phrase_words(phrase: str) -> list[str]:
    if not isinstance(phrase, str):
        raise ValueError("phrase must be a string")
    words = _words(phrase)
    if not words:
        raise ValueError("phrase must contain at least one word")
    return words


def _contains(row: list[int], value: int) -> bool:
    """Binary search in an increasing list."""
    i = bisect_left(row, value)
    return i < len(row) and row[i] == value
