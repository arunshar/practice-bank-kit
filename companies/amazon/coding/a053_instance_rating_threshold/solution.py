"""Reference solution for a053: Largest k with at least k instances rated k or higher."""
from __future__ import annotations

from collections import Counter
from typing import Sequence


def _check_rating(rating: int) -> int:
    """Return the rating, or raise ValueError unless it is an int of 0 or more (no bool)."""
    if isinstance(rating, bool) or not isinstance(rating, int) or rating < 0:
        raise ValueError(f"a rating must be an integer of 0 or more, got {rating!r}")
    return rating


def largest_threshold(ratings: Sequence[int]) -> int:
    """Return the largest k such that at least k ratings are k or higher.

    Return 0 when no positive k works. Raise ValueError for an invalid rating.
    """
    ordered = sorted((_check_rating(r) for r in ratings), reverse=True)
    k = 0
    # ordered[k] is the (k + 1)-th best rating, so it decides whether k + 1 works.
    while k < len(ordered) and ordered[k] >= k + 1:
        k += 1
    return k


def largest_threshold_fast(ratings: Sequence[int]) -> int:
    """Return the same answer as largest_threshold, including the same errors.

    This version must meet the time limit of the faster variant.
    """
    n = len(ratings)
    counts = [0] * (n + 1)  # counts[v] = ratings equal to v, and counts[n] = n or more
    for rating in ratings:
        counts[min(_check_rating(rating), n)] += 1

    at_least = 0  # number of ratings that are k or higher
    for k in range(n, 0, -1):
        at_least += counts[k]
        if at_least >= k:
            return k
    return 0


def largest_threshold_sorted(ratings: Sequence[int]) -> int:
    """Return the largest k such that at least k ratings are k or higher.

    The ratings come in order from lowest to highest, and this order is not checked.
    Raise ValueError if a rating that is read is invalid.
    """
    n = len(ratings)
    low, high = 0, n  # the answer always lies in [low, high], and low is supported
    while low < high:
        k = (low + high + 1) // 2  # round up, so that low = k makes progress
        # The k best ratings are the last k, and the weakest of them is at n - k.
        if _check_rating(ratings[n - k]) >= k:
            low = k
        else:
            high = k - 1
    return low


class LiveThreshold:
    """Hold a changing collection of ratings and report its largest supported k."""

    def __init__(self) -> None:
        """Start with no ratings, so the threshold is 0."""
        self._counts: Counter[int] = Counter()
        self._k = 0
        self._at_least_k = 0  # number of ratings that are self._k or higher

    def add(self, rating: int) -> None:
        """Add one rating. Raise ValueError if it is invalid."""
        self._counts[_check_rating(rating)] += 1
        if rating >= self._k:
            self._at_least_k += 1
        # One new rating can raise the answer by at most 1, so one check is enough.
        at_least_next = self._at_least_k - self._counts[self._k]
        if at_least_next >= self._k + 1:
            self._k += 1
            self._at_least_k = at_least_next

    def remove(self, rating: int) -> None:
        """Remove one copy of a rating.

        Raise ValueError if the rating is invalid or not present, and change nothing.
        """
        if self._counts[_check_rating(rating)] == 0:
            raise ValueError(f"no instance has the rating {rating}")
        self._counts[rating] -= 1
        if self._counts[rating] == 0:
            del self._counts[rating]  # keep only ratings that are present
        if rating >= self._k:
            self._at_least_k -= 1
        # One lost rating can lower the answer by at most 1.
        if self._at_least_k < self._k:
            self._k -= 1
            self._at_least_k += self._counts[self._k]

    def threshold(self) -> int:
        """Return the largest k such that at least k current ratings are k or higher."""
        return self._k
