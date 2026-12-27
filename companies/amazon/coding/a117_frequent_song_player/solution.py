"""a117: a streaming music player that favors frequent songs.

MusicPlayer          base problem, plus the distinct-listener and name-tie variants
EditableMusicPlayer  follow-up where the caller may change the played history
AnyTieMusicPlayer    variant where any of the tied songs may play
PerUserMusicPlayer   variant with separate data and rounds for each user
"""

import heapq
from typing import Dict, Iterable, List, Optional, Set, Tuple


def _check_name(value: object, what: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{what} must be a non-empty string, got {value!r}")


def _checked_batch(user: str, songs: Iterable[str]) -> List[str]:
    """Return the songs as a list, or raise before any state has changed."""
    _check_name(user, "user")
    # A bare string is iterable, so it would silently become one-letter songs.
    if isinstance(songs, (str, bytes)):
        raise ValueError("songs must be a collection of names, not one string")
    try:
        batch = list(songs)
    except TypeError as error:
        raise ValueError("songs must be a collection of names") from error
    for song in batch:
        _check_name(song, "song")
    return batch


class MusicPlayer:
    """Play the most frequent song that is unplayed in the current round.

    Ties go to the song that first appeared in the stream. A new round starts
    as soon as every known song has been played. With distinct_users=True, the
    frequency of a song is the number of different users who listened to it.
    With tie_by_name=True, ties go to the smallest name in string order.
    """

    # The heap may hold this many extra entries before a cleanup is considered,
    # which avoids constant rebuilding when only a few songs are unplayed.
    _SLACK = 16

    def __init__(self, distinct_users: bool = False, tie_by_name: bool = False) -> None:
        self._distinct_users = distinct_users
        self._tie_by_name = tie_by_name
        self._heard: Set[Tuple[str, str]] = set()  # used by distinct_users only
        self._counts: Dict[str, int] = {}
        self._first_seen: Dict[str, int] = {}
        self._played: Set[str] = set()
        # Entries are (-count, tie_rank, song). An entry is current only when its
        # song is unplayed and its count equals self._counts[song]. Other
        # entries are skipped later.
        self._heap: List[Tuple[int, int, str]] = []

    def ingest(self, user: str, songs: Iterable[str]) -> None:
        """Add one batch of listens by one user.

        Raise ValueError for a bad user or song, and change nothing then.
        """
        batch = _checked_batch(user, songs)
        changed: Dict[str, None] = {}
        for song in batch:
            if self._distinct_users:
                if (user, song) in self._heard:
                    continue
                self._heard.add((user, song))
            if song not in self._counts:
                self._counts[song] = 0
                self._first_seen[song] = len(self._first_seen)
            self._counts[song] += 1
            changed[song] = None

        # One push per changed song is enough, however often it was repeated.
        # A played song needs no entry until the round resets.
        for song in changed:
            if song not in self._played:
                heapq.heappush(self._heap, self._entry(song))

        self._trim_heap()

    def next(self) -> Optional[str]:
        """Return the next song and mark it as played, or None with no songs."""
        while self._heap:
            negative_count, _, song = heapq.heappop(self._heap)
            # Counts only grow, so an outdated count never matches again.
            if song in self._played or -negative_count != self._counts[song]:
                continue
            self._mark_played(song)
            return song
        return None

    play_next = next  # The source says next(). Both names do the same thing.

    def _mark_played(self, song: str) -> None:
        self._played.add(song)
        if len(self._played) == len(self._counts):
            self._played.clear()
            self._rebuild_heap()

    def _trim_heap(self) -> None:
        unplayed = len(self._counts) - len(self._played)
        if len(self._heap) > 2 * unplayed + self._SLACK:
            self._rebuild_heap()

    def _entry(self, song: str) -> Tuple[int, int, str]:
        # With name ties, every rank is 0, so the song name decides.
        rank = 0 if self._tie_by_name else self._first_seen[song]
        return (-self._counts[song], rank, song)

    def _rebuild_heap(self) -> None:
        """Keep exactly one current entry for each unplayed song."""
        self._heap = [
            self._entry(song) for song in self._counts if song not in self._played
        ]
        heapq.heapify(self._heap)


class EditableMusicPlayer(MusicPlayer):
    """A MusicPlayer whose caller may change which songs count as played."""

    def set_played(self, song: str, played: bool) -> None:
        """Set whether a known song counts as played in the current round.

        Marking the last unplayed song starts a new round at once. Raise
        ValueError for a bad or unknown song, or a flag that is not a bool.
        """
        _check_name(song, "song")
        if not isinstance(played, bool):
            raise ValueError(f"played must be True or False, got {played!r}")
        if song not in self._counts:
            raise ValueError(f"unknown song {song!r}")
        if played:
            self._mark_played(song)
        elif song in self._played:
            self._played.remove(song)
            heapq.heappush(self._heap, self._entry(song))
        # Repeated changes add entries, so the same memory rule applies here.
        self._trim_heap()


class _Level:
    """All songs that share one count, linked to the nearest other levels."""

    __slots__ = ("count", "lower", "higher", "sides")

    def __init__(self, count: int) -> None:
        self.count = count
        self.lower: Optional["_Level"] = None
        self.higher: Optional["_Level"] = None
        # Two groups of songs. The player decides which one means "unplayed",
        # so a round reset swaps the meaning and moves no song.
        self.sides: Tuple[Dict[str, None], Dict[str, None]] = ({}, {})


class AnyTieMusicPlayer:
    """Play a most frequent song that is unplayed in the current round.

    When several unplayed songs share the highest frequency, any of them may be
    returned. A new round starts as soon as every known song has been played.
    """

    def __init__(self) -> None:
        self._floor = _Level(0)  # permanent level, which never holds a song
        self._top = self._floor
        # No unplayed song sits on a level above the cursor.
        self._cursor = self._floor
        self._level_of: Dict[str, _Level] = {}
        self._unplayed_side = 0
        self._unplayed_left = 0

    def ingest(self, user: str, songs: Iterable[str]) -> None:
        """Add one batch of listens by one user.

        Raise ValueError for a bad user or song, and change nothing then.
        """
        for song in _checked_batch(user, songs):
            self._raise_count(song)

    def next(self) -> Optional[str]:
        """Return the next song and mark it as played, or None with no songs."""
        if not self._level_of:
            return None
        # A reset happens as soon as a round ends, so an unplayed song exists.
        while not self._cursor.sides[self._unplayed_side]:
            self._cursor = self._cursor.lower
        level = self._cursor
        song, _ = level.sides[self._unplayed_side].popitem()
        level.sides[1 - self._unplayed_side][song] = None
        self._unplayed_left -= 1
        if self._unplayed_left == 0:
            self._unplayed_side = 1 - self._unplayed_side
            self._unplayed_left = len(self._level_of)
            self._cursor = self._top
        return song

    play_next = next

    def _raise_count(self, song: str) -> None:
        level = self._level_of.get(song)
        if level is None:
            level = self._floor
            side = self._unplayed_side
            self._unplayed_left += 1
        else:
            side = 0 if song in level.sides[0] else 1
            del level.sides[side][song]

        target = level.higher
        if target is None or target.count != level.count + 1:
            target = self._insert_above(level)
        target.sides[side][song] = None
        self._level_of[song] = target

        if side == self._unplayed_side and target.count > self._cursor.count:
            self._cursor = target
        if level is not self._floor and not level.sides[0] and not level.sides[1]:
            self._unlink(level)

    def _insert_above(self, level: _Level) -> _Level:
        new = _Level(level.count + 1)
        new.lower, new.higher = level, level.higher
        if level.higher is None:
            self._top = new
        else:
            level.higher.lower = new
        level.higher = new
        return new

    def _unlink(self, level: _Level) -> None:
        # A song just moved up from this level, so a higher level exists. The
        # floor is permanent, so a lower level exists too.
        if self._cursor is level:
            self._cursor = level.lower
        level.lower.higher = level.higher
        level.higher.lower = level.lower


class PerUserMusicPlayer:
    """Keep separate frequencies and separate rounds for each user.

    Ties go to the song that first appeared in that user's own batches.
    """

    def __init__(self) -> None:
        self._players: Dict[str, MusicPlayer] = {}

    def ingest(self, user: str, songs: Iterable[str]) -> None:
        """Add one batch of listens to this user's own data.

        Raise ValueError for a bad user or song, and change nothing then.
        """
        batch = _checked_batch(user, songs)
        if batch:
            self._players.setdefault(user, MusicPlayer()).ingest(user, batch)

    def play_next(self, user: str) -> Optional[str]:
        """Return this user's next song, or None if the user has no songs.

        Raise ValueError for a bad user.
        """
        _check_name(user, "user")
        player = self._players.get(user)
        return player.play_next() if player else None
