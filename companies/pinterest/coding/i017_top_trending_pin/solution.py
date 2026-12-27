"""Top trending Pin among the Pins that a user viewed in a recent window."""

from __future__ import annotations

import heapq
import math
from bisect import bisect_right
from collections.abc import Mapping, Sequence
from typing import Optional, Union

Score = Union[int, float]

FIVE_MINUTES = 5 * 60
FIVE_HOURS = 5 * 60 * 60
FIVE_DAYS = 5 * 24 * 60 * 60
ONE_WEEK = 7 * 24 * 60 * 60


# ---------------------------------------------------------------- validation

def _check_int(name: str, value: object, minimum: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an int of at least {minimum}")


def _check_id(name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{name} must be a non-empty string")


def _check_score(value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("score must be an int or a float")
    # An int is always finite. math.isfinite would overflow on a huge one.
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("score must be finite")


# -------------------------------------------------------------- simple form

def top_of_recent(
    pin_scores: Sequence[Mapping[str, Score]], limit: int = 10
) -> Optional[str]:
    """Return the best Pin ID among the last `limit` different Pins.

    `pin_scores` holds one-entry mappings {pin_id: score}, latest view last.
    The last entry of a Pin sets its score and position. Equal scores go to
    the later Pin. Return None for an empty list. Raise ValueError for a
    malformed entry or limit.
    """
    _check_int("limit", limit, 1)
    views = []
    for entry in pin_scores:
        if not isinstance(entry, Mapping) or len(entry) != 1:
            raise ValueError("each entry must hold exactly one Pin")
        pin_id, score = next(iter(entry.items()))
        _check_id("pin_id", pin_id)
        _check_score(score)
        views.append((pin_id, score))

    seen: set[str] = set()
    best_id: Optional[str] = None
    best_score: Score = 0
    for pin_id, score in reversed(views):  # newest first
        if len(seen) == limit:
            break
        if pin_id in seen:
            continue  # an older view of a Pin that already counted
        seen.add(pin_id)
        # The strict comparison keeps the later Pin on a tie.
        if best_id is None or score > best_score:
            best_id, best_score = pin_id, score
    return best_id


# --------------------------------------------------------------- main class

class TopPinTracker:
    """Pins that one user viewed, with the top scorer of a recent window.

    A view at time t is live at `now` when now - t < window_seconds.
    """

    def __init__(self, window_seconds: int = ONE_WEEK) -> None:
        """Start with no views. Raise ValueError for an invalid window."""
        _check_int("window_seconds", window_seconds, 1)
        self._window = window_seconds
        self._clock = 0
        # pin_id -> (score, viewed_at). This is the truth about each Pin.
        self._current: dict[str, tuple[Score, int]] = {}
        # (-score, -viewed_at, pin_id). heapq is a min-heap, so the negated
        # fields put the highest score first and the latest view next.
        self._heap: list[tuple[Score, int, str]] = []

    def add_new_pin(self, pin_id: str, score: Score, viewed_at: int) -> None:
        """Record one view. The view may arrive late.

        The view with the latest time sets the score of a Pin, and the later
        call wins when the times are equal. Raise ValueError for bad input.
        """
        _check_id("pin_id", pin_id)
        _check_score(score)
        _check_int("viewed_at", viewed_at, 0)
        self._clock = max(self._clock, viewed_at)
        if self._is_expired(viewed_at):
            return
        known = self._current.get(pin_id)
        if known is not None and viewed_at < known[1]:
            return  # a late event that is older than what we know
        self._store(pin_id, score, viewed_at)

    def remove_expired_pin(self, now: int) -> None:
        """Make sure that the Pin ranked first is live at `now`.

        Return None. Raise ValueError when `now` is before the clock.
        """
        self._advance(now)
        while self._heap:
            negative_score, negative_time, pin_id = self._heap[0]
            viewed_at = -negative_time
            is_current = self._current.get(pin_id) == (-negative_score, viewed_at)
            if is_current and not self._is_expired(viewed_at):
                return
            heapq.heappop(self._heap)
            if is_current:
                del self._current[pin_id]  # expired

    def get_top_scoring_pin(self, now: int) -> Optional[str]:
        """Return the ID of the live Pin with the highest score, or None.

        Equal scores go to the later view, then to the smaller ID. Raise
        ValueError when `now` is before the clock.
        """
        self.remove_expired_pin(now)
        return self._heap[0][2] if self._heap else None

    def update_score(self, pin_id: str, score: Score, now: int) -> bool:
        """Give a live Pin a new score and keep its view time.

        Return True when the Pin was live at `now`, and False otherwise.
        Raise ValueError for bad input or when `now` is before the clock.
        """
        _check_id("pin_id", pin_id)
        _check_score(score)
        self._advance(now)
        known = self._current.get(pin_id)
        if known is None or self._is_expired(known[1]):
            return False
        self._store(pin_id, score, known[1])
        return True

    def _is_expired(self, viewed_at: int) -> bool:
        return self._clock - viewed_at >= self._window

    def _advance(self, now: int) -> None:
        _check_int("now", now, 0)
        if now < self._clock:
            raise ValueError("now must not be before the latest time seen")
        self._clock = now

    def _store(self, pin_id: str, score: Score, viewed_at: int) -> None:
        # An older heap entry of this Pin stays behind. It no longer matches
        # _current, so remove_expired_pin drops it when it reaches the top.
        self._current[pin_id] = (score, viewed_at)
        heapq.heappush(self._heap, (-score, -viewed_at, pin_id))


# ---------------------------------------------------- follow-up: memory

class CompactTopPinTracker(TopPinTracker):
    """A TopPinTracker whose size is bounded by the peak number of live Pins."""

    _MIN_LIMIT = 64

    def __init__(self, window_seconds: int = ONE_WEEK) -> None:
        """Start with no views. Raise ValueError for an invalid window."""
        super().__init__(window_seconds)
        self._limit = self._MIN_LIMIT

    @property
    def stored_entries(self) -> int:
        """The number of view records that the object holds right now.

        It is at most the larger of 64 and twice the highest number of Pins
        that were live at the same time so far.
        """
        return len(self._heap)

    def _store(self, pin_id: str, score: Score, viewed_at: int) -> None:
        super()._store(pin_id, score, viewed_at)
        if len(self._heap) > self._limit:
            self._compact()

    def _compact(self) -> None:
        self._current = {
            pin_id: (score, viewed_at)
            for pin_id, (score, viewed_at) in self._current.items()
            if not self._is_expired(viewed_at)
        }
        self._heap = [
            (-score, -viewed_at, pin_id)
            for pin_id, (score, viewed_at) in self._current.items()
        ]
        heapq.heapify(self._heap)
        # The next rebuild waits until the heap has doubled, so each stored
        # entry pays for only a constant share of a rebuild.
        self._limit = max(self._MIN_LIMIT, 2 * len(self._heap))


# ---------------------------------------- variant: window chosen per query

class FlexibleWindowTracker:
    """Top viewed Pin for any window up to a fixed maximum.

    Views must arrive in time order.
    """

    def __init__(self, max_window_seconds: int) -> None:
        """Start with no views. Raise ValueError for an invalid window."""
        _check_int("max_window_seconds", max_window_seconds, 1)
        self._max_window = max_window_seconds
        self._clock = 0
        # Parallel lists of the views that can still be an answer. Times
        # strictly increase and ranks strictly get worse from left to right.
        # Entries before _start have expired.
        self._times: list[int] = []
        self._keys: list[tuple[Score, int, str]] = []
        self._start = 0
        self._candidates: dict[str, tuple[Score, int]] = {}  # score, time

    def add_new_pin(self, pin_id: str, score: Score, viewed_at: int) -> None:
        """Record one view.

        Raise ValueError for bad input, for a time before the clock, and when
        the Pin is the current answer for some allowed window and its new
        score is lower.
        """
        _check_id("pin_id", pin_id)
        _check_score(score)
        _check_int("viewed_at", viewed_at, 0)
        if viewed_at < self._clock:
            raise ValueError("views must arrive in time order")
        known = self._candidates.get(pin_id)
        if (known is not None and score < known[0]
                and viewed_at - known[1] < self._max_window):
            raise ValueError("the score of a Pin must not fall")
        self._advance(viewed_at)

        key = (-score, -viewed_at, pin_id)
        # An earlier view with a worse rank can never be an answer again,
        # because this view beats it and also expires later.
        while len(self._keys) > self._start and self._keys[-1] >= key:
            self._times.pop()
            del self._candidates[self._keys.pop()[2]]
        if len(self._times) > self._start and self._times[-1] == viewed_at:
            return  # a better view from the same second expires no earlier
        self._times.append(viewed_at)
        self._keys.append(key)
        self._candidates[pin_id] = (score, viewed_at)

    def get_top_scoring_pin(
        self, now: int, window_seconds: Optional[int] = None
    ) -> Optional[str]:
        """Return the top Pin among views with now - t < window_seconds.

        A missing window means the maximum one. Return None when no view is
        live. Raise ValueError for a window above the maximum and for a `now`
        before the clock.
        """
        _check_int("now", now, 0)
        window = self._max_window if window_seconds is None else window_seconds
        _check_int("window_seconds", window, 1)
        if window > self._max_window:
            raise ValueError("window_seconds is above the maximum")
        if now < self._clock:
            raise ValueError("now must not be before the latest time seen")
        self._advance(now)
        # The first candidate with time > now - window is the best one,
        # because every candidate to its right has a worse rank.
        index = bisect_right(self._times, now - window, lo=self._start)
        return self._keys[index][2] if index < len(self._keys) else None

    def _advance(self, now: int) -> None:
        self._clock = now
        oldest_dead = now - self._max_window
        while self._start < len(self._times) and self._times[self._start] <= oldest_dead:
            del self._candidates[self._keys[self._start][2]]
            self._start += 1
        # Cut the dead prefix once it fills half of the list. The cost of the
        # cut is covered by the entries that it removes.
        if self._start * 2 > len(self._times):
            del self._times[: self._start]
            del self._keys[: self._start]
            self._start = 0


# ------------------------------------------------------ variant: many users

class ViewedPinService:
    """Top viewed Pin per user. Users do not affect each other."""

    def __init__(self, window_seconds: int = ONE_WEEK) -> None:
        """Start with no users. Raise ValueError for an invalid window."""
        _check_int("window_seconds", window_seconds, 1)
        self._window = window_seconds
        self._trackers: dict[str, TopPinTracker] = {}

    def add_new_pin(
        self, user_id: str, pin_id: str, score: Score, viewed_at: int
    ) -> None:
        """Record one view of one user. Raise ValueError for bad input."""
        _check_id("user_id", user_id)
        tracker = self._trackers.get(user_id)
        if tracker is None:
            tracker = CompactTopPinTracker(self._window)
        tracker.add_new_pin(pin_id, score, viewed_at)
        # Register the user only after the view passed validation.
        self._trackers[user_id] = tracker

    def get_top_scoring_pin(self, user_id: str, now: int) -> Optional[str]:
        """Return the top live Pin of the user, or None when there is none.

        Raise ValueError when `now` is before the clock of this user.
        """
        _check_id("user_id", user_id)
        _check_int("now", now, 0)
        tracker = self._trackers.get(user_id)
        return None if tracker is None else tracker.get_top_scoring_pin(now)
