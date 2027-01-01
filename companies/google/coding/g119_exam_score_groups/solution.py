"""g119: Count exam scores that fail, pass, or pass with honors, with variants."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterable, Sequence
from itertools import accumulate

TOP = 100


def _check(score: int) -> int:
    # type() is used because bool is a subclass of int.
    if type(score) is not int or not 0 <= score <= TOP:
        raise ValueError(f"not an integer score from 0 to {TOP}: {score!r}")
    return score


def count_exam_groups(results: Iterable[int]) -> list[int]:
    """Return [failed, passed without honors, passed with honors]."""
    failed = plain = honors = 0
    for score in results:
        _check(score)
        if score < 50:
            failed += 1
        elif score > 80:
            honors += 1
        else:
            plain += 1
    return [failed, plain, honors]


def count_grade_bands(results: Iterable[int], starts: Sequence[int]) -> list[int]:
    """Return the number of scores in each band, from the lowest band up.

    Each value in starts is the lowest score of a band, in increasing order.
    Scores below starts[0] form one extra band at the front of the answer.
    """
    for start in starts:
        _check(start)
    if any(low >= high for low, high in zip(starts, starts[1:])):
        raise ValueError("starts must increase strictly")
    counts = [0] * (len(starts) + 1)
    for score in results:
        # A score equal to a start belongs to the band that begins there.
        counts[bisect_right(starts, _check(score))] += 1
    return counts


class ScoreReport:
    """Answer the base question for one list of scores and any two limits."""

    def __init__(self, results: Iterable[int]) -> None:
        counts = [0] * (TOP + 1)
        for score in results:
            counts[_check(score)] += 1
        # _below[s] is the number of scores that are less than s.
        self._below = list(accumulate(counts, initial=0))

    def groups(self, pass_from: int = 50, honors_above: int = 80) -> list[int]:
        """Return the three counts, with a pass at pass_from or more."""
        if _check(pass_from) > _check(honors_above):
            raise ValueError("pass_from must not be above honors_above")
        failed = self._below[pass_from]
        not_honors = self._below[honors_above + 1]
        return [failed, not_honors - failed, self._below[-1] - not_honors]
