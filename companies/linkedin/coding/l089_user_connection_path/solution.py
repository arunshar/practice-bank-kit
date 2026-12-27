"""l089: shortest chain of friends between two users of a social network.

A user is a non-empty string. A friendship is a pair of users and is mutual.
"""

from __future__ import annotations

from collections import deque
from typing import Callable, Iterable, Optional

Friendship = tuple[str, str]


def _check_user(user: object) -> None:
    if not isinstance(user, str) or not user:
        raise ValueError(f"user name {user!r} is not a non-empty string")


def _friend_map(friendships: Iterable[Friendship]) -> dict[str, set[str]]:
    """Map each user to the set of friends. Sets drop repeated pairs."""
    friends: dict[str, set[str]] = {}
    for pair in friendships:
        # A two-letter string would otherwise unpack into two names.
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise ValueError(f"friendship {pair!r} is not a pair")
        a, b = pair
        _check_user(a)
        _check_user(b)
        friends.setdefault(a, set()).add(b)
        friends.setdefault(b, set()).add(a)
    return friends


def _chain_to(parent: dict[str, Optional[str]], user: Optional[str]) -> list[str]:
    """Return user, its parent, the parent's parent and so on up to the root."""
    chain = []
    while user is not None:
        chain.append(user)
        user = parent[user]
    return chain


def _meet_in_middle(
    get_friends: Callable[[str], Iterable[str]],
    user_a: str,
    user_b: str,
    max_links: Optional[int],
) -> list[str]:
    """Search from both ends, one full level at a time, smaller frontier first."""
    if user_a == user_b:
        return [user_a]
    # parent maps double as visited sets. The root of each side has no parent.
    parent_a: dict[str, Optional[str]] = {user_a: None}
    parent_b: dict[str, Optional[str]] = {user_b: None}
    frontier_a, frontier_b = [user_a], [user_b]
    depth = 0  # levels finished on both sides together
    while frontier_a and frontier_b:
        # Any chain not yet found has at least depth + 1 links.
        if max_links is not None and depth >= max_links:
            return []
        # On a tie the sides take turns, so a side with no way out is noticed.
        size_a, size_b = len(frontier_a), len(frontier_b)
        from_a = size_a < size_b or (size_a == size_b and depth % 2 == 0)
        frontier = frontier_a if from_a else frontier_b
        mine, other = (parent_a, parent_b) if from_a else (parent_b, parent_a)
        next_frontier = []
        for user in frontier:
            for friend in get_friends(user):
                _check_user(friend)
                if friend in mine:
                    continue
                if friend in other:  # the first meeting is already shortest
                    near = _chain_to(mine, user)[::-1]  # root of this side .. user
                    far = _chain_to(other, friend)      # friend .. other root
                    path = near + far
                    return path if from_a else path[::-1]
                mine[friend] = user
                next_frontier.append(friend)
        if from_a:
            frontier_a = next_frontier
        else:
            frontier_b = next_frontier
        depth += 1
    return []  # one side ran out of new users


# ---------------------------------------------------------------- base problem

def connection_path(
    friendships: Iterable[Friendship], user_a: str, user_b: str
) -> list[str]:
    """Return a chain of friends from user_a to user_b with the fewest links.

    Both endpoints are included. Any chain with the fewest links is correct.
    Return [user_a] when the two users are the same, and [] when no chain
    exists. Raise ValueError for a bad user name or a friendship that is not a
    pair.
    """
    _check_user(user_a)
    _check_user(user_b)
    friends = _friend_map(friendships)
    return _meet_in_middle(lambda u: friends.get(u, ()), user_a, user_b, None)


# ------------------------------------------------------------------- variant 1

def degrees_of_separation(
    friendships: Iterable[Friendship], user_a: str, user_b: str
) -> int:
    """Return the number of links in a shortest chain from user_a to user_b.

    Return 0 for the same user and -1 when no chain exists. Raise ValueError
    for a bad user name or a friendship that is not a pair.
    """
    return len(connection_path(friendships, user_a, user_b)) - 1


# ------------------------------------------------------------------- variant 2

def connection_path_by_lookup(
    get_friends: Callable[[str], Iterable[str]],
    user_a: str,
    user_b: str,
    max_links: Optional[int] = None,
) -> list[str]:
    """Return a shortest chain when friend lists are fetched one user at a time.

    get_friends(user) returns the friends of user, and links are mutual. No
    user is fetched twice in one call. Return [user_a] for the same user, and
    [] when no chain exists or every chain has more than max_links links.
    Raise ValueError for a bad user name, or when max_links is neither None
    nor an integer that is 0 or more.
    """
    _check_user(user_a)
    _check_user(user_b)
    if max_links is not None and (
        not isinstance(max_links, int) or isinstance(max_links, bool) or max_links < 0
    ):
        raise ValueError(f"max_links {max_links!r} is not None or an integer >= 0")
    return _meet_in_middle(get_friends, user_a, user_b, max_links)


# ------------------------------------------------------------------- variant 3

def all_connection_paths(
    friendships: Iterable[Friendship], user_a: str, user_b: str
) -> list[list[str]]:
    """Return every chain with the fewest links, sorted in list order.

    Each chain appears once. Return [] when no chain exists, and [[user_a]]
    when the two users are the same. Raise ValueError for a bad user name or a
    friendship that is not a pair.
    """
    _check_user(user_a)
    _check_user(user_b)
    friends = _friend_map(friendships)
    if user_a == user_b:
        return [[user_a]]

    # Count the links from every user to user_b.
    remaining = {user_b: 0}
    queue = deque([user_b])
    while queue:
        user = queue.popleft()
        for friend in friends.get(user, ()):
            if friend not in remaining:
                remaining[friend] = remaining[user] + 1
                queue.append(friend)
    if user_a not in remaining:
        return []

    closer: dict[str, list[str]] = {}  # sorted once per user, then reused

    def choices(user: str) -> list[str]:
        # Only friends one link closer. Reverse order suits pop() below.
        if user not in closer:
            closer[user] = sorted(
                (f for f in friends[user] if remaining[f] == remaining[user] - 1),
                reverse=True,
            )
        return closer[user].copy()

    results: list[list[str]] = []
    path = [user_a]
    pending = [choices(user_a)]  # untried next users, per position
    while path:
        if pending[-1]:
            nxt = pending[-1].pop()
            path.append(nxt)
            pending.append(choices(nxt))
            if nxt == user_b:
                results.append(path.copy())
        else:
            path.pop()
            pending.pop()
    return results
