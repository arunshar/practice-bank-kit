"""o002: Social network follow graph with timestamps, snapshots and recommendations."""

from __future__ import annotations

import heapq
import threading
from bisect import bisect_right
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence


def _check_id(user_id: str) -> None:
    if not isinstance(user_id, str) or not user_id:
        raise ValueError("a user id must be a non-empty string")


def _check_time(t: int) -> None:
    if not isinstance(t, int) or isinstance(t, bool):
        raise ValueError("a time must be an integer")


def _check_count(k: int) -> None:
    if not isinstance(k, int) or isinstance(k, bool) or k < 0:
        raise ValueError("the requested number of results must be an integer of at least 0")


class _EdgeHistory:
    """All events of one (follower, followee) pair, kept sorted by time."""

    __slots__ = ("times", "states")

    def __init__(self) -> None:
        self.times: list[int] = []
        self.states: list[bool] = []  # True for follow, False for unfollow

    def record(self, t: int, state: bool) -> None:
        # bisect_right puts a later call after earlier calls with the same time,
        # so the later call decides the state at that time.
        i = bisect_right(self.times, t)
        self.times.insert(i, t)
        self.states.insert(i, state)

    def followed_since(self, t: int) -> int | None:
        """Time of the last event at or before t if it is a follow, else None."""
        i = bisect_right(self.times, t) - 1
        if i >= 0 and self.states[i]:
            return self.times[i]
        return None


class FollowGraph:
    """Base problem. A follow graph whose queries name a point in time."""

    def __init__(self) -> None:
        # Both maps point at the same history object: out[a][b] is incoming[b][a].
        self._out: dict[str, dict[str, _EdgeHistory]] = {}
        self._incoming: dict[str, dict[str, _EdgeHistory]] = {}

    def update(self, follower: str, followee: str, t: int) -> None:
        """Record that follower begins to follow followee at time t. Return None."""
        self._record(follower, followee, t, True)

    def unfollow(self, follower: str, followee: str, t: int) -> None:
        """Record that follower stops following followee at time t. Return None."""
        self._record(follower, followee, t, False)

    def _record(self, follower: str, followee: str, t: int, state: bool) -> None:
        _check_id(follower)
        _check_id(followee)
        _check_time(t)
        if follower == followee:
            return
        history = self._out.setdefault(follower, {}).get(followee)
        if history is None:
            history = _EdgeHistory()
            self._out[follower][followee] = history
            self._incoming.setdefault(followee, {})[follower] = history
        history.record(t, state)

    def check(self, follower: str, followee: str, t: int) -> bool:
        """Return True when follower follows followee at time t."""
        _check_time(t)
        history = self._out.get(follower, {}).get(followee)
        return history is not None and history.followed_since(t) is not None

    @staticmethod
    def _active(edges: Mapping[str, _EdgeHistory], t: int) -> list[str]:
        return [u for u, h in edges.items() if h.followed_since(t) is not None]

    def get_following(self, user_id: str, t: int) -> list[str]:
        """Return the users that user_id follows at time t, in increasing id order."""
        _check_time(t)
        return sorted(self._active(self._out.get(user_id, {}), t))

    def get_followers(self, user_id: str, t: int) -> list[str]:
        """Return the users that follow user_id at time t, in increasing id order."""
        _check_time(t)
        return sorted(self._active(self._incoming.get(user_id, {}), t))

    def recommend(self, user_id: str, t: int, k: int) -> list[str]:
        """Return up to k suggested users for user_id at time t, best first."""
        _check_time(t)
        _check_count(k)
        followees = set(self._active(self._out.get(user_id, {}), t))
        count: Counter[str] = Counter()
        newest: dict[str, int] = {}
        for middle in followees:
            for candidate, history in self._out.get(middle, {}).items():
                if candidate == user_id or candidate in followees:
                    continue
                since = history.followed_since(t)
                if since is None:
                    continue
                count[candidate] += 1
                newest[candidate] = max(newest.get(candidate, since), since)
        return heapq.nsmallest(k, count, key=lambda c: (-count[c], -newest[c], c))


class Snapshot:
    """Variant 1. The follow relations as they were at one moment."""

    _following: dict[str, set[str]]
    _followers: dict[str, set[str]]

    @classmethod
    def _copying(cls, following: Mapping[str, Iterable[str]]) -> Snapshot:
        """Build a snapshot from the live sets without sharing any of them."""
        # Copy every inner set. dict(following) alone would share them.
        copied = {u: set(f) for u, f in following.items()}
        followers: dict[str, set[str]] = {u: set() for u in copied}
        for follower, followees in copied.items():
            for followee in followees:
                followers[followee].add(follower)
        return cls._sharing(copied, followers)

    @classmethod
    def _sharing(cls, following: dict[str, set[str]], followers: dict[str, set[str]]) -> Snapshot:
        """Wrap sets that the caller promises never to change again."""
        snapshot = cls()
        snapshot._following = following
        snapshot._followers = followers
        return snapshot

    def _require(self, user_id: str) -> None:
        if user_id not in self._following:
            raise ValueError(f"unknown user in this snapshot: {user_id!r}")

    def is_following(self, follower: str, followee: str) -> bool:
        """Return True when follower followed followee at the moment of the snapshot."""
        return followee in self._following.get(follower, ())

    def get_following(self, user_id: str) -> list[str]:
        """Return the users that user_id follows, in increasing id order."""
        self._require(user_id)
        return sorted(self._following[user_id])

    def get_followers(self, user_id: str) -> list[str]:
        """Return the users that follow user_id, in increasing id order."""
        self._require(user_id)
        return sorted(self._followers[user_id])

    def recommend(self, user_id: str, k: int) -> list[str]:
        """Return up to k suggested users for user_id, best first."""
        self._require(user_id)
        _check_count(k)
        followees = self._following[user_id]
        count: Counter[str] = Counter()
        for middle in followees:
            count.update(self._following[middle])
        for excluded in (user_id, *followees):
            count.pop(excluded, None)
        return heapq.nsmallest(k, count, key=lambda c: (-count[c], c))


class SocialNetwork:
    """Variant 1. A follow graph that can hand out snapshots of itself."""

    def __init__(self) -> None:
        self._following: dict[str, set[str]] = {}

    def add_user(self, user_id: str) -> None:
        """Add a user. Return None, or raise ValueError when the user exists."""
        _check_id(user_id)
        if user_id in self._following:
            raise ValueError(f"user already exists: {user_id!r}")
        self._following[user_id] = set()

    def follow(self, follower: str, followee: str) -> None:
        """Record a follow. Return None, or raise ValueError when a user is missing."""
        for user in (follower, followee):
            if user not in self._following:
                raise ValueError(f"unknown user: {user!r}")
        if follower != followee:
            self._following[follower].add(followee)

    def create_snapshot(self) -> Snapshot:
        """Return a Snapshot that no later call can change."""
        return Snapshot._copying(self._following)


class LargeSocialNetwork:
    """Variant 2. The SocialNetwork interface for large graphs and frequent snapshots."""

    def __init__(self) -> None:
        self._following: dict[str, set[str]] = {}
        self._followers: dict[str, set[str]] = {}
        # Users whose set was created or copied after the latest snapshot.
        # Only these sets may be changed in place.
        self._own_following: set[str] = set()
        self._own_followers: set[str] = set()

    def add_user(self, user_id: str) -> None:
        """Add a user. Return None, or raise ValueError when the user exists."""
        _check_id(user_id)
        if user_id in self._following:
            raise ValueError(f"user already exists: {user_id!r}")
        self._following[user_id] = set()
        self._followers[user_id] = set()
        self._own_following.add(user_id)
        self._own_followers.add(user_id)

    @staticmethod
    def _add(sets: dict[str, set[str]], owned: set[str], key: str, value: str) -> None:
        if key not in owned:  # a snapshot may still read this set, so replace it
            sets[key] = set(sets[key])
            owned.add(key)
        sets[key].add(value)

    def follow(self, follower: str, followee: str) -> None:
        """Record a follow. Return None, or raise ValueError when a user is missing."""
        for user in (follower, followee):
            if user not in self._following:
                raise ValueError(f"unknown user: {user!r}")
        if follower == followee or followee in self._following[follower]:
            return
        self._add(self._following, self._own_following, follower, followee)
        self._add(self._followers, self._own_followers, followee, follower)

    def create_snapshot(self) -> Snapshot:
        """Return a Snapshot that no later call can change."""
        self._own_following.clear()
        self._own_followers.clear()
        return Snapshot._sharing(dict(self._following), dict(self._followers))


class ConcurrentSocialNetwork:
    """Follow-up 3. The SocialNetwork interface, safe to call from many threads."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._network = LargeSocialNetwork()

    def add_user(self, user_id: str) -> None:
        """Add a user. Return None, or raise ValueError when the user exists."""
        with self._lock:
            self._network.add_user(user_id)

    def follow(self, follower: str, followee: str) -> None:
        """Record a follow. Return None, or raise ValueError when a user is missing."""
        with self._lock:
            self._network.follow(follower, followee)

    def create_snapshot(self) -> Snapshot:
        """Return a Snapshot that no later call can change."""
        with self._lock:
            return self._network.create_snapshot()


def recommend_by_distance(snapshot: Snapshot, user_id: str, k: int, max_hops: int) -> list[str]:
    """Follow-up 4. Return up to k users at 2 to max_hops steps, best first."""
    _check_count(k)
    if max_hops < 2:
        raise ValueError("max_hops must be at least 2")
    level = snapshot.get_following(user_id)
    seen = {user_id, *level}
    result: list[str] = []
    for _ in range(2, max_hops + 1):
        if not level or len(result) >= k:
            break
        count: Counter[str] = Counter()
        for middle in level:
            count.update(c for c in snapshot.get_following(middle) if c not in seen)
        result += heapq.nsmallest(k - len(result), count, key=lambda c: (-count[c], c))
        level = list(count)
        seen.update(level)
    return result


def latest_posts(streams: Sequence[Sequence[tuple[int, int]]], n: int) -> list[int]:
    """Variant 3. Return the ids of the n newest posts over all streams, newest first."""
    _check_count(n)
    # Each heap entry is the newest unread post of one stream, negated for a min-heap.
    heap = [(-s[-1][0], -s[-1][1], i, len(s) - 1) for i, s in enumerate(streams) if s]
    heapq.heapify(heap)
    result: list[int] = []
    while heap and len(result) < n:
        _, negative_id, i, position = heap[0]
        result.append(-negative_id)
        if position:
            time, post_id = streams[i][position - 1]
            heapq.heapreplace(heap, (-time, -post_id, i, position - 1))
        else:
            heapq.heappop(heap)
    return result
