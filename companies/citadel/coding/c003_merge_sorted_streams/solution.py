"""c003: Merge k sorted streams, with class design and price feed versions.

The first part models the C++ class design in Python. The real C++ is in
merged_stream.hpp. The second part holds the two timestamped versions.
"""
from __future__ import annotations

import heapq
from abc import ABC, abstractmethod
from typing import Any, Callable, Iterable, Iterator, Sequence

Event = tuple[int, int]  # (timestamp, value) or (timestamp, price change)


# ---------------------------------------------------------------- Framing A

class Stream(ABC):
    """A forward-only source of values in ascending order."""

    @abstractmethod
    def has_next(self) -> bool:
        """Return True when at least one value is left."""

    @abstractmethod
    def peek(self) -> Any:
        """Return the next value without consuming it, or raise IndexError when none is left."""

    @abstractmethod
    def next(self) -> Any:
        """Return the next value and consume it, or raise IndexError when none is left."""

    def __iter__(self) -> Iterator[Any]:
        while self.has_next():
            yield self.next()


class ListStream(Stream):
    """A stream over one array. The array is shared with the caller and is not copied."""

    def __init__(self, values: Sequence[Any]) -> None:
        self._values = values
        self._position = 0

    def has_next(self) -> bool:
        """Return True when at least one value is left."""
        return self._position < len(self._values)

    def peek(self) -> Any:
        """Return the next value without consuming it, or raise IndexError when none is left."""
        if not self.has_next():
            raise IndexError("the stream is exhausted")
        return self._values[self._position]

    def next(self) -> Any:
        """Return the next value and consume it, or raise IndexError when none is left."""
        value = self.peek()
        self._position += 1
        return value


class MergedStream(Stream):
    """A container that wraps k ascending streams and is itself one ascending stream."""

    def __init__(self, streams: Iterable[Stream]) -> None:
        self._streams = list(streams)
        # Two slots that share one object would advance each other's head.
        if len({id(stream) for stream in self._streams}) != len(self._streams):
            raise ValueError("the same stream object was passed twice")
        # One (head value, stream index) entry for each stream that is not empty.
        self._heads = [(stream.peek(), index)
                       for index, stream in enumerate(self._streams) if stream.has_next()]
        heapq.heapify(self._heads)

    def has_next(self) -> bool:
        """Return True when at least one value is left in any input."""
        return bool(self._heads)

    def peek(self) -> Any:
        """Return the smallest remaining value without consuming it, or raise IndexError."""
        if not self._heads:
            raise IndexError("every stream is exhausted")
        return self._heads[0][0]

    def next(self) -> Any:
        """Return the smallest remaining value and consume it, or raise IndexError."""
        self.peek()  # raises IndexError when nothing is left
        _, index = self._heads[0]
        stream = self._streams[index]
        value = stream.next()  # this call is the only place that advances the source
        if stream.has_next():
            following = stream.peek()
            if following < value:
                raise ValueError(f"stream {index} is not in ascending order")
            heapq.heapreplace(self._heads, (following, index))
        else:
            heapq.heappop(self._heads)
        return value


def merge_sorted(lists: Iterable[Sequence[Any]]) -> list[Any]:
    """Return every value of every input list as one ascending list."""
    return list(MergedStream(ListStream(values) for values in lists))


# ---------------------------------------------------------- Timestamped feeds

def _events_in_order(feeds: Iterable[Iterable[Event]]) -> Iterator[Event]:
    """Yield events by (timestamp, feed index, position in the feed)."""
    iterators = [iter(feed) for feed in feeds]
    # Each feed has at most one entry, so the feed index settles every tie and
    # the third field is never compared.
    heads: list[tuple[int, int, int]] = []
    for index, iterator in enumerate(iterators):
        first = next(iterator, None)
        if first is not None:
            timestamp, value = first
            heads.append((timestamp, index, value))
    heapq.heapify(heads)

    while heads:
        timestamp, index, value = heads[0]
        yield timestamp, value
        following = next(iterators[index], None)
        if following is None:
            heapq.heappop(heads)
            continue
        next_timestamp, next_value = following
        if next_timestamp < timestamp:
            raise ValueError(f"feed {index} is not in ascending timestamp order")
        # The successor goes in before the next choice, so a low feed keeps its
        # priority when it has several events at one timestamp.
        heapq.heapreplace(heads, (next_timestamp, index, next_value))


def merge_by_timestamp(feeds: Iterable[Iterable[Event]],
                       combine: Callable[[list[int]], Any] = sum) -> list[tuple[int, Any]]:
    """Return one (timestamp, combined value) pair for each timestamp that occurs, ascending."""
    merged: list[tuple[int, Any]] = []
    group: list[int] = []
    current = 0
    for timestamp, value in _events_in_order(feeds):
        if group and timestamp != current:
            merged.append((current, combine(group)))
            group = []
        current = timestamp
        group.append(value)
    if group:
        merged.append((current, combine(group)))
    return merged


def absolute_prices(feeds: Iterable[Iterable[Event]]) -> list[int]:
    """Return the absolute price after each event, with one output for each event."""
    price = 0
    prices: list[int] = []
    for _, change in _events_in_order(feeds):
        price += change
        prices.append(price)
    return prices
