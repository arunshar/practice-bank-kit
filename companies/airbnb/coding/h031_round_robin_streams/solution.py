"""Reference solution for h031: round-robin iterator over several streams."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque
from typing import Callable, Generic, Iterable, Optional, Sequence, TypeVar

T = TypeVar("T")


class Stream(ABC, Generic[T]):
    """The given base class. Do not change its method names or signatures."""

    @abstractmethod
    def has_next(self) -> bool:
        """Return True while at least one element is left."""
        raise NotImplementedError

    @abstractmethod
    def next(self) -> T:
        """Return the next element, or raise StopIteration when none is left."""
        raise NotImplementedError


def _checked(streams: Iterable[Stream[T]]) -> list[Stream[T]]:
    result = list(streams)  # A copy, so the caller's list is never touched.
    for stream in result:
        if not isinstance(stream, Stream):
            raise TypeError("every item of streams must be a Stream")
    return result


class RoundRobinIterator(Stream[T]):
    """Return one element from each stream in turn and skip finished streams."""

    def __init__(self, streams: Iterable[Stream[T]]) -> None:
        # The streams not yet known to be finished. The front one has the turn.
        self._ring: deque[Stream[T]] = deque(_checked(streams))

    def has_next(self) -> bool:
        """Return True while at least one stream has an element left."""
        # Drop finished streams from the front. Each one is dropped only once.
        while self._ring and not self._ring[0].has_next():
            self._ring.popleft()
        return bool(self._ring)

    def next(self) -> T:
        """Return the next element in turn order, or raise StopIteration when none is left."""
        if not self.has_next():  # This also moves a live stream to the front.
            raise StopIteration
        # Read before rotating. If the read fails, the turn is not lost.
        value = self._ring[0].next()
        self._ring.rotate(-1)
        return value


class IteratorStream(Stream[T]):
    """A Stream over the elements of any Python iterable."""

    def __init__(self, source: Iterable[T]) -> None:
        self._source = iter(source)
        # Holds zero or one element. A list, so that None is a valid element.
        self._ahead: list[T] = []
        self._finished = False

    def has_next(self) -> bool:
        """Return True while at least one element is left. No element is lost."""
        if not self._ahead and not self._finished:
            try:
                self._ahead.append(next(self._source))
            except StopIteration:
                self._finished = True
        return bool(self._ahead)

    def next(self) -> T:
        """Return the next element, or raise StopIteration when none is left."""
        if not self.has_next():
            raise StopIteration
        return self._ahead.pop()


class SentinelStream(Stream[T]):
    """A Stream over the results of read(), which returns sentinel at the end."""

    def __init__(self, read: Callable[[], T], sentinel: Optional[T]) -> None:
        # The two-argument form of iter() calls read() until it returns the
        # sentinel, and it never calls read() again after that.
        self._results: IteratorStream[T] = IteratorStream(iter(read, sentinel))

    def has_next(self) -> bool:
        """Return True while at least one element is left."""
        return self._results.has_next()

    def next(self) -> T:
        """Return the next element, or raise StopIteration when none is left."""
        return self._results.next()


class WeightedRoundRobinIterator(Stream[T]):
    """Return up to weights[i] elements in a row from stream i on each of its turns."""

    def __init__(self, streams: Iterable[Stream[T]], weights: Sequence[int]) -> None:
        checked = _checked(streams)
        if len(weights) != len(checked):
            raise ValueError("there must be one weight per stream")
        for weight in weights:
            # bool is a subclass of int, so True would otherwise pass as 1.
            if isinstance(weight, bool) or not isinstance(weight, int) or weight < 1:
                raise ValueError("a weight must be an integer of at least 1")
        self._ring: deque[tuple[Stream[T], int]] = deque(zip(checked, weights))
        self._taken = 0  # Elements that the front stream gave in this turn.

    def has_next(self) -> bool:
        """Return True while at least one stream has an element left."""
        while self._ring and not self._ring[0][0].has_next():
            self._ring.popleft()
            self._taken = 0  # The new front stream starts a fresh turn.
        return bool(self._ring)

    def next(self) -> T:
        """Return the next element in turn order, or raise StopIteration when none is left."""
        if not self.has_next():
            raise StopIteration
        stream, weight = self._ring[0]
        value = stream.next()
        self._taken += 1
        if self._taken == weight:
            self._ring.rotate(-1)
            self._taken = 0
        return value
