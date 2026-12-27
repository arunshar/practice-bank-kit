"""l040: Can Place Flowers with many queries."""

from typing import Iterable, List, Sequence

_ASCII_DIGITS = frozenset("0123456789")


def _is_int(value: object) -> bool:
    """Return True for a real int. A bool does not count."""
    return isinstance(value, int) and not isinstance(value, bool)


def _check_bed(bed: Sequence[int]) -> None:
    """Raise ValueError unless bed is a valid starting bed."""
    if len(bed) == 0:
        raise ValueError("the bed needs at least one plot")
    previous = 0
    for plot in bed:
        if not _is_int(plot) or plot not in (0, 1):
            raise ValueError("every plot must be the integer 0 or 1")
        if plot == 1 and previous == 1:
            raise ValueError("the starting bed has two neighboring flowers")
        previous = plot


def _check_count(n: int) -> None:
    """Raise ValueError unless n is an int that is at least 0."""
    if not _is_int(n) or n < 0:
        raise ValueError("n must be an int that is at least 0")


def _max_additional_flowers(bed: Sequence[int]) -> int:
    """Return the largest number of flowers that can be added to bed.

    The caller's bed is not changed. An invalid bed raises ValueError.
    """
    _check_bed(bed)
    last_plot = len(bed) - 1
    added = 0
    # Position of the nearest flower on the left, old or new. The start value
    # -2 means that plot 0 has no flower beside it.
    last_flower = -2
    for i, plot in enumerate(bed):
        if plot == 1:
            last_flower = i
            continue
        left_is_clear = i - last_flower >= 2
        right_is_clear = i == last_plot or bed[i + 1] == 0
        if left_is_clear and right_is_clear:
            added += 1
            last_flower = i
    return added


class FlowerBed:
    """Answers many yes or no questions about one starting bed."""

    def __init__(self, bed: Sequence[int]) -> None:
        """Prepare the object. An invalid bed raises ValueError."""
        self._capacity = _max_additional_flowers(bed)

    def can_plant(self, n: int) -> bool:
        """Return True when at least n more flowers fit in the starting bed.

        An n that is negative or not an int raises ValueError.
        """
        _check_count(n)
        return n <= self._capacity


def answer_queries(bed: Sequence[int], queries: Iterable[int]) -> List[bool]:
    """Return one boolean per query, in the order of the queries.

    Entry i says whether at least queries[i] more flowers fit in the bed.
    """
    flower_bed = FlowerBed(bed)
    return [flower_bed.can_plant(n) for n in queries]


def solve_text(text: str) -> str:
    """Return the output text for an input text in the format of the question.

    The result has one line per query, "true" or "false", and no final
    newline. Text that breaks the format raises ValueError.
    """
    tokens = text.split()
    for token in tokens:
        # int() alone would accept signs, underscores and non-ASCII digits.
        if not _ASCII_DIGITS.issuperset(token):
            raise ValueError("every value must be written with ASCII digits")
    if len(tokens) < 2:
        raise ValueError("the first line must hold m and q")
    values = [int(token) for token in tokens]
    m, q = values[0], values[1]
    if m < 1 or q < 1:
        raise ValueError("m and q must be at least 1")
    if len(values) != 2 + m + q:
        raise ValueError("the number of values does not match m and q")
    answers = answer_queries(values[2:2 + m], values[2 + m:])
    return "\n".join("true" if answer else "false" for answer in answers)


def can_place_flowers(bed: Sequence[int], n: int) -> bool:
    """Return True when at least n more flowers fit in the bed (one query)."""
    _check_count(n)
    return n <= _max_additional_flowers(bed)


class RangeFlowerBed:
    """Answers questions about a part of one starting bed."""

    def __init__(self, bed: Sequence[int]) -> None:
        """Prepare the object. An invalid bed raises ValueError."""
        _check_bed(bed)
        m = len(bed)
        self._size = m
        # A plot is open when it is empty and has no old flower beside it.
        is_open = [
            bed[i] == 0
            and (i == 0 or bed[i - 1] == 0)
            and (i == m - 1 or bed[i + 1] == 0)
            for i in range(m)
        ]
        # _run_stop[i] is the first plot at or after i that is not open.
        self._run_stop = [m] * (m + 1)
        for i in range(m - 1, -1, -1):
            self._run_stop[i] = self._run_stop[i + 1] if is_open[i] else i
        # _planted[i] counts the new flowers in plots 0 to i - 1 when each run
        # of open plots is filled at its 1st, 3rd, 5th, ... plot.
        self._planted = [0] * (m + 1)
        previous_filled = False
        for i in range(m):
            previous_filled = is_open[i] and not previous_filled
            self._planted[i + 1] = self._planted[i] + int(previous_filled)

    def _count(self, start: int, end: int) -> int:
        """Return how many flowers can be added inside plots start to end.

        Both ends are included. An invalid range raises ValueError.
        """
        if not _is_int(start) or not _is_int(end):
            raise ValueError("start and end must be ints")
        if not 0 <= start <= end < self._size:
            raise ValueError("the range must satisfy 0 <= start <= end < size")
        # The range may cut into a run, so that first piece is counted afresh.
        first_stop = min(self._run_stop[start], end + 1)
        first_piece = (first_stop - start + 1) // 2
        # Every later run begins inside the range, so the stored counts fit.
        return first_piece + self._planted[end + 1] - self._planted[first_stop]

    def can_plant(self, start: int, end: int, n: int) -> bool:
        """Return True when at least n flowers can be added in plots start to end.

        Both ends are included. Old flowers outside the range still count as
        neighbors. An invalid range or an invalid n raises ValueError.
        """
        _check_count(n)
        return n <= self._count(start, end)


if __name__ == "__main__":
    import sys

    print(solve_text(sys.stdin.read()))
