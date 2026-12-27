"""Two-hop connections in a friendship network. Standard library only.

A friendship goes both ways. User ids are non-empty strings, and results are
ordered by Python's string comparison.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from heapq import nsmallest

Pair = tuple[str, str]


def _check_id(user: object) -> None:
    if not isinstance(user, str) or not user:
        raise ValueError(f"a user id must be a non-empty string, got {user!r}")


def _check_count(name: str, value: object, minimum: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _clean(friendships: Iterable[Pair]) -> list[Pair]:
    """Validate every pair and drop the pairs that name one user twice."""
    pairs: list[Pair] = []
    for pair in friendships:
        # The type test matters: the string "ab" would otherwise unpack into "a" and "b".
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise ValueError(f"a friendship must be a pair, got {pair!r}")
        a, b = pair
        _check_id(a)
        _check_id(b)
        if a != b:
            pairs.append((a, b))
    return pairs


def _friends_of(pairs: Sequence[Pair], user: str) -> set[str]:
    friends: set[str] = set()
    for a, b in pairs:
        if a == user:
            friends.add(b)
        elif b == user:
            friends.add(a)
    return friends


def _adjacency(pairs: Sequence[Pair]) -> dict[str, set[str]]:
    graph: dict[str, set[str]] = {}
    for a, b in pairs:
        graph.setdefault(a, set()).add(b)
        graph.setdefault(b, set()).add(a)
    return graph


# ---------------------------------------------------------------- Base problem

def two_hop_connections(friendships: Iterable[Pair], user: str) -> list[str]:
    """Return, in ascending order, everyone exactly two steps from user."""
    _check_id(user)
    pairs = _clean(friendships)
    # Pass 1 finds the friends. Pass 2 finds who those friends touch.
    friends = _friends_of(pairs, user)
    found: set[str] = set()
    for a, b in pairs:
        if a in friends:
            found.add(b)
        if b in friends:
            found.add(a)
    found -= friends
    found.discard(user)
    return sorted(found)


# ---------------------------------------------------------------- Variants 1 to 3

def connections_within_two_hops(friendships: Iterable[Pair], user: str) -> list[str]:
    """Return, in ascending order, everyone one or two steps from user."""
    _check_id(user)
    pairs = _clean(friendships)
    friends = _friends_of(pairs, user)
    return sorted(friends.union(two_hop_connections(pairs, user)))


def ranked_two_hop_connections(
    friendships: Iterable[Pair], user: str, limit: int | None = None
) -> list[tuple[str, int]]:
    """Return (person, shared friend count) pairs, largest count first and then by id."""
    _check_id(user)
    if limit is not None:
        _check_count("limit", limit, 0)
    graph = _adjacency(_clean(friendships))  # sets make a repeated pair count once
    friends = graph.get(user, set())
    shared: Counter[str] = Counter()
    for friend in friends:
        shared.update(graph[friend])
    del shared[user]  # Counter ignores a missing key here
    for friend in friends:
        del shared[friend]

    def order(item: tuple[str, int]) -> tuple[int, str]:
        return -item[1], item[0]

    if limit is None:
        return sorted(shared.items(), key=order)
    return nsmallest(limit, shared.items(), key=order)


def connections_at_distance(friendships: Iterable[Pair], user: str, hops: int) -> list[str]:
    """Return, in ascending order, everyone whose shortest chain to user has exactly hops steps."""
    _check_id(user)
    _check_count("hops", hops, 0)
    graph = _adjacency(_clean(friendships))
    seen = {user}
    layer = {user}
    for _ in range(hops):
        layer = {other for person in layer for other in graph.get(person, ())} - seen
        if not layer:
            break  # no later layer can hold anyone
        seen |= layer
    return sorted(layer)


# ---------------------------------------------------------------- Variant 4

class FriendNetwork:
    """A friendship network that accepts changes between queries."""

    def __init__(self) -> None:
        self._friends: dict[str, set[str]] = {}

    def add_friendship(self, a: str, b: str) -> bool:
        """Record that a and b are friends, and return whether the network changed."""
        _check_id(a)
        _check_id(b)
        if a == b or b in self._friends.get(a, ()):
            return False
        self._friends.setdefault(a, set()).add(b)
        self._friends.setdefault(b, set()).add(a)
        return True

    def remove_friendship(self, a: str, b: str) -> bool:
        """End the friendship of a and b, and return whether the network changed."""
        _check_id(a)
        _check_id(b)
        if b not in self._friends.get(a, ()):
            return False
        self._friends[a].remove(b)
        self._friends[b].remove(a)
        return True

    def two_hop_connections(self, user: str) -> list[str]:
        """Return, in ascending order, everyone exactly two steps from user."""
        _check_id(user)
        friends = self._friends.get(user, set())
        found: set[str] = set()
        for friend in friends:
            found |= self._friends[friend]
        found -= friends
        found.discard(user)
        return sorted(found)


# ---------------------------------------------------------------- Variant 5

def two_hop_from_service(
    fetch_friend_lists: Callable[[list[str]], dict[str, list[str]]], user: str, batch_size: int
) -> list[str]:
    """Return the two-step result when friend lists come from a batched service."""
    _check_id(user)
    _check_count("batch_size", batch_size, 1)
    friends = set(fetch_friend_lists([user]).get(user, ()))
    friends.discard(user)  # the user's list was already requested
    wanted = sorted(friends)
    found: set[str] = set()
    for start in range(0, len(wanted), batch_size):
        batch = wanted[start:start + batch_size]
        reply = fetch_friend_lists(batch)
        for friend in batch:
            found.update(reply.get(friend, ()))
    found -= friends
    found.discard(user)
    return sorted(found)
