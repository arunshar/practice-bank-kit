"""p110: rank a small text corpus against a query with word counts."""

from __future__ import annotations

import heapq
import math
import re
from collections import Counter
from typing import Dict, Iterable, List, Mapping, Sequence, Tuple

Result = Tuple[int, float]  # (document index, score)

_TOKEN = re.compile(r"[a-z0-9]+")
_DIGITS = 12  # scores are rounded to this many decimal places


def tokenize(text: str) -> List[str]:
    """Return the tokens of a text in order, in lower case."""
    return _TOKEN.findall(text.lower())


def build_vocab(corpus: Sequence[str]) -> Dict[str, int]:
    """Return a column number for every distinct token, in alphabetical order."""
    distinct = {token for text in corpus for token in tokenize(text)}
    return {token: column for column, token in enumerate(sorted(distinct))}


def vectorize(text: str, vocab: Mapping[str, int]) -> List[float]:
    """Return the count of each known token. Unknown tokens are left out."""
    vector = [0.0] * len(vocab)
    for token in tokenize(text):
        column = vocab.get(token)
        if column is not None:
            vector[column] += 1.0
    return vector


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    """Return the cosine similarity of two vectors, or 0.0 when one is all zero.

    Raise ValueError when the lengths differ.
    """
    if len(a) != len(b):
        raise ValueError("a and b have different lengths")
    dot = square_a = square_b = 0.0
    for x, y in zip(a, b):
        dot += x * y
        square_a += x * x
        square_b += y * y
    if square_a == 0.0 or square_b == 0.0:
        return 0.0
    return dot / (math.sqrt(square_a) * math.sqrt(square_b))


def _check_top_k(top_k: object) -> None:
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError(f"top_k must be an integer of at least 1, got {top_k!r}")


def _best(scored: Iterable[Result], top_k: int) -> List[Result]:
    """Return the top_k best pairs. Equal scores go by lower document index."""
    rounded = ((index, round(score, _DIGITS)) for index, score in scored)
    return heapq.nsmallest(top_k, rounded, key=lambda pair: (-pair[1], pair[0]))


def similarity_search(
    query: str, corpus: Sequence[str], top_k: int = 5
) -> List[Tuple[int, float]]:
    """Return the top_k (document index, score) pairs, best score first.

    Raise ValueError when top_k is not an integer of at least 1.
    """
    _check_top_k(top_k)
    vocab = build_vocab(corpus)
    query_vector = vectorize(query, vocab)
    return _best(
        (
            (index, cosine_similarity(query_vector, vectorize(text, vocab)))
            for index, text in enumerate(corpus)
        ),
        top_k,
    )


def vectorize_sparse(text: str) -> Dict[str, float]:
    """Return the count of each token that occurs in the text."""
    return {token: float(count) for token, count in Counter(tokenize(text)).items()}


def cosine_sparse(a: Mapping[str, float], b: Mapping[str, float]) -> float:
    """Return the cosine similarity of two token weights, or 0.0 for a zero one."""
    small, large = (a, b) if len(a) <= len(b) else (b, a)
    dot = sum(weight * large.get(token, 0.0) for token, weight in small.items())
    square_a = sum(weight * weight for weight in a.values())
    square_b = sum(weight * weight for weight in b.values())
    if square_a == 0.0 or square_b == 0.0:
        return 0.0
    return dot / (math.sqrt(square_a) * math.sqrt(square_b))


def compute_idf(corpus_tokens: Sequence[Sequence[str]]) -> Dict[str, float]:
    """Return ln((1 + N) / (1 + d)) + 1 for every token.

    N is the number of documents, and d counts the documents with the token.
    """
    containing = Counter(token for tokens in corpus_tokens for token in set(tokens))
    total = len(corpus_tokens)
    return {
        token: math.log((1 + total) / (1 + count)) + 1.0
        for token, count in containing.items()
    }


def tfidf_vector(tokens: Sequence[str], idf: Mapping[str, float]) -> Dict[str, float]:
    """Return count times idf for every token that idf knows."""
    return {
        token: count * idf[token]
        for token, count in Counter(tokens).items()
        if token in idf
    }


class TextIndex:
    """A corpus that is prepared once and then answers many queries.

    With use_idf=False every token weight is its count. With use_idf=True it is
    the count times the value from compute_idf.
    """

    def __init__(self, corpus: Sequence[str], use_idf: bool = False) -> None:
        corpus_tokens = [tokenize(text) for text in corpus]
        self._size = len(corpus_tokens)
        weights = compute_idf(corpus_tokens)
        self._weights = weights if use_idf else dict.fromkeys(weights, 1.0)
        # For each token: the documents that contain it, with unit-length weights.
        self._postings: Dict[str, List[Result]] = {token: [] for token in weights}
        for index, tokens in enumerate(corpus_tokens):
            for token, weight in self._unit(tokens).items():
                self._postings[token].append((index, weight))

    def _unit(self, tokens: Sequence[str]) -> Dict[str, float]:
        vector = tfidf_vector(tokens, self._weights)
        length = math.sqrt(sum(weight * weight for weight in vector.values()))
        return {token: weight / length for token, weight in vector.items()}

    def search(self, query: str, top_k: int = 5) -> List[Tuple[int, float]]:
        """Return the top_k (document index, score) pairs, best score first.

        Raise ValueError when top_k is not an integer of at least 1.
        """
        _check_top_k(top_k)
        scores: Dict[int, float] = {}
        for token, query_weight in self._unit(tokenize(query)).items():
            for index, weight in self._postings[token]:
                scores[index] = scores.get(index, 0.0) + query_weight * weight
        results = _best(scores.items(), top_k)
        # Documents without a shared token score 0 and follow in index order.
        for index in range(self._size):
            if len(results) == min(top_k, self._size):
                break
            if index not in scores:
                results.append((index, 0.0))
        return results
