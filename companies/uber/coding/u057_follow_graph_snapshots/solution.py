"""Follow graph with historical snapshots: base problem and two variants."""
from __future__ import annotations

from bisect import bisect_right


def _check_id(name: str, value: int) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be an integer of at least 0, got {value!r}")


class SocialNetwork:
    """One-way follow relations whose saved versions can still be queried."""

    def __init__(self) -> None:
        """Start with no relations, in version 0."""
        self._version = 0  # the open version, which receives all edits
        self._oldest = 0   # the oldest version that may be queried
        # For each edge, the increasing versions in which its state flipped.
        # Every edge starts absent, so an odd count of flips means "following".
        # Edges without flips are not stored.
        self._flips: dict[tuple[int, int], list[int]] = {}

    def follow(self, followerId: int, followeeId: int) -> None:
        """Make followerId follow followeeId in the current version."""
        self._set_edge(followerId, followeeId, True)

    def unfollow(self, followerId: int, followeeId: int) -> None:
        """Remove the relation in the current version, if it exists."""
        self._set_edge(followerId, followeeId, False)

    def createSnapshot(self) -> int:
        """Save the current version, start the next one, and return the saved id."""
        saved = self._version
        self._version += 1
        return saved

    def isFollowing(self, followerId: int, followeeId: int, snapId: int) -> bool:
        """Return whether followerId followed followeeId in version snapId.

        Raise ValueError when snapId is not an available version.
        """
        _check_id("followerId", followerId)
        _check_id("followeeId", followeeId)
        self._check_version(snapId)
        return self._state_at((followerId, followeeId), snapId)

    def _check_version(self, snapId: int) -> None:
        _check_id("snapId", snapId)
        if not self._oldest <= snapId <= self._version:
            raise ValueError(
                f"snapId must be from {self._oldest} to {self._version}, got {snapId}")

    def _state_at(self, edge: tuple[int, int], version: int) -> bool:
        # Flips made in `version` itself count, so search to the right of ties.
        return bisect_right(self._flips.get(edge, ()), version) % 2 == 1

    def _set_edge(self, follower: int, followee: int, wanted: bool) -> None:
        _check_id("followerId", follower)
        _check_id("followeeId", followee)
        if follower == followee:
            raise ValueError("a user cannot follow or unfollow themselves")
        edge = (follower, followee)
        flips = self._flips.get(edge, [])
        if (len(flips) % 2 == 1) == wanted:
            return  # the edge is already in the wanted state
        if flips and flips[-1] == self._version:
            # A second flip in one version cancels the first one.
            flips.pop()
            if not flips:
                del self._flips[edge]
        else:
            flips.append(self._version)
            self._flips[edge] = flips


class SocialNetworkWithLists(SocialNetwork):
    """Variant 1: also list the relations of one user in any version."""

    def __init__(self) -> None:
        """Start with no relations, in version 0."""
        super().__init__()
        # Neighbours whose edge has at least one stored flip.
        self._followees: dict[int, set[int]] = {}
        self._followers: dict[int, set[int]] = {}

    def getFollowing(self, userId: int, snapId: int) -> list[int]:
        """Return the sorted ids that userId followed in version snapId."""
        _check_id("userId", userId)
        self._check_version(snapId)
        return sorted(other for other in self._followees.get(userId, ())
                      if self._state_at((userId, other), snapId))

    def getFollowers(self, userId: int, snapId: int) -> list[int]:
        """Return the sorted ids that followed userId in version snapId."""
        _check_id("userId", userId)
        self._check_version(snapId)
        return sorted(other for other in self._followers.get(userId, ())
                      if self._state_at((other, userId), snapId))

    def _set_edge(self, follower: int, followee: int, wanted: bool) -> None:
        super()._set_edge(follower, followee, wanted)
        # Keep both indexes equal to the set of edges that have a history.
        if (follower, followee) in self._flips:
            self._followees.setdefault(follower, set()).add(followee)
            self._followers.setdefault(followee, set()).add(follower)
        else:
            self._remove(self._followees, follower, followee)
            self._remove(self._followers, followee, follower)

    @staticmethod
    def _remove(index: dict[int, set[int]], key: int, member: int) -> None:
        members = index.get(key)
        if members is not None:
            members.discard(member)
            if not members:
                del index[key]


class SocialNetworkWithRetention(SocialNetwork):
    """Variant 2: also forget versions that are no longer needed."""

    def dropSnapshotsBefore(self, snapId: int) -> None:
        """Make every version below snapId unavailable.

        Versions from snapId onward keep their answers and their ids. A snapId
        at or below the oldest available version changes nothing. Raise
        ValueError when snapId is negative or above the current version.
        """
        _check_id("snapId", snapId)
        if snapId > self._version:
            raise ValueError(f"snapId must be at most {self._version}, got {snapId}")
        if snapId <= self._oldest:
            return
        self._oldest = snapId
        kept: dict[tuple[int, int], list[int]] = {}
        for edge, flips in self._flips.items():
            seen = bisect_right(flips, snapId)
            # Remove an even number of flips, so that parity keeps its meaning.
            # If the edge is on at snapId, the flip that turned it on must stay.
            remaining = flips[seen - seen % 2:]
            if remaining:
                kept[edge] = remaining
        self._flips = kept
