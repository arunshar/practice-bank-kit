"""Music player analytics: unique listeners, recent songs and a popularity ranking."""
from __future__ import annotations

from bisect import bisect_left
from collections import OrderedDict
from heapq import nsmallest

RECENT_LIMIT = 3


def _best(counts: dict[int, int], k: int) -> list[tuple[int, int]]:
    """The k pairs (song_id, count) with the highest count, smaller id first on a tie."""
    return nsmallest(k, counts.items(), key=lambda item: (-item[1], item[0]))


def _check_size(name: str, value: int) -> None:
    if value < 0:
        raise ValueError(f"{name} must not be negative, got {value}")


class MusicAnalytics:
    """Base problem: Return play statistics for songs and users."""

    def __init__(self) -> None:
        self._next_id = 1
        self._titles: dict[int, str] = {}
        self._listeners: dict[int, set[str]] = {}
        self._recent: dict[str, list[int]] = {}  # at most RECENT_LIMIT ids, newest first

    def _check_song(self, song_id: int) -> None:
        # A dictionary lookup also rejects 0 and negative ids, which a list index would accept.
        if song_id not in self._titles:
            raise ValueError(f"unknown song id: {song_id}")

    def add_song(self, title: str) -> int:
        """Return the id of the newly registered song."""
        if not title:
            raise ValueError("a song needs a title")
        song_id = self._next_id
        self._next_id += 1
        self._titles[song_id] = title
        self._listeners[song_id] = set()
        return song_id

    def play_song(self, song_id: int, user_id: str) -> None:
        """Record one play of a song by a user."""
        self._check_song(song_id)
        self._listeners[song_id].add(user_id)
        recent = self._recent.setdefault(user_id, [])
        if song_id in recent:  # the list has at most 3 entries, so this is constant work
            recent.remove(song_id)
        recent.insert(0, song_id)
        del recent[RECENT_LIMIT:]

    def unique_listeners(self, song_id: int) -> int:
        """Return the number of different users who played the song."""
        self._check_song(song_id)
        return len(self._listeners[song_id])

    def last_three_songs(self, user_id: str) -> list[int]:
        """Return the last 3 different song ids that the user played, newest first."""
        return list(self._recent.get(user_id, []))  # a copy, so callers cannot edit our state

    def top_songs(self, k: int) -> list[tuple[int, int]]:
        """Return the k best (song_id, listener_count) pairs, best first, smaller id on a tie."""
        _check_size("k", k)
        return _best({song: len(users) for song, users in self._listeners.items()}, k)

    def print_top_songs(self, k: int) -> None:
        """Print one line per song of the ranking, as 'rank. title: count'."""
        for rank, (song_id, count) in enumerate(self.top_songs(k), start=1):
            print(f"{rank}. {self._titles[song_id]}: {count}")


class HistoryMusicAnalytics(MusicAnalytics):
    """Variant 1: Return any number of recent songs, and support song removal."""

    def __init__(self) -> None:
        super().__init__()
        # user -> every distinct song the user played, oldest play first
        self._history: dict[str, OrderedDict[int, None]] = {}

    def play_song(self, song_id: int, user_id: str) -> None:
        """Record one play of a song by a user."""
        self._check_song(song_id)
        self._listeners[song_id].add(user_id)
        history = self._history.setdefault(user_id, OrderedDict())
        history[song_id] = None
        history.move_to_end(song_id)  # a replay becomes the newest entry

    def recent_songs(self, user_id: str, n: int) -> list[int]:
        """Return the last n different song ids that the user played, newest first."""
        _check_size("n", n)
        newest_first = reversed(self._history.get(user_id, OrderedDict()))
        return [song_id for _, song_id in zip(range(n), newest_first)]

    def last_three_songs(self, user_id: str) -> list[int]:
        """Return the last 3 different song ids that the user played, newest first."""
        return self.recent_songs(user_id, RECENT_LIMIT)

    def remove_song(self, song_id: int) -> None:
        """Delete a song from the ranking and from every user's history."""
        self._check_song(song_id)
        # The listener set tells us exactly which histories hold the song.
        for user_id in self._listeners.pop(song_id):
            del self._history[user_id][song_id]
        del self._titles[song_id]


class LiveTopAnalytics(MusicAnalytics):
    """Variant 2: Return the same answers as the base class when rankings are requested often."""

    def __init__(self) -> None:
        super().__init__()
        self._ranking: list[tuple[int, int]] = []  # sorted (-count, song_id)

    def add_song(self, title: str) -> int:
        """Return the id of the newly registered song."""
        song_id = super().add_song(title)
        self._ranking.append((0, song_id))  # lowest count and largest id, so it belongs last
        return song_id

    def play_song(self, song_id: int, user_id: str) -> None:
        """Record one play of a song by a user."""
        before = self.unique_listeners(song_id)
        super().play_song(song_id, user_id)
        after = self.unique_listeners(song_id)
        if after != before:
            old = bisect_left(self._ranking, (-before, song_id))
            entry = (-after, song_id)
            new = bisect_left(self._ranking, entry, 0, old)  # a song only moves up
            del self._ranking[old]
            self._ranking.insert(new, entry)

    def top_songs(self, k: int) -> list[tuple[int, int]]:
        """Return the k best (song_id, listener_count) pairs, best first, smaller id on a tie."""
        _check_size("k", k)
        return [(song_id, -negative) for negative, song_id in self._ranking[:k]]


class TrendingAnalytics:
    """Variant 3: Return listener counts for the last `window` units."""

    def __init__(self, window: int) -> None:
        if window < 1:
            raise ValueError("window must be at least 1")
        self._window = window
        self._now: int | None = None
        self._counts: dict[int, int] = {}
        # (song_id, user_id) -> latest play, with the oldest latest play first
        self._last_play: OrderedDict[tuple[int, str], int] = OrderedDict()

    def _check_song(self, song_id: int) -> None:
        if song_id not in self._counts:
            raise ValueError(f"unknown song id: {song_id}")

    def _advance(self, now: int) -> None:
        """Move the clock to `now` and drop every pair whose latest play is too old."""
        if self._now is not None and now < self._now:
            raise ValueError(f"time went backward from {self._now} to {now}")
        self._now = now
        while self._last_play:
            pair, played_at = next(iter(self._last_play.items()))
            if played_at > now - self._window:
                break
            del self._last_play[pair]
            self._counts[pair[0]] -= 1

    def add_song(self, title: str) -> int:
        """Return the id of the newly registered song."""
        if not title:
            raise ValueError("a song needs a title")
        song_id = len(self._counts) + 1  # this class never removes a song
        self._counts[song_id] = 0
        return song_id

    def play_song(self, song_id: int, user_id: str, timestamp: int) -> None:
        """Record one play of a song by a user at the given timestamp."""
        self._check_song(song_id)
        self._advance(timestamp)
        pair = (song_id, user_id)
        if pair not in self._last_play:
            self._counts[song_id] += 1
        self._last_play[pair] = timestamp
        self._last_play.move_to_end(pair)

    def unique_listeners(self, song_id: int, now: int) -> int:
        """Return how many different users played the song within the window that ends at now."""
        self._check_song(song_id)
        self._advance(now)
        return self._counts[song_id]

    def top_songs(self, k: int, now: int) -> list[tuple[int, int]]:
        """Return the k best (song_id, listener_count) pairs for the window that ends at now."""
        _check_size("k", k)
        self._advance(now)
        return _best(self._counts, k)
