"""A listening history in time order, with grouping, and a playlist that can shuffle."""

from __future__ import annotations

import random
from typing import NamedTuple, Optional

SECONDS_PER_DAY = 86_400


class Listen(NamedTuple):
    """One listening record."""

    song: str
    listened_at: int


def _check_song(song: object) -> None:
    if not isinstance(song, str) or not song:
        raise ValueError("song must be a non-empty string")


def _check_time(listened_at: object) -> None:
    # bool is a subclass of int, so True would otherwise pass as time 1.
    if isinstance(listened_at, bool) or not isinstance(listened_at, int) or listened_at < 0:
        raise ValueError("listened_at must be a non-negative integer")


class ListeningHistory:
    """The songs that one user heard, each with the time of the listen."""

    # A few removed records may wait for cleanup, so tiny histories are not rebuilt often.
    _SLACK = 16

    def __init__(self) -> None:
        # The live records: song -> {listen time -> number of the add call}.
        self._live: dict[str, dict[int, int]] = {}
        self._live_count = 0
        self._next_number = 0  # Never reused, so an old record cannot look live again.
        # Records are (time, number, song). Both lists may still hold removed records.
        self._ordered: list[tuple[int, int, str]] = []  # Ascending.
        self._pending: list[tuple[int, int, str]] = []  # Added since the last settle.

    def add(self, song: str, listened_at: int) -> bool:
        """Record that song was heard at listened_at.

        Return True for a new record and False when the same pair is already stored.
        """
        _check_song(song)
        _check_time(listened_at)
        times = self._live.setdefault(song, {})
        if listened_at in times:
            return False
        times[listened_at] = self._next_number
        self._pending.append((listened_at, self._next_number, song))
        self._next_number += 1
        self._live_count += 1
        return True

    def history(self) -> list[Listen]:
        """Return every record, earliest listen first. Equal times keep the sequence of the add calls."""
        self._settle()
        return [Listen(song, time) for time, _, song in self._ordered]

    def remove(self, song: str) -> int:
        """Delete every record of song. Return the number of deleted records."""
        _check_song(song)
        removed = len(self._live.pop(song, ()))
        self._live_count -= removed
        self._settle_if_wasteful()
        return removed

    def clear(self) -> int:
        """Delete all records. Return the number of deleted records."""
        removed = self._live_count
        self._live = {}
        self._live_count = 0
        self._ordered = []
        self._pending = []
        return removed

    def __len__(self) -> int:
        """Return the number of stored records."""
        return self._live_count

    # Variant 1: delete one listen and keep the other listens of the song.
    def remove_listen(self, song: str, listened_at: int) -> bool:
        """Delete the one record of song at listened_at. Return False when there is none."""
        _check_song(song)
        _check_time(listened_at)
        times = self._live.get(song)
        if times is None or listened_at not in times:
            return False
        del times[listened_at]
        if not times:
            del self._live[song]
        self._live_count -= 1
        self._settle_if_wasteful()
        return True

    # Variant 3: group the history.
    def by_day(self) -> list[tuple[int, list[Listen]]]:
        """Return (day, records) pairs, earliest day first, without empty days.

        Day 0 covers the times 0 to SECONDS_PER_DAY - 1. The records of a day
        keep their sequence from history().
        """
        groups: list[tuple[int, list[Listen]]] = []
        for listen in self.history():
            day = listen.listened_at // SECONDS_PER_DAY
            if not groups or groups[-1][0] != day:
                groups.append((day, []))
            groups[-1][1].append(listen)
        return groups

    def by_song(self) -> list[tuple[str, list[int]]]:
        """Return (song, listen times) pairs with ascending times.

        The songs follow their first record in history().
        """
        groups: dict[str, list[int]] = {}
        for song, listened_at in self.history():
            groups.setdefault(song, []).append(listened_at)
        return list(groups.items())

    def _is_live(self, record: tuple[int, int, str]) -> bool:
        time, number, song = record
        times = self._live.get(song)
        return times is not None and times.get(time) == number

    def _settle(self) -> None:
        """Drop the removed records and put the pending ones in their places."""
        if len(self._ordered) + len(self._pending) != self._live_count:
            self._ordered = [r for r in self._ordered if self._is_live(r)]
            self._pending = [r for r in self._pending if self._is_live(r)]
        if self._pending:
            self._pending.sort()
            self._ordered.extend(self._pending)
            # The list is now two ascending runs, which Python's sort merges in linear time.
            self._ordered.sort()
            self._pending = []

    def _settle_if_wasteful(self) -> None:
        stored = len(self._ordered) + len(self._pending)
        if stored > 2 * self._live_count + self._SLACK:
            self._settle()


# Variant 2: the playlist from the first version of the report.
class MusicPlaylist:
    """Different songs in a play order that can be shuffled."""

    def __init__(self, rng: Optional[random.Random] = None) -> None:
        self._rng = rng if rng is not None else random.Random()
        # A dict keeps insertion order and deletes a key without moving the others.
        self._songs: dict[str, None] = {}

    def add(self, song: str) -> bool:
        """Put song at the end. Return False when the playlist already holds it."""
        _check_song(song)
        if song in self._songs:
            return False
        self._songs[song] = None
        return True

    def remove(self, song: str) -> bool:
        """Delete song and keep the sequence of the others. Return False when it is absent."""
        _check_song(song)
        if song not in self._songs:
            return False
        del self._songs[song]
        return True

    def shuffle(self) -> None:
        """Rearrange the songs so that every arrangement is equally likely."""
        order = list(self._songs)
        for last in range(len(order) - 1, 0, -1):
            pick = self._rng.randrange(last + 1)  # pick may equal last.
            order[last], order[pick] = order[pick], order[last]
        self._songs = dict.fromkeys(order)

    def songs(self) -> list[str]:
        """Return the songs in play order."""
        return list(self._songs)
