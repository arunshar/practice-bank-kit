"""w007: time intervals where two signals meet a condition."""

from __future__ import annotations

import heapq
from bisect import bisect_right
from typing import Callable, Iterable, Iterator, List, Optional, Sequence, Tuple

Event = Tuple[int, int]
Interval = Tuple[int, int]
Condition = Callable[[int, int], bool]


def both_on(a: int, b: int) -> bool:
    """Return True when both values are 1."""
    return a == 1 and b == 1


def either_on(a: int, b: int) -> bool:
    """Return True when at least one of the two values is 1."""
    return a == 1 or b == 1


def _check_time(timestamp: int) -> None:
    # type() is used because bool is a subclass of int.
    if type(timestamp) is not int or timestamp < 0:
        raise ValueError(f"time must be a non-negative integer, got {timestamp!r}")


def _check_range(start: int, end: int) -> None:
    _check_time(start)
    _check_time(end)
    if start > end:
        raise ValueError(f"start {start} is after end {end}")


class SignalHistory:
    """The recorded events of one on/off signal, which is 0 before its first event."""

    def __init__(self, events: Iterable[Event] = ()) -> None:
        """Store the (timestamp, value) events, which must be in strictly increasing time order."""
        self._times: List[int] = []
        self._values: List[int] = []
        for timestamp, value in events:
            self.add_event(timestamp, value)

    def add_event(self, timestamp: int, value: int) -> None:
        """Record one event later than all earlier ones.

        Raise ValueError for a negative or non-integer time, a time that does not
        increase, or a value other than the integers 0 and 1.
        """
        _check_time(timestamp)
        if type(value) is not int or value not in (0, 1):
            raise ValueError(f"value must be 0 or 1, got {value!r}")
        if self._times and timestamp <= self._times[-1]:
            raise ValueError(f"time {timestamp} does not come after {self._times[-1]}")
        self._times.append(timestamp)
        self._values.append(value)

    def value_at(self, timestamp: int) -> int:
        """Return the signal's value at the given time. An event counts at its own time."""
        _check_time(timestamp)
        # bisect_right counts the events with time <= timestamp.
        count = bisect_right(self._times, timestamp)
        # Without this check, index -1 would silently read the last event.
        return self._values[count - 1] if count > 0 else 0

    def events_after(self, timestamp: int) -> Iterator[Event]:
        """Return an iterator over the events strictly later than the given time, in time order."""
        _check_time(timestamp)
        first = bisect_right(self._times, timestamp)
        return ((self._times[i], self._values[i]) for i in range(first, len(self._times)))


class SignalConditionQuery:
    """Answers when a condition on the values of two signals holds."""

    def __init__(
        self,
        signal_a: SignalHistory,
        signal_b: SignalHistory,
        condition: Condition = both_on,
    ) -> None:
        """Keep the two signals and the condition, which is called as condition(a_value, b_value)."""
        self._signal_a = signal_a
        self._signal_b = signal_b
        self._condition = condition

    def intervals(self, start: int, end: int) -> List[Interval]:
        """Return the maximal intervals [l, r) inside [start, end) where the condition holds.

        The intervals are (l, r) tuples in increasing order, and none is empty.
        Raise ValueError for a negative or non-integer bound or when start > end.
        """
        _check_range(start, end)
        # The state at `start` already includes any event exactly at `start`.
        a = self._signal_a.value_at(start)
        b = self._signal_b.value_at(start)
        events_a = self._signal_a.events_after(start)
        events_b = self._signal_b.events_after(start)
        next_a = next(events_a, None)
        next_b = next(events_b, None)

        result: List[Interval] = []
        opened_at: Optional[int] = None
        now = start
        while now < end:
            # Invariant: a and b are the values on [now, following).
            holds = self._condition(a, b)
            if holds and opened_at is None:
                opened_at = now
            elif not holds and opened_at is not None:
                result.append((opened_at, now))
                opened_at = None

            following = end
            if next_a is not None:
                following = min(following, next_a[0])
            if next_b is not None:
                following = min(following, next_b[0])

            # Two separate ifs, so events at the same time take effect together.
            if next_a is not None and next_a[0] == following:
                a = next_a[1]
                next_a = next(events_a, None)
            if next_b is not None and next_b[0] == following:
                b = next_b[1]
                next_b = next(events_b, None)
            now = following

        if opened_at is not None:
            result.append((opened_at, end))
        return result


def solve_text(text: str) -> str:
    """Return the output text for the input text, using the both-on condition.

    The output is the interval count and then one "l r" line per interval, joined by
    newlines with no newline at the end. Raise ValueError for malformed input.
    """
    numbers: List[int] = []
    for token in text.split():
        # int() alone would accept "1_0", "+1" and non-ASCII digits.
        if not (token.isascii() and token.isdigit()):
            raise ValueError(f"not a non-negative integer: {token!r}")
        numbers.append(int(token))
    if len(numbers) < 2:
        raise ValueError("the input must begin with n and m")
    n, m = numbers[0], numbers[1]
    if len(numbers) != 2 + 2 * (n + m) + 2:
        raise ValueError("the number of tokens does not match n and m")

    pairs = list(zip(numbers[2::2], numbers[3::2]))
    query = SignalConditionQuery(SignalHistory(pairs[:n]), SignalHistory(pairs[n : n + m]))
    found = query.intervals(*pairs[-1])
    return "\n".join([str(len(found))] + [f"{left} {right}" for left, right in found])


def intervals_for_signals(
    signals: Sequence[SignalHistory],
    condition: Callable[[Tuple[int, ...]], bool],
    start: int,
    end: int,
) -> List[Interval]:
    """Return the maximal intervals [l, r) inside [start, end) where the condition holds.

    The condition receives one tuple with the current value of every signal, in order.
    Raise ValueError for an empty list of signals or a bad range.
    """
    _check_range(start, end)
    if not signals:
        raise ValueError("at least one signal is needed")
    if start == end:
        return []

    def tagged(index: int) -> Iterator[Tuple[int, int, int]]:
        for timestamp, value in signals[index].events_after(start):
            yield timestamp, index, value

    values = [signal.value_at(start) for signal in signals]
    merged = heapq.merge(*(tagged(index) for index in range(len(signals))))
    result: List[Interval] = []
    opened_at: Optional[int] = None
    now = start
    upcoming = next(merged, None)
    while now < end:
        holds = condition(tuple(values))
        if holds and opened_at is None:
            opened_at = now
        elif not holds and opened_at is not None:
            result.append((opened_at, now))
            opened_at = None
        now = end if upcoming is None else min(end, upcoming[0])
        # Apply every event at this time before the condition is checked again.
        while upcoming is not None and upcoming[0] == now:
            values[upcoming[1]] = upcoming[2]
            upcoming = next(merged, None)
    if opened_at is not None:
        result.append((opened_at, end))
    return result


def keep_long_intervals(intervals: Iterable[Interval], min_length: int) -> List[Interval]:
    """Return the intervals whose length is at least min_length, in their given order.

    Raise ValueError for a negative or non-integer min_length.
    """
    _check_time(min_length)
    return [(left, right) for left, right in intervals if right - left >= min_length]
