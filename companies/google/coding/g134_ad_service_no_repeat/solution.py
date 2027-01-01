"""g134: ad service that never serves the same ad twice in a row, with variants."""

from __future__ import annotations

import heapq
from collections import deque

# An entry is (-score, arrival, content). Python's heapq keeps the smallest entry on
# top, which is the highest score and then the earliest ad. Arrival numbers differ,
# so a comparison never reaches the content.
_Entry = tuple[int, int, str]


def _check_ad(content: object, score: object) -> None:
    if not isinstance(content, str):
        raise ValueError("content must be a string")
    # bool is a subclass of int, so it needs its own test.
    if isinstance(score, bool) or not isinstance(score, int):
        raise ValueError("score must be an integer")


def _after_serving(entry: _Entry) -> _Entry:
    """Return the entry with its score lowered by 1."""
    return (entry[0] + 1, entry[1], entry[2])


class AdService:
    """Serves ads by score, and never the same ad in two consecutive servings.

    Every InsertAd call adds a separate ad. Among equal scores, the ad that was
    added earlier comes first.
    """

    def __init__(self, *, repeat_only_ad: bool = False, remove_at_zero: bool = False) -> None:
        """Start with no ads.

        With repeat_only_ad, a single ad may be served again and again. With
        remove_at_zero, an ad disappears when its score reaches 0.
        """
        self._repeat_only_ad = repeat_only_ad
        self._remove_at_zero = remove_at_zero
        self._heap: list[_Entry] = []  # every ad except the last one served
        self._last: _Entry | None = None  # the last one served, with its new score
        self._arrivals = 0

    def InsertAd(self, content: str, score: int) -> None:
        """Add one ad.

        Raise ValueError when content is not a string or score is not an integer.
        With remove_at_zero, also raise it for a score below 1.
        """
        _check_ad(content, score)
        if self._remove_at_zero and score < 1:
            raise ValueError("score must be at least 1 when ads are removed at 0")
        self._arrivals += 1
        heapq.heappush(self._heap, (-score, self._arrivals, content))

    def GetAd(self) -> str | None:
        """Return the content of the ad to show now, and lower its score by 1.

        Return None when no ad may be served. Such a call changes nothing.
        """
        if self._heap:
            if self._last is None:
                chosen = heapq.heappop(self._heap)
            else:
                # Take the best ad out first, and only then put the last one back.
                chosen = heapq.heapreplace(self._heap, self._last)
        elif self._last is not None and self._repeat_only_ad:
            chosen = self._last
        else:
            return None
        lowered = _after_serving(chosen)
        used_up = self._remove_at_zero and lowered[0] == 0
        self._last = None if used_up else lowered
        return chosen[2]


class KeyedAdService:
    """Follows the rules of AdService, but ads with equal content are one ad."""

    def __init__(self) -> None:
        """Start with no ads."""
        self._ads: dict[str, tuple[int, int]] = {}  # content -> (-score, arrival)
        self._last: str | None = None  # content of the last serving
        # Every stored ad except the last one served has exactly one live entry
        # (-score, arrival, stamp, content). Entries with an old stamp are skipped.
        self._heap: list[tuple[int, int, int, str]] = []
        self._live: dict[str, int] = {}  # content -> stamp of its live entry
        self._arrivals = 0
        self._stamps = 0

    def InsertAd(self, content: str, score: int) -> None:
        """Add an ad, or replace the score of the ad with this content.

        Raise ValueError when content is not a string or score is not an integer.
        """
        _check_ad(content, score)
        if content in self._ads:
            arrival = self._ads[content][1]
        else:
            self._arrivals += 1
            arrival = self._arrivals
        self._ads[content] = (-score, arrival)
        if content != self._last:
            self._push(content)

    def RemoveAd(self, content: str) -> bool:
        """Delete the ad with this content. Return True if it existed."""
        if content not in self._ads:
            return False
        del self._ads[content]
        self._live.pop(content, None)  # the last one served has no live entry
        self._drop_old_entries()
        return True

    def GetAd(self) -> str | None:
        """Return the content of the ad to show now, and lower its score by 1.

        Return None when no ad may be served. Such a call changes nothing.
        """
        while self._heap:
            _, _, stamp, content = heapq.heappop(self._heap)
            if self._live.get(content) == stamp:
                break
        else:
            return None
        del self._live[content]
        negative, arrival = self._ads[content]
        self._ads[content] = (negative + 1, arrival)
        previous, self._last = self._last, content
        if previous in self._ads:  # it may have been removed in the meantime
            self._push(previous)
        return content

    def _push(self, content: str) -> None:
        self._stamps += 1
        self._live[content] = self._stamps
        heapq.heappush(self._heap, (*self._ads[content], self._stamps, content))
        self._drop_old_entries()

    def _drop_old_entries(self) -> None:
        """Rebuild the heap once old entries outnumber the live ones."""
        if len(self._heap) > 2 * len(self._live) + 16:
            self._heap = [e for e in self._heap if self._live.get(e[3]) == e[2]]
            heapq.heapify(self._heap)


class GapAdService:
    """Serves ads by score, with at least `gap` other servings before a repeat.

    Every InsertAd call adds a separate ad. Among equal scores, the ad that was
    added earlier comes first.
    """

    def __init__(self, gap: int) -> None:
        """Start with no ads. Raise ValueError unless gap is an int of at least 0."""
        if isinstance(gap, bool) or not isinstance(gap, int) or gap < 0:
            raise ValueError("gap must be an integer of at least 0")
        self._gap = gap
        self._heap: list[_Entry] = []
        self._blocked: deque[_Entry] = deque()  # the last servings, oldest first
        self._arrivals = 0

    def InsertAd(self, content: str, score: int) -> None:
        """Add one ad.

        Raise ValueError when content is not a string or score is not an integer.
        """
        _check_ad(content, score)
        self._arrivals += 1
        heapq.heappush(self._heap, (-score, self._arrivals, content))

    def GetAd(self) -> str | None:
        """Return the content of the ad to show now, and lower its score by 1.

        Return None when no ad may be served. Such a call changes nothing.
        """
        if not self._heap:
            return None
        chosen = heapq.heappop(self._heap)
        self._blocked.append(_after_serving(chosen))
        if len(self._blocked) > self._gap:
            heapq.heappush(self._heap, self._blocked.popleft())
        return chosen[2]
