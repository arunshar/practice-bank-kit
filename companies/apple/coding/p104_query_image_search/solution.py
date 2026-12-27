"""Find the corpus images whose embeddings are closest in angle to a query's."""

from __future__ import annotations

import heapq
import math
from typing import Any, Callable, Sequence

Extractor = Callable[[list], Sequence[Sequence[float]]]

# Scores that agree to this many decimal places count as equal.
SCORE_DECIMALS = 12


def _check_top_k(top_k: int) -> None:
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError(f"top_k must be a positive integer, got {top_k!r}")


def _unit(vector: Sequence[float]) -> list[float]:
    """Scale a vector to length 1. A zero vector stays zero."""
    values = [float(x) for x in vector]
    if not values:
        raise ValueError("an embedding must have at least one value")
    if not all(math.isfinite(x) for x in values):
        raise ValueError("an embedding holds NaN or infinity")
    norm = math.hypot(*values)  # does not overflow on the squares
    if math.isinf(norm):
        raise ValueError("an embedding is too long for a float")
    if norm == 0.0:
        return values
    # A subnormal length has too few bits to divide by. Scaling by a power of two
    # first is exact for ordinary values and keeps the division accurate.
    exponent = math.frexp(max(map(abs, values)))[1]
    scaled = [math.ldexp(x, -exponent) for x in values]
    norm = math.hypot(*scaled)
    return [x / norm for x in scaled]


def _embed(
    images: Sequence[Any], extract_features: Extractor, batch_size: int | None
) -> list[list[float]]:
    """Run the extractor in chunks and return unit-length embeddings."""
    if batch_size is not None and (
        isinstance(batch_size, bool)
        or not isinstance(batch_size, int)
        or batch_size < 1
    ):
        raise ValueError(f"batch_size must be None or positive, got {batch_size!r}")
    step = batch_size or max(len(images), 1)
    units: list[list[float]] = []
    for start in range(0, len(images), step):  # no call for an empty input
        chunk = list(images[start : start + step])
        rows = extract_features(chunk)
        if len(rows) != len(chunk):
            raise ValueError("the extractor must return one embedding per image")
        units.extend(_unit(row) for row in rows)
    if len({len(u) for u in units}) > 1:
        raise ValueError("embeddings have different lengths")
    return units


def _rank(query: list[float], corpus: list[list[float]], top_k: int) -> list[int]:
    """Indices of the top_k unit vectors in corpus, best first."""
    if corpus and len(query) != len(corpus[0]):
        raise ValueError("query and corpus embeddings have different lengths")
    # On unit vectors the dot product is the cosine similarity.
    scores = [
        round(math.fsum(a * b for a, b in zip(query, row)), SCORE_DECIMALS)
        for row in corpus
    ]
    # A heap of size k, so this costs O(N log k). The index breaks ties.
    return heapq.nsmallest(
        min(top_k, len(scores)), range(len(scores)), key=lambda i: (-scores[i], i)
    )


class ImageIndex:
    """A corpus that is processed once and then searched many times."""

    def __init__(
        self,
        corpus: Sequence[Any],
        extract_features: Extractor,
        *,
        batch_size: int | None = None,
    ) -> None:
        """Prepare the corpus images.

        No single call to extract_features receives more than batch_size images.
        """
        self._extract = extract_features
        self._batch_size = batch_size
        self._corpus = _embed(corpus, extract_features, batch_size)

    def search(self, query: Any, top_k: int = 1) -> list[int]:
        """Return the indices of the top_k most similar images, best first."""
        _check_top_k(top_k)
        if not self._corpus:
            return []
        (unit_query,) = _embed([query], self._extract, None)
        return _rank(unit_query, self._corpus, top_k)


def most_similar(
    query: Any,
    corpus: Sequence[Any],
    extract_features: Extractor,
    top_k: int = 1,
    *,
    batch_size: int | None = None,
) -> list[int]:
    """Return the indices of the top_k corpus images most similar to query.

    The best match comes first. No single call to extract_features receives
    more than batch_size images.
    """
    _check_top_k(top_k)
    return ImageIndex(corpus, extract_features, batch_size=batch_size).search(
        query, top_k
    )


def most_similar_batched(
    queries: Sequence[Any],
    corpus: Sequence[Any],
    extract_features: Extractor,
    top_k: int = 1,
    *,
    batch_size: int | None = None,
) -> list[list[int]]:
    """Return one ranked list of corpus indices per query, in query order.

    No single call to extract_features receives more than batch_size images.
    """
    _check_top_k(top_k)
    index = ImageIndex(corpus, extract_features, batch_size=batch_size)
    unit_queries = _embed(queries, extract_features, batch_size)
    return [_rank(q, index._corpus, top_k) for q in unit_queries]
