"""a041: count the recent clicks on one ad in a stream of clicks."""

from bisect import bisect_right, insort
from collections import deque
from heapq import heappop, heappush
from typing import Deque, Dict, List, Optional, Tuple


def _check_ad(ad_id: str) -> None:
    if not isinstance(ad_id, str) or not ad_id:
        raise ValueError("ad_id must be a nonempty string")


def _check_whole(name: str, value: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a whole number of at least 0")


class RecentClickCounter:
    """Count the clicks on an ad in the last `window` time units.

    Times given to `record` and `count` must never decrease.
    """

    def __init__(self, window: int) -> None:
        """Set the window length. Raise ValueError unless it is an int >= 0."""
        _check_whole("window", window)
        self._window = window
        self._latest = 0
        self._events: Deque[Tuple[int, str]] = deque()  # oldest click first
        self._counts: Dict[str, int] = {}  # only ads with a live click

    def record(self, ad_id: str, time: int) -> None:
        """Take in one click on `ad_id` at `time`.

        Raise ValueError for an invalid argument or a time before the latest
        accepted time. A rejected call changes nothing.
        """
        _check_ad(ad_id)
        self._advance("time", time)
        # With window 0 the click is expired already, so do not store it.
        if self._window > 0:
            self._events.append((time, ad_id))
            self._counts[ad_id] = self._counts.get(ad_id, 0) + 1

    def count(self, ad_id: str, now: int) -> int:
        """Return how many clicks on `ad_id` have now - window < time <= now.

        Raise ValueError for an invalid argument or a `now` before the latest
        accepted time. A rejected call changes nothing.
        """
        _check_ad(ad_id)
        self._advance("now", now)
        return self._counts.get(ad_id, 0)

    def stored_clicks(self) -> int:
        """Return how many clicks, over all ads, are still kept.

        After a call at time T, only clicks later than T - window are kept.
        """
        return len(self._events)

    def _advance(self, name: str, time: int) -> None:
        """Move the clock to `time` and forget every click that left."""
        _check_whole(name, time)
        if time < self._latest:
            raise ValueError(f"{name} must not go back in time")
        self._latest = time
        cutoff = time - self._window
        while self._events and self._events[0][0] <= cutoff:
            _, ad_id = self._events.popleft()
            if self._counts[ad_id] == 1:
                del self._counts[ad_id]
            else:
                self._counts[ad_id] -= 1


class _Timeline:
    """Sorted click times of one ad, with cheap removal of the oldest one."""

    __slots__ = ("times", "start")

    def __init__(self) -> None:
        self.times: List[int] = []
        self.start = 0  # times[:start] are expired

    def add(self, time: int) -> None:
        if not self.times or time >= self.times[-1]:
            self.times.append(time)
        else:
            insort(self.times, time, lo=self.start)

    def drop_oldest(self) -> None:
        self.start += 1
        # Cut the dead prefix once it is at least half of the list. The cut
        # moves at most `start` items, so it is paid for by earlier drops.
        if 2 * self.start >= len(self.times):
            del self.times[: self.start]
            self.start = 0

    def is_empty(self) -> bool:
        return self.start == len(self.times)

    def count_between(self, left: int, right: int) -> int:
        """Return the number of live times t with left < t <= right."""
        low = bisect_right(self.times, left, lo=self.start)
        high = bisect_right(self.times, right, lo=self.start)
        return high - low


class FlexibleClickCounter:
    """Count the clicks on an ad in a window that each query chooses.

    Times given to `record` and `count` must never decrease.
    """

    def __init__(self, max_lookback: Optional[int] = None) -> None:
        """Set the largest window a query may ask for. None means no limit.

        Raise ValueError unless `max_lookback` is None or an int >= 0.
        """
        if max_lookback is not None:
            _check_whole("max_lookback", max_lookback)
        self._max_lookback = max_lookback
        self._latest = 0
        self._stored = 0
        self._by_ad: Dict[str, _Timeline] = {}
        # Expiry order over all ads. It stays empty when there is no limit.
        self._expiry: Deque[Tuple[int, str]] = deque()

    def record(self, ad_id: str, time: int) -> None:
        """Take in one click on `ad_id` at `time`.

        Raise ValueError for an invalid argument or a time before the latest
        accepted time. A rejected call changes nothing.
        """
        _check_ad(ad_id)
        self._check_clock("time", time)
        self._advance(time)
        if self._max_lookback == 0:
            return
        self._by_ad.setdefault(ad_id, _Timeline()).add(time)
        self._stored += 1
        if self._max_lookback is not None:
            self._expiry.append((time, ad_id))

    def count(self, ad_id: str, now: int, k: int) -> int:
        """Return how many clicks on `ad_id` have now - k < time <= now.

        Raise ValueError for an invalid argument, a `now` before the latest
        accepted time, or a `k` above `max_lookback`. A rejected call changes
        nothing.
        """
        _check_ad(ad_id)
        _check_whole("k", k)
        if self._max_lookback is not None and k > self._max_lookback:
            raise ValueError("k must not exceed max_lookback")
        self._check_clock("now", now)
        self._advance(now)
        timeline = self._by_ad.get(ad_id)
        return 0 if timeline is None else timeline.count_between(now - k, now)

    def stored_clicks(self) -> int:
        """Return how many clicks, over all ads, are still kept.

        After a call at time T, only clicks later than T - max_lookback are
        kept. With no limit, every click is kept.
        """
        return self._stored

    def _check_clock(self, name: str, time: int) -> None:
        _check_whole(name, time)
        if time < self._latest:
            raise ValueError(f"{name} must not go back in time")

    def _advance(self, time: int) -> None:
        self._latest = time
        if self._max_lookback is None:
            return
        cutoff = time - self._max_lookback
        while self._expiry and self._expiry[0][0] <= cutoff:
            _, ad_id = self._expiry.popleft()
            timeline = self._by_ad[ad_id]
            timeline.drop_oldest()
            self._stored -= 1
            if timeline.is_empty():
                del self._by_ad[ad_id]


class LateClickCounter:
    """Count recent clicks when clicks may be recorded in any time order.

    The `now` values given to `count` must never decrease.
    """

    def __init__(self, max_lookback: int) -> None:
        """Set the largest window a query may ask for.

        Raise ValueError unless `max_lookback` is an int >= 0.
        """
        _check_whole("max_lookback", max_lookback)
        self._max_lookback = max_lookback
        self._latest_now: Optional[int] = None  # None until the first query
        self._by_ad: Dict[str, _Timeline] = {}
        # Min-heap, because arrival order is no longer expiry order.
        self._expiry: List[Tuple[int, str]] = []

    def record(self, ad_id: str, time: int) -> bool:
        """Take in one click and return True if it is kept.

        Return False, and keep nothing, when time <= N - max_lookback, where N
        is the `now` of the latest query. Before the first query every click
        is kept. Raise ValueError for an invalid argument.
        """
        _check_ad(ad_id)
        _check_whole("time", time)
        if (
            self._latest_now is not None
            and time <= self._latest_now - self._max_lookback
        ):
            return False
        self._by_ad.setdefault(ad_id, _Timeline()).add(time)
        heappush(self._expiry, (time, ad_id))
        return True

    def count(self, ad_id: str, now: int, k: int) -> int:
        """Return how many recorded clicks on `ad_id` have now - k < time <= now.

        Raise ValueError for an invalid argument, a `now` before that of an
        earlier query, or a `k` above `max_lookback`. A rejected call changes
        nothing.
        """
        _check_ad(ad_id)
        _check_whole("k", k)
        if k > self._max_lookback:
            raise ValueError("k must not exceed max_lookback")
        _check_whole("now", now)
        if self._latest_now is not None and now < self._latest_now:
            raise ValueError("now must not go back in time")
        self._latest_now = now
        self._expire(now - self._max_lookback)
        timeline = self._by_ad.get(ad_id)
        return 0 if timeline is None else timeline.count_between(now - k, now)

    def stored_clicks(self) -> int:
        """Return how many clicks, over all ads, are still kept.

        After a query at N, only clicks later than N - max_lookback are kept.
        """
        return len(self._expiry)

    def _expire(self, cutoff: int) -> None:
        # The heap yields the globally oldest click, which is also the oldest
        # live click of its own ad.
        while self._expiry and self._expiry[0][0] <= cutoff:
            _, ad_id = heappop(self._expiry)
            timeline = self._by_ad[ad_id]
            timeline.drop_oldest()
            if timeline.is_empty():
                del self._by_ad[ad_id]
