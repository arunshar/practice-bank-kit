"""Find the time intervals during which a condition on on/off signals holds.

SignalHistory stores one signal, a condition function judges a pair of values, and
SignalConditionQuery walks two histories together to build the maximal intervals.
"""

from __future__ import annotations

import heapq
from bisect import bisect_left, bisect_right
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
        """Store the (timestamp, value) events, given in strictly increasing time order."""
        self._times: List[int] = []
        self._values: List[int] = []
        for timestamp, value in events:
            self.add_event(timestamp, value)

    def add_event(self, timestamp: int, value: int) -> None:
        """Append one event. Raise ValueError if it is malformed or out of order."""
        _check_time(timestamp)
        if type(value) is not int or value not in (0, 1):
            raise ValueError(f"value must be 0 or 1, got {value!r}")
        if self._times and timestamp <= self._times[-1]:
            raise ValueError(f"time {timestamp} does not come after {self._times[-1]}")
        self._times.append(timestamp)
        self._values.append(value)

    def value_at(self, timestamp: int) -> int:
        """Return the signal's value at the given time, in O(log n)."""
        _check_time(timestamp)
        index = bisect_left(self._times, timestamp)
        if index == 0:
            return 0
        return self._values[index - 1]

    def events_after(self, timestamp: int) -> Iterator[Event]:
        """Return an iterator over the events strictly later than the given time."""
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
        """Keep the two signals and the condition, called as condition(a_value, b_value)."""
        self._signal_a = signal_a
        self._signal_b = signal_b
        self._condition = condition

    def intervals(self, start: int, end: int) -> List[Interval]:
        """Return the maximal intervals [l, r) inside [start, end) where the condition holds.

        The two sorted event streams are merged with two pointers, so a query takes
        O(log n + log m + e) time for e events inside the range.
        """
        _check_range(start, end)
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
            holds = self._condition(a, b)
            if holds and opened_at is None:
                opened_at = now
            elif not holds and opened_at is not None:
                result.append((opened_at, now))
                opened_at = None

            time_a = next_a[0] if next_a is not None else end
            time_b = next_b[0] if next_b is not None else end
            now = min(time_a, time_b)
            if now >= end:
                break
            if time_a <= time_b:
                a = next_a[1]
                next_a = next(events_a, None)
            else:
                b = next_b[1]
                next_b = next(events_b, None)

        if opened_at is not None:
            result.append((opened_at, end))
        return result


def solve_text(text: str) -> str:
    """Return the output text for the input text, using the both-on condition.

    The output is the interval count and then one "l r" line per interval.
    Raise ValueError for malformed input.
    """
    tokens = text.split()
    for token in tokens:
        if not (token.isascii() and token.isdigit()):
            raise ValueError(f"not a non-negative integer: {token!r}")
    numbers = [int(token) for token in tokens]
    if len(numbers) < 2:
        raise ValueError("the input must begin with n and m")
    n, m = numbers[0], numbers[1]
    if len(numbers) != 2 * (n + m) + 4:
        raise ValueError("the number of tokens does not match n and m")

    pairs = list(zip(numbers[2::2], numbers[3::2]))
    signal_a = SignalHistory(pairs[:n])
    signal_b = SignalHistory(pairs[n : n + m])
    start, end = pairs[-1]
    found = SignalConditionQuery(signal_a, signal_b).intervals(start, end)
    return "\n".join([str(len(found))] + [f"{left} {right}" for left, right in found])


def intervals_for_signals(
    signals: Sequence[SignalHistory],
    condition: Callable[[Tuple[int, ...]], bool],
    start: int,
    end: int,
) -> List[Interval]:
    """Return the maximal intervals [l, r) inside [start, end) where the condition holds.

    The condition receives one tuple with the current value of every signal, in order.
    The sorted event streams are merged with a heap, in O(E log k) for E events.
    """
    _check_range(start, end)
    if not signals:
        raise ValueError("at least one signal is needed")

    def tagged(index: int) -> Iterator[Tuple[int, int, int]]:
        for timestamp, value in signals[index].events_after(start):
            yield timestamp, index, value

    values = [signal.value_at(start) for signal in signals]
    merged = heapq.merge(*(tagged(index) for index in range(len(signals))))
    upcoming = next(merged, None)

    result: List[Interval] = []
    opened_at: Optional[int] = None
    now = start
    while now < end:
        holds = condition(values)
        if holds and opened_at is None:
            opened_at = now
        elif not holds and opened_at is not None:
            result.append((opened_at, now))
            opened_at = None
        now = end if upcoming is None else min(end, upcoming[0])
        while upcoming is not None and upcoming[0] == now:
            _, index, value = upcoming
            values[index] = value
            upcoming = next(merged, None)

    if opened_at is not None:
        result.append((opened_at, end))
    return result


def keep_long_intervals(intervals: Iterable[Interval], min_length: int) -> List[Interval]:
    """Return the intervals whose length is at least min_length, in their given order."""
    _check_time(min_length)
    return [(left, right) for left, right in intervals if right - left >= min_length]
