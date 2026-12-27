"""K top selling books: running totals with the best sellers after each update."""

from __future__ import annotations

from bisect import bisect_left, insort
from collections import deque
from heapq import heapify, heappop, heappush

# A ranking key is (-total, title). Python's tuple order then puts the higher
# total first and breaks ties by the smaller title.
_Key = tuple[int, str]


def _check_positive(name: str, value: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1")


def _check_title(title: str) -> None:
    if not isinstance(title, str) or not title:
        raise ValueError("title must be a non-empty string")


def _remove_key(keys: list[_Key], key: _Key) -> bool:
    """Remove key from a sorted list. Return False when it is not there."""
    position = bisect_left(keys, key)
    if position < len(keys) and keys[position] == key:
        del keys[position]
        return True
    return False


class TopSellers:
    """Running sales totals that report the k best sellers after each sale."""

    def __init__(self, k: int) -> None:
        """Start with no sales. Raise ValueError unless k is an integer >= 1."""
        _check_positive("k", k)
        self._k = k
        self._totals: dict[str, int] = {}
        self._best: list[_Key] = []  # sorted keys of the current top k

    def record_sale(self, title: str, copies: int) -> list[str]:
        """Add copies to the title and return the top k titles, best first.

        Equal totals are ordered by title. Raise ValueError for an empty or
        non-string title, or when copies is not an integer >= 1.
        """
        _check_title(title)
        _check_positive("copies", copies)
        old = self._totals.get(title, 0)
        new = old + copies
        self._totals[title] = new

        # Totals only grow, so no other book can enter the list. The updated
        # book is the only candidate.
        _remove_key(self._best, (-old, title))
        key = (-new, title)
        if len(self._best) < self._k:
            insort(self._best, key)
        elif key < self._best[-1]:
            self._best.pop()
            insort(self._best, key)
        return [name for _, name in self._best]

    def total(self, title: str) -> int:
        """Return the copies sold so far for title, or 0 without sales.

        Raise ValueError for an empty or non-string title.
        """
        _check_title(title)
        return self._totals.get(title, 0)


class TopSellersWithReturns:
    """Variant 1: totals can also fall, because copies can be returned."""

    def __init__(self, k: int) -> None:
        """Start with no sales. Raise ValueError unless k is an integer >= 1."""
        _check_positive("k", k)
        self._k = k
        self._totals: dict[str, int] = {}  # only books with a total above 0
        self._best: list[_Key] = []  # sorted keys of the current top k
        # Heap with a key for every book outside the top k. It may also hold
        # outdated keys, which are skipped when they reach the front.
        self._others: list[_Key] = []

    def record_change(self, title: str, change: int) -> list[str]:
        """Add change to the title and return the top k titles, best first.

        A negative change is a return. A book with total 0 is not listed.
        Raise ValueError for a bad title, for a change that is 0 or not an
        integer, or when the total would become negative.
        """
        _check_title(title)
        if not isinstance(change, int) or isinstance(change, bool) or change == 0:
            raise ValueError("change must be a non-zero integer")
        if self.total(title) + change < 0:
            raise ValueError("cannot return more copies than were sold")
        self._apply(title, change)
        return self._titles()

    def total(self, title: str) -> int:
        """Return the current total for title, or 0 without sales.

        Raise ValueError for an empty or non-string title.
        """
        _check_title(title)
        return self._totals.get(title, 0)

    def _titles(self) -> list[str]:
        return [name for _, name in self._best]

    def _apply(self, title: str, change: int) -> None:
        old = self._totals.get(title, 0)
        new = old + change
        _remove_key(self._best, (-old, title))
        if new:
            self._totals[title] = new
            heappush(self._others, (-new, title))
        else:
            self._totals.pop(title, None)

        # Fill a free place, or let the best outsider replace the last member.
        # One change moves one book, so one step is enough.
        self._drop_outdated_front()
        if self._others:
            if len(self._best) < self._k:
                insort(self._best, heappop(self._others))
            elif self._others[0] < self._best[-1]:
                heappush(self._others, self._best.pop())
                insort(self._best, heappop(self._others))
        self._compact()

    def _is_best(self, key: _Key) -> bool:
        position = bisect_left(self._best, key)
        return position < len(self._best) and self._best[position] == key

    def _drop_outdated_front(self) -> None:
        while self._others:
            key = self._others[0]
            negative_total, title = key
            if self._totals.get(title) == -negative_total and not self._is_best(key):
                return
            heappop(self._others)

    def _compact(self) -> None:
        """Rebuild the heap when outdated keys are more than about half of it."""
        if len(self._others) > 2 * len(self._totals) + 16:
            listed = set(self._titles())
            self._others = [
                (-total, title)
                for title, total in self._totals.items()
                if title not in listed
            ]
            heapify(self._others)


class RecentTopSellers:
    """Variant 2: only sales from the last window seconds count."""

    def __init__(self, k: int, window: int) -> None:
        """Start with no sales. Raise ValueError unless both are integers >= 1."""
        _check_positive("k", k)
        _check_positive("window", window)
        self._window = window
        self._ranking = TopSellersWithReturns(k)
        self._sales: deque[tuple[int, str, int]] = deque()  # oldest first
        self._now: int | None = None

    def record_sale(self, time: int, title: str, copies: int) -> list[str]:
        """Add a sale at time and return the top k titles at that time.

        A sale at time s counts at time t when t - s < window. Raise
        ValueError for a bad title or copies, or when time goes backward.
        """
        _check_title(title)
        _check_positive("copies", copies)
        self._advance(time)
        self._sales.append((time, title, copies))
        return self._ranking.record_change(title, copies)

    def top(self, time: int) -> list[str]:
        """Return the top k titles at time. Raise ValueError if time goes back."""
        self._advance(time)
        return self._ranking._titles()

    def _advance(self, time: int) -> None:
        if not isinstance(time, int) or isinstance(time, bool):
            raise ValueError("time must be an integer")
        if self._now is not None and time < self._now:
            raise ValueError("time must not decrease")
        self._now = time
        while self._sales and time - self._sales[0][0] >= self._window:
            _, title, copies = self._sales.popleft()
            self._ranking._apply(title, -copies)


class SalesRanking:
    """Variant 3: the full ranking, read with any k."""

    def __init__(self) -> None:
        """Start with no sales."""
        self._totals: dict[str, int] = {}
        self._ranked: list[_Key] = []  # sorted keys of every book

    def record_sale(self, title: str, copies: int) -> None:
        """Add copies to the title. Raise ValueError for a bad argument."""
        _check_title(title)
        _check_positive("copies", copies)
        old = self._totals.get(title, 0)
        _remove_key(self._ranked, (-old, title))
        self._totals[title] = old + copies
        insort(self._ranked, (-old - copies, title))

    def top(self, k: int) -> list[str]:
        """Return the k best titles. Raise ValueError unless k is an integer >= 1."""
        _check_positive("k", k)
        return [name for _, name in self._ranked[:k]]

    def rank(self, title: str) -> int:
        """Return the position of title, with 1 as the best.

        Raise ValueError for a bad title and for a title with no sales.
        """
        _check_title(title)
        if title not in self._totals:
            raise ValueError("this title has no sales")
        return bisect_left(self._ranked, (-self._totals[title], title)) + 1
