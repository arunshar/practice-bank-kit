"""Reference solution for a056: one chronological iterator over several event streams."""

from __future__ import annotations

from collections import deque
from heapq import heapify, heappop, heappush, heapreplace
from typing import Any, Iterable, Iterator, Optional

Event = tuple[int, Any]  # (timestamp, payload)

_END = object()  # Marks an exhausted source. No real event can be this object.


def _is_int(value: object) -> bool:
    # bool is a subclass of int, so True would otherwise pass as 1.
    return isinstance(value, int) and not isinstance(value, bool)


def _timestamp_of(event: object) -> int:
    if not isinstance(event, tuple) or len(event) != 2 or not _is_int(event[0]):
        raise ValueError("an event must be a tuple (integer timestamp, payload)")
    return event[0]


class EventStreamIterator:
    """Iterate over the events of all streams in timestamp order.

    Equal timestamps are ordered by the position of the stream in `streams`,
    and then by the order inside the stream.
    """

    def __init__(self, streams: Iterable[Iterable[Event]]) -> None:
        # An exhausted source is replaced by None, so it can be freed.
        self._sources: list[Optional[Iterator[Event]]] = [iter(s) for s in streams]
        # The last timestamp read from each source, for the order check.
        self._last: list[Optional[int]] = [None] * len(self._sources)
        # One entry (timestamp, stream index, event) per stream with a known
        # head. The index is unique in the heap, so events are never compared.
        self._heap: list[tuple[int, int, Event]] = []
        self._started = False
        # The stream whose head was just returned and has no replacement yet.
        self._to_refill: Optional[int] = None
        self._failure: Optional[BaseException] = None

    def __iter__(self) -> "EventStreamIterator":
        """Return this object."""
        return self

    def __next__(self) -> Event:
        """Return the next event, or raise StopIteration when all streams are exhausted.

        Raise ValueError if an event is malformed or out of order in its stream.
        """
        if self._failure is not None:
            raise self._failure
        try:
            self._prepare_heap()
        except BaseException as error:  # Ctrl-C during a slow read counts too.
            # A generator that raised looks exhausted afterwards. Without this
            # record, the next call would silently skip the rest of the stream.
            self._failure = error
            raise
        if not self._heap:
            raise StopIteration
        _, index, event = heappop(self._heap)
        # The refill waits until the next call. A slow or failing read then
        # cannot delay or lose the event that is already known.
        self._to_refill = index
        return event

    def _prepare_heap(self) -> None:
        """Make sure that every stream that still has events has its head in the heap."""
        if not self._started:
            self._started = True
            for index in range(len(self._sources)):
                head = self._read(index)
                if head is not None:
                    self._heap.append(head)
            heapify(self._heap)  # Linear time, cheaper than k pushes.
        elif self._to_refill is not None:
            index, self._to_refill = self._to_refill, None
            head = self._read(index)
            if head is not None:
                heappush(self._heap, head)

    def _read(self, index: int) -> Optional[tuple[int, int, Event]]:
        """Read one event of a stream as a heap entry, or None at its end."""
        source = self._sources[index]
        assert source is not None  # An exhausted stream is never read again.
        event: Any = next(source, _END)
        if event is _END:
            self._sources[index] = None
            return None
        timestamp = _timestamp_of(event)
        previous = self._last[index]
        if previous is not None and timestamp < previous:
            raise ValueError(f"stream {index} is not sorted by timestamp")
        self._last[index] = timestamp
        return timestamp, index, event


class LiveEventMerger:
    """Order pushed events from several live streams, using promises about progress."""

    def __init__(self, stream_count: int) -> None:
        if not _is_int(stream_count) or stream_count < 1:
            raise ValueError("stream_count must be an integer that is 1 or larger")
        self._waiting: list[deque[Event]] = [deque() for _ in range(stream_count)]
        # No later event of stream i can be earlier than _promise[i].
        self._promise: list[float] = [float("-inf")] * stream_count
        self._closed = [False] * stream_count
        # One entry (frontier, stream index) per stream that may still produce
        # output. The frontier is the earliest timestamp that the stream can
        # still contribute. It never falls, so an old entry is only too small,
        # and pop_ready corrects it when it reaches the top.
        self._heap: list[tuple[float, int]] = [
            (float("-inf"), i) for i in range(stream_count)
        ]

    def push(self, stream: int, event: Event) -> None:
        """Add the next event of one stream.

        Raise ValueError if the stream number or the event is invalid, if the
        stream is closed, or if the event breaks an earlier promise.
        """
        self._check_open(stream)
        timestamp = _timestamp_of(event)
        if timestamp < self._promise[stream]:
            raise ValueError("the event is earlier than the stream's promise")
        self._waiting[stream].append(event)
        self._promise[stream] = timestamp

    def advance(self, stream: int, timestamp: int) -> None:
        """Record that no later event of this stream is earlier than `timestamp`.

        A value below the current promise has no effect. Raise ValueError if an
        argument is invalid or the stream is closed.
        """
        self._check_open(stream)
        if not _is_int(timestamp):
            raise ValueError("timestamp must be an integer")
        if timestamp > self._promise[stream]:
            self._promise[stream] = timestamp

    def close(self, stream: int) -> None:
        """Record that the stream sends no more events. A second call has no effect."""
        self._check_stream(stream)
        self._closed[stream] = True

    def pop_ready(self) -> list[Event]:
        """Remove and return, in final order, every event whose place is certain."""
        ready: list[Event] = []
        while self._heap:
            recorded, stream = self._heap[0]
            queue = self._waiting[stream]
            if queue:
                frontier: float = queue[0][0]
            elif self._closed[stream]:
                heappop(self._heap)  # This stream can add nothing more.
                continue
            else:
                frontier = self._promise[stream]
            if frontier != recorded:
                heapreplace(self._heap, (frontier, stream))
            elif queue:
                ready.append(queue.popleft())
            else:
                break  # A future event of this stream could come first.
        return ready

    def _check_stream(self, stream: int) -> None:
        # A negative number would silently index from the end of the lists.
        if not _is_int(stream) or not 0 <= stream < len(self._waiting):
            raise ValueError("unknown stream number")

    def _check_open(self, stream: int) -> None:
        self._check_stream(stream)
        if self._closed[stream]:
            raise ValueError("the stream is closed")
