"""Social network follow graph: timestamped queries, snapshots and recommendations.

FollowGraph keeps a time-ordered event list per (follower, followee) pair and answers
each point-in-time question with a binary search. recommend() visits every follow of
every followee once, then picks the best k with a bounded heap.

SocialNetwork hands out fully copied snapshots. LargeSocialNetwork uses copy-on-write,
so taking a snapshot costs time per user and not per follow. ConcurrentSocialNetwork
adds a lock around the copy-on-write version.
"""

from __future__ import annotations

import heapq
import threading
from bisect import bisect_right, insort
from collections import defaultdict
from collections.abc import Sequence


def _validate_id(user_id: str) -> None:
    if not isinstance(user_id, str) or not user_id:
        raise ValueError("user id must be a non-empty string")


def _validate_time(t: int) -> None:
    if isinstance(t, bool) or not isinstance(t, int):
        raise ValueError("time must be an integer")


def _validate_limit(k: int) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or k < 0:
        raise ValueError("limit must be a non-negative integer")


class _Timeline:
    """Sorted follow and unfollow events for one (follower, followee) pair."""

    __slots__ = ("events",)

    def __init__(self) -> None:
        self.events: list[tuple[int, bool]] = []  # (time, is_follow)

    def add(self, t: int, is_follow: bool) -> None:
        """Insert an event at its own time, whatever the call order."""
        insort(self.events, (t, is_follow))

    def active_since(self, t: int) -> int | None:
        """Return the time of the follow in force at t, or None when there is none."""
        i = bisect_right(self.events, (t, True))
        if i == 0:
            return None
        time, is_follow = self.events[i - 1]
        return time if is_follow else None


class FollowGraph:
    """Directed follow graph that can be queried at any point in time."""

    def __init__(self) -> None:
        self._following: dict[str, dict[str, _Timeline]] = {}
        self._followers: dict[str, dict[str, _Timeline]] = {}

    def update(self, follower: str, followee: str, t: int) -> None:
        """Record that follower starts to follow followee at time t."""
        self._add_event(follower, followee, t, True)

    def unfollow(self, follower: str, followee: str, t: int) -> None:
        """Record that follower stops following followee at time t."""
        self._add_event(follower, followee, t, False)

    def _add_event(self, follower: str, followee: str, t: int, is_follow: bool) -> None:
        _validate_id(follower)
        _validate_id(followee)
        _validate_time(t)
        if follower == followee:
            return
        timeline = self._following.get(follower, {}).get(followee)
        if timeline is None:
            timeline = _Timeline()
            self._following.setdefault(follower, {})[followee] = timeline
            self._followers.setdefault(followee, {})[follower] = timeline
        timeline.add(t, is_follow)

    def check(self, follower: str, followee: str, t: int) -> bool:
        """Return whether follower follows followee at time t."""
        _validate_time(t)
        timeline = self._following.get(follower, {}).get(followee)
        return timeline is not None and timeline.active_since(t) is not None

    def get_following(self, user_id: str, t: int) -> list[str]:
        """Return the users that user_id follows at time t, sorted by id."""
        _validate_time(t)
        timelines = self._following.get(user_id, {})
        return sorted(u for u, line in timelines.items() if line.active_since(t) is not None)

    def get_followers(self, user_id: str, t: int) -> list[str]:
        """Return the users that follow user_id at time t, sorted by id."""
        _validate_time(t)
        timelines = self._followers.get(user_id, {})
        return sorted(u for u, line in timelines.items() if line.active_since(t) is not None)

    def recommend(self, user_id: str, t: int, k: int) -> list[str]:
        """Return up to k suggestions, ranked by path count, then recency, then id."""
        _validate_time(t)
        _validate_limit(k)
        following = self.get_following(user_id, t)
        paths: dict[str, int] = defaultdict(int)
        latest: dict[str, int] = {}
        for middle in following:
            for candidate, timeline in self._following.get(middle, {}).items():
                since = timeline.active_since(t)
                if since is None or candidate == user_id or candidate in following:
                    continue
                paths[candidate] += 1
                latest[candidate] = max(since, latest.get(candidate, since))
        return heapq.nsmallest(k, paths, key=lambda c: (-paths[c], -latest[c], c))


class Snapshot:
    """Read-only view of the follow relations at one moment."""

    def __init__(self, following: dict[str, set[str]], followers: dict[str, set[str]]) -> None:
        self._following = following
        self._followers = followers

    def _require_user(self, user_id: str) -> None:
        if user_id not in self._following:
            raise ValueError(f"unknown user: {user_id!r}")

    def is_following(self, follower: str, followee: str) -> bool:
        """Return whether follower followed followee when the snapshot was taken."""
        return followee in self._following.get(follower, ())

    def get_following(self, user_id: str) -> list[str]:
        """Return the users that user_id follows, sorted by id."""
        self._require_user(user_id)
        return sorted(self._following[user_id])

    def get_followers(self, user_id: str) -> list[str]:
        """Return the users that follow user_id, sorted by id."""
        self._require_user(user_id)
        return sorted(self._followers[user_id])

    def recommend(self, user_id: str, k: int) -> list[str]:
        """Return up to k suggestions, ranked by path count, then id."""
        self._require_user(user_id)
        _validate_limit(k)
        direct = self._following[user_id]
        paths: dict[str, int] = defaultdict(int)
        for middle in direct:
            for candidate in self._following[middle]:
                if candidate != user_id and candidate not in direct:
                    paths[candidate] += 1
        return heapq.nsmallest(k, paths, key=lambda c: (-paths[c], c))


class SocialNetwork:
    """Follow graph whose snapshots are full copies."""

    def __init__(self) -> None:
        self._following: dict[str, set[str]] = {}
        self._followers: dict[str, set[str]] = {}

    def add_user(self, user_id: str) -> None:
        """Register a user. Raise ValueError when the id is taken or invalid."""
        _validate_id(user_id)
        if user_id in self._following:
            raise ValueError(f"user already exists: {user_id!r}")
        self._following[user_id] = set()
        self._followers[user_id] = set()

    def _require_users(self, *user_ids: str) -> None:
        for user_id in user_ids:
            if user_id not in self._following:
                raise ValueError(f"unknown user: {user_id!r}")

    def follow(self, follower: str, followee: str) -> None:
        """Record a follow. Self-follows and repeated follows do nothing."""
        self._require_users(follower, followee)
        if follower == followee:
            return
        self._following[follower].add(followee)
        self._followers[followee].add(follower)

    def create_snapshot(self) -> Snapshot:
        """Return a snapshot that later calls cannot change."""
        return Snapshot(
            {user: set(users) for user, users in self._following.items()},
            {user: set(users) for user, users in self._followers.items()},
        )


class LargeSocialNetwork(SocialNetwork):
    """Follow graph with copy-on-write snapshots for large, busy networks."""

    def __init__(self) -> None:
        super().__init__()
        # Users whose sets are private to the live network and safe to change in place.
        self._private: set[str] = set()

    def add_user(self, user_id: str) -> None:
        """Register a user. Raise ValueError when the id is taken or invalid."""
        super().add_user(user_id)
        self._private.add(user_id)

    def follow(self, follower: str, followee: str) -> None:
        """Record a follow, first copying sets that a snapshot still shares."""
        self._require_users(follower, followee)
        if follower == followee or followee in self._following[follower]:
            return
        if follower not in self._private:
            self._following[follower] = set(self._following[follower])
            self._followers[followee] = set(self._followers[followee])
            self._private.add(follower)
        self._following[follower].add(followee)
        self._followers[followee].add(follower)

    def create_snapshot(self) -> Snapshot:
        """Return a snapshot that shares its inner sets with the live network."""
        self._private.clear()
        return Snapshot(dict(self._following), dict(self._followers))


class ConcurrentSocialNetwork:
    """Thread-safe network. Snapshots need no lock once they are created."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._network = LargeSocialNetwork()

    def add_user(self, user_id: str) -> None:
        """Register a user. Raise ValueError when the id is taken or invalid."""
        with self._lock:
            self._network.add_user(user_id)

    def follow(self, follower: str, followee: str) -> None:
        """Record a follow. Raise ValueError when a user is missing."""
        with self._lock:
            self._network.follow(follower, followee)

    def create_snapshot(self) -> Snapshot:
        """Return a consistent snapshot of the network."""
        with self._lock:
            return self._network.create_snapshot()


def recommend_by_distance(snapshot: Snapshot, user_id: str, k: int, max_hops: int) -> list[str]:
    """Return up to k users at 2 to max_hops steps, nearest first, then by path count and id."""
    _validate_limit(k)
    if max_hops < 2:
        raise ValueError("max_hops must be at least 2")
    frontier = snapshot.get_following(user_id)
    visited = {user_id, *frontier}
    result: list[str] = []
    hops = 1
    while frontier and hops < max_hops and len(result) < k:
        paths: dict[str, int] = defaultdict(int)
        for middle in frontier:
            for candidate in snapshot.get_following(middle):
                if candidate not in visited:
                    paths[candidate] += 1
        ranked = heapq.nsmallest(k - len(result), paths, key=lambda c: (-paths[c], c))
        result.extend(ranked)
        visited.update(paths)
        frontier = list(paths)
        hops += 1
    return result


def latest_posts(streams: Sequence[Sequence[tuple[int, int]]], n: int) -> list[int]:
    """Return the ids of the n newest posts across all streams, newest first."""
    _validate_limit(n)
    heap: list[tuple[int, int, int, int]] = []
    for index, stream in enumerate(streams):
        if stream:
            time, post_id = stream[-1]
            heap.append((-time, -post_id, index, len(stream) - 1))
    heapq.heapify(heap)
    newest: list[int] = []
    while heap and len(newest) < n:
        _, negative_id, index, position = heapq.heappop(heap)
        newest.append(-negative_id)
        if position > 0:
            time, post_id = streams[index][position - 1]
            heapq.heappush(heap, (-time, -post_id, index, position - 1))
    return newest
