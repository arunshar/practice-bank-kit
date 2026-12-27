"""The logic behind a live trade and quote dashboard.

Times are whole milliseconds and prices are whole cents. The caller passes
the current time in, so the behavior does not depend on a real clock.
"""

from __future__ import annotations

import heapq
from bisect import insort
from collections import deque
from typing import Any, Deque, Dict, List, Mapping, NamedTuple, Optional, Tuple

QUOTE = "quote"
BUY_SIDE = "buy"
SELL_SIDE = "sell"
SECTIONS = (QUOTE, BUY_SIDE, SELL_SIDE)

CATCH_UP = "catch_up"
SKIP = "skip"

Event = Dict[str, Any]


class Summary(NamedTuple):
    """Statistics of the events that count at one moment.

    vwap is None without trades, and average_spread is None without quotes.
    """

    trade_count: int
    buy_volume: int
    sell_volume: int
    vwap: Optional[float]
    quote_count: int
    average_spread: Optional[float]


def _check_int(name: str, value: object, minimum: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


def _section_of(event: Mapping[str, Any]) -> str:
    """Validate one event and return the section it belongs to."""
    if not isinstance(event, Mapping):
        raise ValueError("event must be a mapping")
    event_id = event.get("id")
    if not isinstance(event_id, str) or not event_id:
        raise ValueError("id must be a non-empty string")
    _check_int("timestamp", event.get("timestamp"), 0)

    kind = event.get("tradeType")
    if kind == "quote":
        _check_int("bid", event.get("bid"), 1)
        _check_int("ask", event.get("ask"), 1)
        _check_int("bidSize", event.get("bidSize"), 0)
        _check_int("askSize", event.get("askSize"), 0)
        return QUOTE
    if kind == "trade":
        side = event.get("side")
        if side != BUY_SIDE and side != SELL_SIDE:
            raise ValueError("side of a trade must be 'buy' or 'sell'")
        _check_int("price", event.get("price"), 1)
        _check_int("size", event.get("size"), 1)
        return side
    raise ValueError("tradeType must be 'trade' or 'quote'")


class _Totals:
    """Integer sums over the active events. Each event can be added or removed.

    Integers make the removal exact. Float sums would drift over a long day.
    """

    def __init__(self) -> None:
        self.count = {name: 0 for name in SECTIONS}
        self.volume = {BUY_SIDE: 0, SELL_SIDE: 0}
        self.notional = 0
        self.spread = 0

    def apply(self, section: str, event: Event, sign: int) -> None:
        """Add the event when sign is 1 and remove it when sign is -1."""
        self.count[section] += sign
        if section == QUOTE:
            self.spread += sign * (event["ask"] - event["bid"])
        else:
            self.volume[section] += sign * event["size"]
            self.notional += sign * event["price"] * event["size"]

    def summary(self) -> Summary:
        volume = self.volume[BUY_SIDE] + self.volume[SELL_SIDE]
        quotes = self.count[QUOTE]
        return Summary(
            trade_count=self.count[BUY_SIDE] + self.count[SELL_SIDE],
            buy_volume=self.volume[BUY_SIDE],
            sell_volume=self.volume[SELL_SIDE],
            vwap=self.notional / volume if volume else None,
            quote_count=quotes,
            average_spread=self.spread / quotes if quotes else None,
        )


class Dashboard:
    """What a live event page shows: three feeds and a rolling summary."""

    def __init__(
        self,
        window_ms: int = 30_000,
        feed_limit: int = 200,
        resume_mode: str = "catch_up",
    ) -> None:
        """Start an empty, running page. Invalid settings raise ValueError."""
        _check_int("window_ms", window_ms, 1)
        _check_int("feed_limit", feed_limit, 1)
        if resume_mode not in (CATCH_UP, SKIP):
            raise ValueError("resume_mode must be 'catch_up' or 'skip'")
        self._window_ms = window_ms
        self._feed_limit = feed_limit
        self._resume_mode = resume_mode

        self._clock = 0
        self._arrivals = 0  # Unique and increasing, so it breaks every tie.
        self._missed = 0

        # Each feed is ascending by (timestamp, arrival). The newest is last,
        # so an event that arrives in order is a plain append.
        self._feeds: Dict[str, List[Tuple[int, int, Event]]] = {
            name: [] for name in SECTIONS
        }
        # Min-heap of the events that count. The next one to expire is first.
        self._active: List[Tuple[int, int, str, Event]] = []
        self._totals = _Totals()
        # In how many places (feed, active) each remembered id still is.
        self._places: Dict[str, int] = {}

        # The view as it was at the moment of the pause, or None when running.
        self._frozen: Optional[Tuple[Dict[str, List[Event]], Summary]] = None

    @property
    def paused(self) -> bool:
        """True between pause() and resume()."""
        return self._frozen is not None

    @property
    def missed_count(self) -> int:
        """The number of events thrown away during pauses."""
        return self._missed

    def receive(self, event: Mapping[str, Any], now: int) -> None:
        """Handle one event from the stream at time now.

        Raise ValueError, and change nothing, when an argument is invalid.
        """
        section = _section_of(event)
        _check_int("now", now, 0)
        self._advance(now)
        if self.paused and self._resume_mode == SKIP:
            self._missed += 1
            return
        if event["id"] in self._places:
            return

        stored = dict(event)  # The caller may change its own dictionary.
        timestamp, event_id = stored["timestamp"], stored["id"]
        self._arrivals += 1
        self._places[event_id] = 1
        feed = self._feeds[section]
        # The arrival number is unique, so the dictionaries never get compared.
        insort(feed, (timestamp, self._arrivals, stored))
        if timestamp >= self._clock - self._window_ms:
            heapq.heappush(
                self._active, (timestamp, self._arrivals, section, stored)
            )
            self._totals.apply(section, stored, 1)
            self._places[event_id] += 1
        if len(feed) > self._feed_limit:
            self._leave(feed.pop(0)[2]["id"])

    def tick(self, now: int) -> None:
        """Move the time of the page forward to now."""
        _check_int("now", now, 0)
        self._advance(now)

    def section(self, name: str) -> List[Event]:
        """Return the events shown in one section, newest first."""
        if name not in SECTIONS:
            raise ValueError("name must be 'quote', 'buy' or 'sell'")
        if self._frozen is not None:
            return [dict(event) for event in self._frozen[0][name]]
        return self._live_section(name)

    def summary(self) -> Summary:
        """Return the statistics that the page shows."""
        if self._frozen is not None:
            return self._frozen[1]
        return self._totals.summary()

    def pause(self) -> None:
        """Freeze the feeds and the summary as they are shown now."""
        if self._frozen is None:
            feeds = {name: self._live_section(name) for name in SECTIONS}
            self._frozen = (feeds, self._totals.summary())

    def resume(self, now: int) -> None:
        """End the pause and show the state of the page at time now."""
        _check_int("now", now, 0)
        self._advance(now)
        self._frozen = None

    def _live_section(self, name: str) -> List[Event]:
        return [dict(entry[2]) for entry in reversed(self._feeds[name])]

    def _advance(self, now: int) -> None:
        """Move the clock, then remove each event older than the window."""
        self._clock = max(self._clock, now)
        oldest_allowed = self._clock - self._window_ms
        while self._active and self._active[0][0] < oldest_allowed:
            _, _, section, event = heapq.heappop(self._active)
            self._totals.apply(section, event, -1)
            self._leave(event["id"])

    def _leave(self, event_id: str) -> None:
        """Forget an id once its event is in neither a feed nor the window."""
        self._places[event_id] -= 1
        if self._places[event_id] == 0:
            del self._places[event_id]


class RollingHighLow:
    """The highest and lowest price of a moving time window."""

    def __init__(self, window_ms: int = 30_000) -> None:
        """Start with an empty window. An invalid length raises ValueError."""
        _check_int("window_ms", window_ms, 1)
        self._window_ms = window_ms
        self._last_timestamp = 0
        self._clock = 0
        # Both hold (timestamp, price) with timestamps ascending. Prices fall
        # strictly in _highs and rise strictly in _lows, so the answer is first.
        self._highs: Deque[Tuple[int, int]] = deque()
        self._lows: Deque[Tuple[int, int]] = deque()

    def add(self, timestamp: int, price: int) -> None:
        """Record one price.

        Raise ValueError when the timestamp is before an earlier one.
        """
        _check_int("timestamp", timestamp, 0)
        _check_int("price", price, 1)
        if timestamp < self._last_timestamp:
            raise ValueError("timestamps must not go backward")
        self._last_timestamp = timestamp
        # An older price that is not better can never be the answer again,
        # because the new price stays in the window at least as long.
        while self._highs and self._highs[-1][1] <= price:
            self._highs.pop()
        self._highs.append((timestamp, price))
        while self._lows and self._lows[-1][1] >= price:
            self._lows.pop()
        self._lows.append((timestamp, price))

    def high_low(self, now: int) -> Tuple[Optional[int], Optional[int]]:
        """Return (high, low) at time now, or (None, None) without prices."""
        _check_int("now", now, 0)
        self._clock = max(self._clock, now)
        oldest_allowed = self._clock - self._window_ms
        for prices in (self._highs, self._lows):
            while prices and prices[0][0] < oldest_allowed:
                prices.popleft()
        if not self._highs:
            return None, None
        return self._highs[0][1], self._lows[0][1]
