"""p123: TF-IDF vectors for a small corpus, with no library vectorizer.

Words, weights and options follow the rules in question.md.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Mapping, Sequence

import numpy as np

_WORD = re.compile(r"[a-z0-9]+")  # ASCII letters and digits only
_TF_KINDS = ("count", "frequency", "log")
_IDF_KINDS = ("smoothed", "textbook")


def tokenize(text: str) -> list[str]:
    """Return the lowercase words of text, in order and with repeats.

    Raise ValueError if text is not a string.
    """
    if not isinstance(text, str):
        raise ValueError(f"not a string: {text!r}")
    return _WORD.findall(text.lower())


def _word_counts(corpus: Sequence[str]) -> list[Counter[str]]:
    """Count the words of each document."""
    # A bare string is a sequence too, and each character would become a document.
    if isinstance(corpus, str):
        raise ValueError("expected a list of documents, not one string")
    return [Counter(tokenize(document)) for document in corpus]


def _idf_of(counts: Sequence[Counter[str]], kind: str) -> dict[str, float]:
    """Give each word of the corpus its inverse document frequency."""
    documents_with: Counter[str] = Counter()
    for count in counts:
        documents_with.update(count.keys())  # Each document adds 1 per word.
    n = len(counts)
    if kind == "smoothed":
        return {word: math.log((1 + n) / (1 + df)) + 1.0 for word, df in documents_with.items()}
    return {word: math.log(n / df) for word, df in documents_with.items()}


def _vector_of(
    count: Counter[str], idf: Mapping[str, float], tf: str, normalize: bool
) -> dict[str, float]:
    """Weigh the words of one document. Words with weight 0 are left out."""
    length = sum(count.values())
    vector = {}
    for word, times in count.items():
        weight = idf.get(word, 0.0)  # A word outside the corpus has no weight.
        if weight == 0.0:
            continue
        if tf == "count":
            weight *= times
        elif tf == "frequency":
            weight *= times / length
        else:
            weight *= 1.0 + math.log(times)
        vector[word] = weight
    if normalize:
        norm = math.hypot(*vector.values())
        # An empty vector has norm 0, but it also has no entry to divide.
        vector = {word: weight / norm for word, weight in vector.items()}
    return vector


def fit_transform(
    corpus: Sequence[str], tf: str = "count", idf: str = "smoothed", normalize: bool = True
) -> tuple[dict[str, float], list[dict[str, float]]]:
    """Return (idf of each word, one {word: weight} dictionary per document).

    tf is "count", "frequency" or "log", and idf is "smoothed" or "textbook".
    Words with weight 0 are left out of the dictionaries of the documents.
    Raise ValueError for an unknown option, a single string as the corpus, or
    a document that is not a string.
    """
    if tf not in _TF_KINDS:
        raise ValueError(f"unknown tf: {tf!r}")
    if idf not in _IDF_KINDS:
        raise ValueError(f"unknown idf: {idf!r}")
    counts = _word_counts(corpus)
    weights = _idf_of(counts, idf)
    return weights, [_vector_of(count, weights, tf, normalize) for count in counts]


def transform(text: str, idf: Mapping[str, float]) -> dict[str, float]:
    """Variant 2: Return the normalized {word: weight} dictionary of a new text.

    Words that are not in idf are left out. Raise ValueError if text is not a
    string.
    """
    return _vector_of(Counter(tokenize(text)), idf, "count", True)


def similarity(first: Mapping[str, float], second: Mapping[str, float]) -> float:
    """Variant 3: Return the dot product of two {word: weight} dictionaries."""
    if len(first) > len(second):
        first, second = second, first
    return sum((weight * second[word] for word, weight in first.items() if word in second), 0.0)


def fit_transform_dense(corpus: Sequence[str]) -> tuple[list[str], np.ndarray]:
    """Variant 1: Return (sorted words, array with one row per document).

    Column j belongs to word j. The weights are those of fit_transform with
    its default options. Raise ValueError for the same corpora.
    """
    counts = _word_counts(corpus)
    vocabulary = sorted(set().union(*counts))
    column = {word: j for j, word in enumerate(vocabulary)}
    tf = np.zeros((len(counts), len(vocabulary)))
    for i, count in enumerate(counts):
        for word, times in count.items():
            tf[i, column[word]] = times
    documents_with = np.count_nonzero(tf, axis=0)
    weighted = tf * (np.log((1 + len(counts)) / (1 + documents_with)) + 1.0)
    norms = np.sqrt((weighted * weighted).sum(axis=1, keepdims=True))
    norms[norms == 0.0] = 1.0  # A document without words keeps a row of zeros.
    return vocabulary, weighted / norms
