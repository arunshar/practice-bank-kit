"""Reference solution for a085: Top-K trending products in a time window."""
from __future__ import annotations

from bisect import bisect_left, bisect_right, insort
from collections import Counter, deque
from heapq import heappop, heappush, heapreplace
from typing import Iterable, Mapping, Optional


# --------------------------------------------------------------- input checks

def _check_int(name: str, number: int, smallest: int) -> None:
    """Reject anything that is not an int >= smallest. A bool is rejected too."""
    if isinstance(number, bool) or not isinstance(number, int) or number < smallest:
        raise ValueError(f"{name} must be an integer >= {smallest}, got {number!r}")


def _check_purchase(product_id: str, timestamp: int) -> None:
    if not isinstance(product_id, str) or not product_id:
        raise ValueError(f"product_id must be a non-empty string, got {product_id!r}")
    _check_int("timestamp", timestamp, 0)


def _check_query(k: int, window_seconds: int, now: Optional[int]) -> None:
    _check_int("k", k, 1)
    _check_int("window_seconds", window_seconds, 1)
    if now is not None:
        _check_int("now", now, 0)


# --------------------------------------------------- choosing the k best counts

class _Entry:
    """A (count, product) pair where "smaller" means "ranked worse"."""

    __slots__ = ("count", "product")

    def __init__(self, count: int, product: str) -> None:
        self.count = count
        self.product = product

    def __lt__(self, other: "_Entry") -> bool:
        if self.count != other.count:
            return self.count < other.count
        return self.product > other.product  # on a tie the larger ID is worse


def _select_top(counts: Mapping[str, int], k: int) -> list[str]:
    """Return up to k products, best first, with a min-heap of at most k entries."""
    heap: list[_Entry] = []  # the root is the worst product that we still keep
    for product, count in counts.items():
        entry = _Entry(count, product)
        if len(heap) < k:
            heappush(heap, entry)
        elif heap[0] < entry:
            heapreplace(heap, entry)
    worst_first = [heappop(heap).product for _ in range(len(heap))]
    return worst_first[::-1]


# ---------------------------------------------------------------- base problem

class TrendingProducts:
    """Record purchases in time order and report the best sellers of any recent window."""

    def __init__(self) -> None:
        # Parallel lists. The timestamps are sorted because purchases arrive in order.
        self._timestamps: list[int] = []
        self._products: list[str] = []

    def record_purchase(self, product_id: str, timestamp: int) -> None:
        """Store one purchase. Raise ValueError if it is earlier than the previous one."""
        _check_purchase(product_id, timestamp)
        if self._timestamps and timestamp < self._timestamps[-1]:
            raise ValueError("timestamps must not decrease")
        self._timestamps.append(timestamp)
        self._products.append(product_id)

    def get_top_k(self, k: int, window_seconds: int, now: Optional[int] = None) -> list[str]:
        """Return up to k product IDs with the most purchases in (now - window_seconds, now].

        The highest count comes first, and the smaller ID comes first on a tie.
        A missing now means the latest recorded timestamp.
        """
        _check_query(k, window_seconds, now)
        if not self._timestamps:
            return []
        if now is None:
            now = self._timestamps[-1]
        # bisect_right skips a purchase that is exactly window_seconds old
        # and includes a purchase that happens exactly at now.
        start = bisect_right(self._timestamps, now - window_seconds)
        end = bisect_right(self._timestamps, now)
        return _select_top(Counter(self._products[start:end]), k)


# ------------------------------------------- variant: bounded history, late data

class BoundedTrending:
    """Report best sellers for windows of at most max_window_seconds, with late purchases allowed."""

    def __init__(self, max_window_seconds: int) -> None:
        _check_int("max_window_seconds", max_window_seconds, 1)
        self._size = max_window_seconds
        # Slot t % size holds (t, counts of second t). A slot whose stored second
        # differs from the wanted one is stale and counts as empty.
        self._slots: list[Optional[tuple[int, Counter[str]]]] = [None] * max_window_seconds
        self._latest: Optional[int] = None

    def record_purchase(self, product_id: str, timestamp: int) -> bool:
        """Store one purchase and return True, or return False if it is too old to matter."""
        _check_purchase(product_id, timestamp)
        if self._latest is not None and timestamp <= self._latest - self._size:
            return False
        self._latest = timestamp if self._latest is None else max(self._latest, timestamp)
        index = timestamp % self._size
        slot = self._slots[index]
        if slot is None or slot[0] != timestamp:
            slot = (timestamp, Counter())  # reuse the slot of an expired second
            self._slots[index] = slot
        slot[1][product_id] += 1
        return True

    def get_top_k(self, k: int, window_seconds: int, now: Optional[int] = None) -> list[str]:
        """Return up to k product IDs with the most purchases in (now - window_seconds, now].

        The highest count comes first, and the smaller ID comes first on a tie.
        Raise ValueError if the window is above the limit or now is before the latest purchase.
        """
        _check_query(k, window_seconds, now)
        if window_seconds > self._size:
            raise ValueError(f"window_seconds must be at most {self._size}")
        if self._latest is None:
            return []
        if now is None:
            now = self._latest
        elif now < self._latest:
            raise ValueError("now must not be before the latest purchase")
        counts: Counter[str] = Counter()
        # No purchase is later than _latest, so the loop can stop there.
        for second in range(max(0, now - window_seconds + 1), self._latest + 1):
            slot = self._slots[second % self._size]
            if slot is not None and slot[0] == second:
                counts.update(slot[1])
        return _select_top(counts, k)


# -------------------------------------------------- follow-up: read-heavy traffic

class _LiveWindow:
    """One fixed window with its counts and an always-sorted ranking."""

    def __init__(self, seconds: int) -> None:
        self.seconds = seconds
        self.events: deque[tuple[int, str]] = deque()  # purchases inside the window
        self.counts: dict[str, int] = {}
        # Sorted list of (-count, product): best first, smaller ID first on a tie.
        # It stands in for a balanced tree or a skip list, which Python lacks.
        self.ranking: list[tuple[int, str]] = []

    def _change(self, product: str, delta: int) -> None:
        old = self.counts.get(product, 0)
        new = old + delta
        if old:
            del self.ranking[bisect_left(self.ranking, (-old, product))]
        if new:
            self.counts[product] = new
            insort(self.ranking, (-new, product))
        else:
            del self.counts[product]

    def expire(self, now: int) -> None:
        while self.events and self.events[0][0] <= now - self.seconds:
            _, product = self.events.popleft()
            self._change(product, -1)

    def add(self, product: str, timestamp: int) -> None:
        self.events.append((timestamp, product))
        self._change(product, +1)


class ReadHeavyTrending:
    """Report best sellers for a fixed set of window lengths, with cheap queries."""

    def __init__(self, windows: Iterable[int]) -> None:
        lengths = list(windows)
        if not lengths:
            raise ValueError("at least one window length is needed")
        for seconds in lengths:
            _check_int("window length", seconds, 1)
        self._windows = {seconds: _LiveWindow(seconds) for seconds in lengths}
        self._clock = 0

    def record_purchase(self, product_id: str, timestamp: int) -> None:
        """Store one purchase. Raise ValueError if it is before the current clock."""
        _check_purchase(product_id, timestamp)
        if timestamp < self._clock:
            raise ValueError("timestamp must not be before the current clock")
        self._clock = timestamp
        for window in self._windows.values():
            window.expire(timestamp)
            window.add(product_id, timestamp)

    def get_top_k(self, k: int, window_seconds: int, now: Optional[int] = None) -> list[str]:
        """Return up to k product IDs with the most purchases in (now - window_seconds, now].

        The highest count comes first, and the smaller ID comes first on a tie.
        A later now moves the clock forward, and a missing now means the clock. Raise ValueError if now is before the
        clock or if window_seconds is not one of the listed lengths.
        """
        _check_query(k, window_seconds, now)
        window = self._windows.get(window_seconds)
        if window is None:
            raise ValueError(f"window_seconds {window_seconds} was not listed")
        if now is not None:
            if now < self._clock:
                raise ValueError("now must not be before the current clock")
            self._clock = now
        window.expire(self._clock)
        return [product for _, product in window.ranking[:k]]
