"""Merge k sorted streams.

Provides a small stream class hierarchy whose container, MergedStream, merges any
number of ascending streams lazily, plus two functions for timestamped feeds.
All merges use a min-heap with one entry per input, so they run in
O(k + N log k) time with O(k) extra space besides the output.
"""
from __future__ import annotations

import heapq
import itertools
from abc import ABC, abstractmethod
from typing import Any, Callable, Iterable, Iterator, Sequence

Event = tuple[int, int]  # (timestamp, value) or (timestamp, price change)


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
    """A container that presents k ascending streams as one ascending stream."""

    def __init__(self, streams: Iterable[Stream]) -> None:
        self._streams: list[Stream] = []
        for stream in streams:
            if stream in self._streams:
                raise ValueError("the same stream object was passed twice")
            self._streams.append(stream)

        self._heap: list[tuple[Any, int]] = [
            (stream.peek(), index)
            for index, stream in enumerate(self._streams)
            if stream.has_next()
        ]
        heapq.heapify(self._heap)

    def has_next(self) -> bool:
        """Return True when at least one value is left in any input."""
        return bool(self._heap)

    def peek(self) -> Any:
        """Return the smallest remaining value without consuming it, or raise IndexError."""
        if not self._heap:
            raise IndexError("every stream is exhausted")
        return self._heap[0][0]

    def next(self) -> Any:
        """Return the smallest remaining value and consume it, or raise IndexError."""
        if not self._heap:
            raise IndexError("every stream is exhausted")
        index = self._heap[0][1]
        stream = self._streams[index]
        value = stream.next()
        if not stream.has_next():
            heapq.heappop(self._heap)
            return value
        successor = stream.peek()
        if successor < value:
            raise ValueError(f"stream {index} is not in ascending order")
        heapq.heapreplace(self._heap, (successor, index))
        return value


def merge_sorted(lists: Iterable[Sequence[Any]]) -> list[Any]:
    """Return every value of every input list as one ascending list."""
    return list(MergedStream(ListStream(values) for values in lists))


def merge_by_timestamp(feeds: Iterable[Iterable[Event]],
                       combine: Callable[[list[int]], Any] = sum) -> list[tuple[int, Any]]:
    """Return one (timestamp, combined value) pair per distinct timestamp, ascending.

    The values passed to `combine` are ordered by feed index, then by position.
    """
    iterators = [iter(feed) for feed in feeds]
    heap: list[tuple[int, int, int]] = []
    for index, iterator in enumerate(iterators):
        for timestamp, value in itertools.islice(iterator, 1):
            heap.append((timestamp, index, value))
    heapq.heapify(heap)

    merged: list[tuple[int, Any]] = []
    while heap:
        current = heap[0][0]
        group: list[int] = []
        contributors: list[int] = []
        while heap and heap[0][0] == current:
            _, index, value = heapq.heappop(heap)
            group.append(value)
            contributors.append(index)
        merged.append((current, combine(group)))

        for index in contributors:
            for timestamp, value in itertools.islice(iterators[index], 1):
                if timestamp < current:
                    raise ValueError(f"feed {index} is not in ascending timestamp order")
                heapq.heappush(heap, (timestamp, index, value))
    return merged


def absolute_prices(feeds: Iterable[Iterable[Event]]) -> list[int]:
    """Return the running price after each event, with one output per event.

    The price starts at 0. Events play in timestamp order, and a sequence number in
    the heap entry makes the order deterministic when timestamps are equal.
    """
    iterators = [iter(feed) for feed in feeds]
    sequence = itertools.count()
    heap: list[tuple[int, int, int, int]] = []
    for index, iterator in enumerate(iterators):
        for timestamp, change in itertools.islice(iterator, 1):
            heap.append((timestamp, next(sequence), index, change))
    heapq.heapify(heap)

    price = 0
    prices: list[int] = []
    while heap:
        current, _, index, change = heapq.heappop(heap)
        price += change
        prices.append(price)
        for timestamp, next_change in itertools.islice(iterators[index], 1):
            if timestamp < current:
                raise ValueError(f"feed {index} is not in ascending timestamp order")
            heapq.heappush(heap, (timestamp, next(sequence), index, next_change))
    return prices
