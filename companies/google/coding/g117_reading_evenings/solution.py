"""g117: Evenings needed to read all chapters in order, with variants."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Sequence
from itertools import accumulate


def _check(values: Sequence[int], smallest: int, name: str) -> None:
    for value in values:
        # type() is used because bool is a subclass of int.
        if type(value) is not int or value < smallest:
            raise ValueError(f"{name} needs integers of at least {smallest}: {value!r}")


def evenings_needed(chapter: Sequence[int], evening: Sequence[int]) -> int:
    """Return the number of the evening that finishes the book, or -1."""
    _check(chapter, 1, "chapter")
    _check(evening, 0, "evening")
    if not chapter:
        return 0
    done = 0  # Chapters finished so far, which is also the next chapter to read.
    for number, left in enumerate(evening, start=1):
        while done < len(chapter) and chapter[done] <= left:
            left -= chapter[done]
            done += 1
        if done == len(chapter):
            return number
    return -1


def reading_plan(
    chapter: Sequence[int], evening: Sequence[int]
) -> list[list[int]] | None:
    """Return the chapter indexes read on each evening, or None.

    The list stops at the evening that finishes the book. An evening with no
    reading has an empty list. None means that the book cannot be finished.
    """
    _check(chapter, 1, "chapter")
    _check(evening, 0, "evening")
    plan: list[list[int]] = []
    done = 0
    for left in evening:
        if done == len(chapter):
            break
        first = done
        while done < len(chapter) and chapter[done] <= left:
            left -= chapter[done]
            done += 1
        plan.append(list(range(first, done)))
    return plan if done == len(chapter) else None


def evenings_needed_with_breaks(chapter: Sequence[int], evening: Sequence[int]) -> int:
    """Return the evenings needed when a chapter may continue the next evening.

    Return -1 when the evenings are too short in total.
    """
    _check(chapter, 1, "chapter")
    _check(evening, 0, "evening")
    left = sum(chapter)
    if left == 0:
        return 0
    for number, minutes in enumerate(evening, start=1):
        left -= minutes
        if left <= 0:
            return number
    return -1


def shortest_equal_evening(chapter: Sequence[int], evenings: int) -> int:
    """Return the smallest nightly minutes that finish the book in time.

    Every one of the evenings has the same length, and the base rules apply.
    """
    _check(chapter, 1, "chapter")
    if type(evenings) is not int or evenings < 1:
        raise ValueError("there must be at least one evening")
    if not chapter:
        return 0

    def fits(minutes: int) -> bool:
        used, left = 1, minutes
        for length in chapter:
            if length > left:
                used, left = used + 1, minutes
            left -= length
        return used <= evenings

    low, high = max(chapter), sum(chapter)
    while low < high:
        middle = (low + high) // 2
        if fits(middle):
            high = middle
        else:
            low = middle + 1
    return low


class BookPlanner:
    """Answer the base question for one book and many evening schedules."""

    def __init__(self, chapter: Sequence[int]) -> None:
        _check(chapter, 1, "chapter")
        # _minutes[k] is the time for the first k chapters.
        self._minutes = list(accumulate(chapter, initial=0))

    def evenings_needed(self, evening: Sequence[int]) -> int:
        """Return the number of the evening that finishes the book, or -1."""
        _check(evening, 0, "evening")
        done, total = 0, len(self._minutes) - 1
        if total == 0:
            return 0
        for number, left in enumerate(evening, start=1):
            # Find the largest k with _minutes[k] <= time already used + tonight.
            done = bisect_right(self._minutes, self._minutes[done] + left) - 1
            if done == total:
                return number
        return -1
