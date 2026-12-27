"""f059: target coverage, target counts and the shortest covering excerpt.

A span is a pair (start, end) of character offsets into the ORIGINAL document.
The start is included and the end is not, so the text is document[start:end].
"""
from __future__ import annotations

import heapq
import unicodedata
from collections import Counter
from typing import Callable, Iterable, Iterator, NamedTuple, Optional, Sequence

Span = tuple[int, int]


class Word(NamedTuple):
    """One document word: its normalized text and its place in the original."""

    text: str
    start: int  # first character, included
    end: int  # one past the last character
    index: int  # 0 for the first word of the document


class Report(NamedTuple):
    """The three answers for one document and one target list."""

    covered: bool
    counts: dict[str, int]
    excerpt: Optional[str]


# A joiner stays inside a word only when a letter or digit stands on each side.
# The typographic forms map to the plain ASCII ones.
_JOINERS = {"'": "'", "\u2019": "'", "-": "-", "\u2010": "-", "\u2011": "-"}


# ------------------------------------------------------------- normalization


def _continues_word(char: str) -> bool:
    # A combining mark (an accent stored on its own) belongs to the letter
    # before it, so it must not split the word.
    return char.isalnum() or unicodedata.category(char).startswith("M")


def _normalize(raw: str) -> str:
    plain = "".join(_JOINERS.get(char, char) for char in raw)
    folded = unicodedata.normalize("NFC", plain).casefold()
    return unicodedata.normalize("NFC", folded)


def split_words(document: str) -> list[Word]:
    """Return the words of the document in order, with their original offsets."""
    words: list[Word] = []
    size = len(document)
    i = 0
    while i < size:
        if not document[i].isalnum():
            i += 1
            continue
        start = i
        i += 1
        while i < size:
            if _continues_word(document[i]):
                i += 1
            elif (
                document[i] in _JOINERS
                and i + 1 < size
                and document[i + 1].isalnum()
            ):
                i += 2
            else:
                break
        words.append(Word(_normalize(document[start:i]), start, i, len(words)))
    return words


def _needed(targets: Iterable[str]) -> Counter[str]:
    """Count the normalized targets, in order of first appearance."""
    if isinstance(targets, str):
        raise ValueError("targets must be a list of words, not one string")
    need: Counter[str] = Counter()
    for position, target in enumerate(targets):
        words = split_words(target) if isinstance(target, str) else []
        if len(words) != 1:
            raise ValueError(
                f"targets[{position}] must hold exactly one word: {target!r}"
            )
        need[words[0].text] += 1
    return need


# --------------------------------------------------------------- window core


def _covering_windows(
    hits: Sequence[Word], need: Counter[str]
) -> Iterator[tuple[Word, Word]]:
    """Yield (first, last) word pairs that cover `need`.

    `hits` holds only target words, in document order. For each last word,
    every start that has not been dropped yet and still covers is yielded.
    """
    have: dict[str, int] = dict.fromkeys(need, 0)
    unmet = len(need)  # distinct targets whose count is still too low
    left = 0
    for last in hits:
        have[last.text] += 1
        # Equality, not >=, so an extra copy does not count twice.
        if have[last.text] == need[last.text]:
            unmet -= 1
        while unmet == 0:
            first = hits[left]
            yield first, last
            if have[first.text] == need[first.text]:
                unmet += 1
            have[first.text] -= 1
            left += 1


def _characters(first: Word, last: Word) -> int:
    return last.end - first.start


def _word_total(first: Word, last: Word) -> int:
    return last.index - first.index + 1


def _best_span(
    hits: Sequence[Word],
    need: Counter[str],
    measure: Callable[[Word, Word], int],
) -> Optional[Span]:
    if not need:
        return (0, 0)
    best: Optional[Span] = None
    best_size = 0
    for first, last in _covering_windows(hits, need):
        size = measure(first, last)
        if best is None or size < best_size:  # strict, so the leftmost stays
            best, best_size = (first.start, last.end), size
    return best


def _hits(document: str, need: Counter[str]) -> list[Word]:
    return [word for word in split_words(document) if word.text in need]


def _count_hits(hits: Iterable[Word], need: Counter[str]) -> dict[str, int]:
    counts = dict.fromkeys(need, 0)
    for word in hits:
        counts[word.text] += 1
    return counts


def _is_covered(counts: dict[str, int], need: Counter[str]) -> bool:
    return all(counts[text] >= amount for text, amount in need.items())


def _report(document: str, hits: Sequence[Word], need: Counter[str]) -> Report:
    counts = _count_hits(hits, need)
    span = _best_span(hits, need, _characters)
    excerpt = None if span is None else document[span[0] : span[1]]
    return Report(_is_covered(counts, need), counts, excerpt)


# -------------------------------------------------------------- base problem


def count_targets(document: str, targets: Sequence[str]) -> dict[str, int]:
    """Return how often each distinct normalized target occurs in the document.

    Keys follow the order of first appearance in `targets`. A target that never
    occurs has the value 0. Raise ValueError for a target that is not one word.
    """
    need = _needed(targets)
    return _count_hits(_hits(document, need), need)


def covers_targets(document: str, targets: Sequence[str]) -> bool:
    """Return True when the document holds every target with its multiplicity."""
    need = _needed(targets)
    return _is_covered(_count_hits(_hits(document, need), need), need)


def shortest_excerpt_span(
    document: str, targets: Sequence[str]
) -> Optional[Span]:
    """Return the span of the covering excerpt with the fewest characters.

    The leftmost one wins a tie. Return None when the document does not cover
    the targets, and (0, 0) when there are no targets.
    """
    need = _needed(targets)
    return _best_span(_hits(document, need), need, _characters)


def analyze_document(document: str, targets: Sequence[str]) -> Report:
    """Return coverage, target counts and the shortest excerpt together.

    The excerpt is original text. It is None when the targets are not covered,
    and "" when there are no targets.
    """
    need = _needed(targets)
    return _report(document, _hits(document, need), need)


# ------------------------------------------------------------------ variants


def fewest_words_span(document: str, targets: Sequence[str]) -> Optional[Span]:
    """Return the span of the covering excerpt with the fewest words.

    Every document word inside the excerpt counts. Ties, missing coverage and
    an empty target list follow the rules of shortest_excerpt_span.
    """
    need = _needed(targets)
    return _best_span(_hits(document, need), need, _word_total)


def all_shortest_spans(document: str, targets: Sequence[str]) -> list[Span]:
    """Return every covering span that ties for the fewest characters.

    The list is ordered by start. It is [] when the targets are not covered,
    and [(0, 0)] when there are no targets.
    """
    need = _needed(targets)
    if not need:
        return [(0, 0)]
    spans: list[Span] = []
    best_size = 0
    for first, last in _covering_windows(_hits(document, need), need):
        size = _characters(first, last)
        if not spans or size < best_size:
            spans, best_size = [(first.start, last.end)], size
        elif size == best_size:
            spans.append((first.start, last.end))
    return spans


class DocumentSearcher:
    """Answer many target lists for one fixed document."""

    def __init__(self, document: str) -> None:
        """Prepare the document once."""
        self._document = document
        self._places: dict[str, list[Word]] = {}
        for word in split_words(document):
            self._places.setdefault(word.text, []).append(word)

    def analyze(self, targets: Sequence[str]) -> Report:
        """Return the same report as analyze_document for these targets."""
        need = _needed(targets)
        lists = [self._places.get(text, []) for text in need]
        # Each list is already in document order, so a merge is enough.
        hits = list(heapq.merge(*lists, key=lambda word: word.start))
        return _report(self._document, hits, need)
