"""b062: number stream summarized as disjoint intervals.

StreamIntervals is the base answer. The other classes and functions are the
practice variants listed in question.md.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right

Interval = tuple[int, int]


def _check_value(value: int) -> None:
    """Accept only plain non-negative integers. bool is refused on purpose."""
    if type(value) is not int or value < 0:
        raise ValueError(f"expected a non-negative integer, got {value!r}")


class StreamIntervals:
    """Base problem: keep only the intervals, sorted by start.

    _starts[i] and _ends[i] describe interval i. Two neighbours always have at
    least one missing value between them: _ends[i] + 2 <= _starts[i + 1].
    Both lists are therefore strictly increasing, so binary search works.
    """

    def __init__(self) -> None:
        self._starts: list[int] = []
        self._ends: list[int] = []

    def add_num(self, value: int) -> None:
        """Record one value. A repeated value changes nothing.

        O(log k) comparisons, plus O(k) list shifting when k changes.
        """
        _check_value(value)
        starts, ends = self._starts, self._ends

        # Intervals before index `right` start at or before value.
        right = bisect_right(starts, value)
        left = right - 1

        if left >= 0 and value <= ends[left]:
            return  # The value is already covered.

        joins_left = left >= 0 and ends[left] == value - 1
        joins_right = right < len(starts) and starts[right] == value + 1

        if joins_left and joins_right:
            # The value fills the one-number gap, so two intervals become one.
            ends[left] = ends[right]
            del starts[right]
            del ends[right]
        elif joins_left:
            ends[left] = value
        elif joins_right:
            starts[right] = value
        else:
            starts.insert(right, value)
            ends.insert(right, value)

    def contains(self, value: int) -> bool:
        """Say whether the value is in the current set. O(log k)."""
        _check_value(value)
        left = bisect_right(self._starts, value) - 1
        return left >= 0 and value <= self._ends[left]

    def get_intervals(self) -> list[Interval]:
        """Return a new sorted list of closed intervals. O(k)."""
        return list(zip(self._starts, self._ends))


class EditableIntervals(StreamIntervals):
    """Variants 1 and 2: add a whole range at once, and remove a value."""

    def add_range(self, low: int, high: int) -> None:
        """Record every value in the closed range [low, high]."""
        _check_value(low)
        _check_value(high)
        if low > high:
            raise ValueError(f"low {low} is greater than high {high}")
        starts, ends = self._starts, self._ends

        # Intervals first..last-1 overlap the range or sit right next to it.
        first = bisect_left(ends, low - 1)
        last = bisect_right(starts, high + 1)
        if first < last:
            low = min(low, starts[first])
            high = max(high, ends[last - 1])
        starts[first:last] = [low]
        ends[first:last] = [high]

    def remove_num(self, value: int) -> bool:
        """Delete the value from the set. Return False if it was absent."""
        _check_value(value)
        starts, ends = self._starts, self._ends
        i = bisect_right(starts, value) - 1
        if i < 0 or value > ends[i]:
            return False

        start, end = starts[i], ends[i]
        pieces: list[Interval] = []
        if start < value:
            pieces.append((start, value - 1))
        if value < end:
            pieces.append((value + 1, end))
        starts[i:i + 1] = [piece[0] for piece in pieces]
        ends[i:i + 1] = [piece[1] for piece in pieces]
        return True


class WriteHeavyIntervals:
    """Variant 3: expected O(1) add, and O(k log k) query.

    Only the two endpoints of each interval need correct map entries. The set
    of seen values is needed to notice a repeat inside an interval, so this
    version uses O(n) memory for n different values.
    """

    def __init__(self) -> None:
        self._seen: set[int] = set()
        self._end_of: dict[int, int] = {}    # start of an interval -> its end
        self._start_of: dict[int, int] = {}  # end of an interval -> its start

    def add_num(self, value: int) -> None:
        _check_value(value)
        if value in self._seen:
            return
        self._seen.add(value)
        # pop removes a neighbour's endpoint, which is now an inner value.
        start = self._start_of.pop(value - 1, value)
        end = self._end_of.pop(value + 1, value)
        self._end_of[start] = end
        self._start_of[end] = start

    def get_intervals(self) -> list[Interval]:
        return sorted(self._end_of.items())


class BoundedIntervals:
    """Variant 4: values lie in 0..max_value. O(1) add, O(max_value + 1) query."""

    def __init__(self, max_value: int) -> None:
        _check_value(max_value)
        self._present = bytearray(max_value + 1)

    def add_num(self, value: int) -> None:
        _check_value(value)
        if value >= len(self._present):
            raise ValueError(f"{value} is above the limit {len(self._present) - 1}")
        self._present[value] = 1

    def get_intervals(self) -> list[Interval]:
        result: list[Interval] = []
        start = self._present.find(1)
        while start != -1:
            # The interval stops just before the next absent value.
            stop = self._present.find(0, start)
            if stop == -1:
                stop = len(self._present)
            result.append((start, stop - 1))
            start = self._present.find(1, stop)
        return result


def _check_summary(summary: list[Interval]) -> None:
    """Require the exact form that get_intervals returns."""
    if not isinstance(summary, (list, tuple)):
        raise ValueError("a summary must be a list of pairs")
    previous_end = -2  # Lets the first interval start at 0.
    for item in summary:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ValueError(f"not a pair: {item!r}")
        start, end = item
        _check_value(start)
        _check_value(end)
        if start > end or start < previous_end + 2:
            raise ValueError(f"interval {item!r} breaks the sorted disjoint form")
        previous_end = end


def merge_summaries(a: list[Interval], b: list[Interval]) -> list[Interval]:
    """Variant 5: the summary of the union of two streams, in O(len(a) + len(b))."""
    _check_summary(a)
    _check_summary(b)
    result: list[Interval] = []
    i = j = 0
    while i < len(a) or j < len(b):
        # Take the interval with the smaller start.
        if j == len(b) or (i < len(a) and a[i][0] <= b[j][0]):
            start, end = a[i]
            i += 1
        else:
            start, end = b[j]
            j += 1
        if result and start <= result[-1][1] + 1:
            result[-1] = (result[-1][0], max(result[-1][1], end))
        else:
            result.append((start, end))
    return result
