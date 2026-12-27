"""Range scans over a key-value store that is read one page at a time.

A record is a (key, value) pair. The value None marks a deleted key.
"""

import heapq
from typing import List, Optional, Protocol, Sequence, Tuple

Entry = Tuple[str, str]
Record = Tuple[str, Optional[str]]


class PagedStore(Protocol):
    """The read calls that a store offers. The store is given and is correct."""

    def read_page(self, key: Optional[str], inclusive: bool, limit: int) -> List[Record]:
        """Return 1 to limit records in ascending key order, starting after key.

        The record at key itself is included when inclusive is true. A key of
        None means the smallest key. An empty list means that nothing is left.
        A page shorter than limit does not mean that nothing is left.
        """
        ...

    def read_page_desc(self, key: Optional[str], inclusive: bool, limit: int) -> List[Record]:
        """Return the same as read_page, but going down in descending key order.

        A key of None means the largest key.
        """
        ...


class _PagedScan:
    """Shared scan loop. A subclass picks the direction and the stop test."""

    _keep_deleted = False

    def __init__(
        self,
        store: PagedStore,
        start: Optional[str],
        end: Optional[str],
        page_size: int,
    ) -> None:
        if isinstance(page_size, bool) or not isinstance(page_size, int) or page_size < 1:
            raise ValueError("page_size must be a positive integer")
        self._store = store
        self._start = start
        self._end = end
        self._page_size = page_size
        self._page: List[Record] = []
        self._pos = 0  # next unread index in the current page
        self._resume_key: Optional[str] = None
        self._resume_inclusive = True
        self._pending: Optional[Record] = None  # found, but not handed out yet
        # An empty range needs no read at all. "" is a real bound, so test for None.
        self._done = start is not None and end is not None and start >= end

    def _read(self) -> List[Record]:
        raise NotImplementedError

    def _past_range(self, key: str) -> bool:
        raise NotImplementedError

    def _load_page(self) -> None:
        # Nothing changes if this read raises, so the caller can simply retry.
        page = self._read()
        if not page:
            self._done = True
            return
        self._page = page
        self._pos = 0
        # Resume strictly after the last RAW record, deleted or not.
        self._resume_key = page[-1][0]
        self._resume_inclusive = False

    def has_next(self) -> bool:
        """Return True if another entry is left. Repeated calls change nothing."""
        while self._pending is None and not self._done:
            if self._pos == len(self._page):
                self._load_page()
                continue
            key, value = self._page[self._pos]
            if self._past_range(key):
                self._done = True
                continue
            self._pos += 1
            if value is not None or self._keep_deleted:
                self._pending = (key, value)
        return self._pending is not None

    def __iter__(self):
        """Return this iterator."""
        return self

    def __next__(self):
        """Return the next (key, value) pair, or raise StopIteration at the end.

        After the end, every later call raises StopIteration too.
        """
        if not self.has_next():
            raise StopIteration
        entry, self._pending = self._pending, None
        return entry


class _AscendingScan(_PagedScan):
    """Scan upward from start and stop at end."""

    def __init__(
        self,
        store: PagedStore,
        start: Optional[str],
        end: Optional[str],
        page_size: int,
    ) -> None:
        super().__init__(store, start, end, page_size)
        self._resume_key = start
        self._resume_inclusive = True  # start belongs to the range

    def _read(self) -> List[Record]:
        return self._store.read_page(self._resume_key, self._resume_inclusive, self._page_size)

    def _past_range(self, key: str) -> bool:
        return self._end is not None and key >= self._end


class _DescendingScan(_PagedScan):
    """Scan downward from end and stop below start."""

    def __init__(
        self,
        store: PagedStore,
        start: Optional[str],
        end: Optional[str],
        page_size: int,
    ) -> None:
        super().__init__(store, start, end, page_size)
        self._resume_key = end
        self._resume_inclusive = False  # end does not belong to the range

    def _read(self) -> List[Record]:
        return self._store.read_page_desc(
            self._resume_key, self._resume_inclusive, self._page_size
        )

    def _past_range(self, key: str) -> bool:
        return self._start is not None and key < self._start


class _RawScan(_AscendingScan):
    """An ascending scan that also hands out deleted records."""

    _keep_deleted = True


class ScanIterator:
    """Iterate over live entries with start <= key < end in ascending key order.

    A bound of None means that side is open. Raise ValueError when page_size
    is not a positive integer.
    """

    def __init__(
        self,
        store: PagedStore,
        start: Optional[str] = None,
        end: Optional[str] = None,
        page_size: int = 100,
    ) -> None:
        self._scan = _AscendingScan(store, start, end, page_size)

    def has_next(self) -> bool:
        """Return True if another entry is left. Repeated calls change nothing."""
        return self._scan.has_next()

    def __iter__(self):
        """Return this iterator."""
        return self

    def __next__(self) -> Entry:
        """Return the next (key, value) pair, or raise StopIteration at the end.

        After the end, every later call raises StopIteration too.
        """
        return next(self._scan)


class DescendingScanIterator:
    """Iterate over live entries with start <= key < end in descending key order.

    A bound of None means that side is open. Raise ValueError when page_size
    is not a positive integer.
    """

    def __init__(
        self,
        store: PagedStore,
        start: Optional[str] = None,
        end: Optional[str] = None,
        page_size: int = 100,
    ) -> None:
        self._scan = _DescendingScan(store, start, end, page_size)

    def has_next(self) -> bool:
        """Return True if another entry is left. Repeated calls change nothing."""
        return self._scan.has_next()

    def __iter__(self):
        """Return this iterator."""
        return self

    def __next__(self) -> Entry:
        """Return the next (key, value) pair, or raise StopIteration at the end.

        After the end, every later call raises StopIteration too.
        """
        return next(self._scan)


class LayeredScanIterator:
    """Iterate over one ascending view of several stores, listed newest first.

    For each key, the newest store that holds a record for it decides the
    result, and a deleted record hides the key. The range is
    start <= key < end, and a bound of None means that side is open. Raise
    ValueError when page_size is not a positive integer.
    """

    def __init__(
        self,
        stores: Sequence[PagedStore],
        start: Optional[str] = None,
        end: Optional[str] = None,
        page_size: int = 100,
    ) -> None:
        if isinstance(page_size, bool) or not isinstance(page_size, int) or page_size < 1:
            raise ValueError("page_size must be a positive integer")
        # Deleted records must reach the merge, because they hide older values.
        self._scans = [_RawScan(s, start, end, page_size) for s in stores]
        self._heap: List[Tuple[str, int, Optional[str]]] = []
        self._refill = list(range(len(stores)))  # scans with no record in the heap
        self._last_key: Optional[str] = None
        self._pending: Optional[Entry] = None

    def has_next(self) -> bool:
        """Return True if another entry is left. Repeated calls change nothing."""
        while self._pending is None:
            while self._refill:
                index = self._refill[-1]
                if self._scans[index].has_next():  # may raise, and a retry is safe
                    key, value = next(self._scans[index])
                    heapq.heappush(self._heap, (key, index, value))
                self._refill.pop()
            if not self._heap:
                return False
            # Ties on key come out by index, so the newest store comes first.
            key, index, value = heapq.heappop(self._heap)
            self._refill.append(index)
            if key != self._last_key:
                self._last_key = key
                if value is not None:
                    self._pending = (key, value)
        return True

    def __iter__(self):
        """Return this iterator."""
        return self

    def __next__(self) -> Entry:
        """Return the next (key, value) pair, or raise StopIteration at the end.

        After the end, every later call raises StopIteration too.
        """
        if not self.has_next():
            raise StopIteration
        entry, self._pending = self._pending, None
        return entry
