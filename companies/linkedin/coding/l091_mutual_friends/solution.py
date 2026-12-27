"""l091: mutual friends in a social graph. Standard library only."""
from __future__ import annotations

import heapq
from bisect import bisect_left
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence

Graph = Mapping[int, set[int]]


def _check_id(user: object) -> None:
    if not isinstance(user, int) or isinstance(user, bool) or user < 0:
        raise ValueError(f"a user id must be a non-negative integer, got {user!r}")


def _check_count(name: str, value: object, minimum: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _friends(graph: Graph, user: int) -> set[int]:
    _check_id(user)  # True == 1 as a dictionary key, so check the type first
    if user not in graph:
        raise ValueError(f"unknown user {user}")
    return graph[user]


def build_graph(friendships: Iterable[tuple[int, int]], users: Iterable[int] = ()) -> dict[int, set[int]]:
    """Return a dictionary that maps each user id to the set of that user's friends."""
    graph: dict[int, set[int]] = {}
    for user in users:
        _check_id(user)
        graph.setdefault(user, set())
    for a, b in friendships:
        _check_id(a)
        _check_id(b)
        if a == b:
            raise ValueError(f"user {a} cannot be their own friend")
        graph.setdefault(a, set()).add(b)
        graph.setdefault(b, set()).add(a)
    return graph


def mutual_friends(graph: Graph, a: int, b: int) -> list[int]:
    """Return the users who are friends with both a and b, in increasing id order."""
    # CPython walks the smaller set and looks each id up in the larger one.
    return sorted(_friends(graph, a) & _friends(graph, b))


def count_mutual_friends(graph: Graph, a: int, b: int) -> int:
    """Return the number of users who are friends with both a and b."""
    small, large = sorted((_friends(graph, a), _friends(graph, b)), key=len)
    return sum(1 for user in small if user in large)  # no result set is built


def shared_ids(xs: Sequence[int], ys: Sequence[int]) -> list[int]:
    """Return the ids found in both strictly increasing lists, in increasing order."""
    if len(xs) > len(ys):
        xs, ys = ys, xs
    found: list[int] = []
    start = 0  # everything in ys before this index is smaller than the current x
    for x in xs:
        # Double the step until ys[start + step] reaches x, then search inside that window.
        step = 1
        while start + step < len(ys) and ys[start + step] < x:
            step *= 2
        start = bisect_left(ys, x, start + step // 2, min(start + step + 1, len(ys)))
        if start == len(ys):
            break
        if ys[start] == x:
            found.append(x)
            start += 1
    return found


def friends_of_everyone(graph: Graph, group: Iterable[int]) -> list[int]:
    """Return the users who are friends with every member of the group, in increasing id order."""
    friend_sets = [_friends(graph, user) for user in group]  # validates every member first
    if not friend_sets:
        raise ValueError("the group must not be empty")
    friend_sets.sort(key=len)  # the running result can only shrink, so start small
    common = set(friend_sets[0])  # a copy, so the graph is never changed
    for friends in friend_sets[1:]:
        if not common:
            break
        common &= friends
    return sorted(common)


def mutual_friends_page(
    graph: Graph, a: int, b: int, limit: int, after: int | None = None
) -> tuple[list[int], int | None]:
    """Return up to limit mutual friends above `after`, and the next `after` value or None."""
    _check_count("limit", limit, 1)
    if after is not None:
        _check_id(after)
    common = _friends(graph, a) & _friends(graph, b)
    later = (user for user in common if after is None or user > after)
    best = heapq.nsmallest(limit + 1, later)  # one extra id shows whether more remain
    page = best[:limit]
    return page, page[-1] if len(best) > limit else None


def suggest_friends(graph: Graph, user: int, k: int) -> list[int]:
    """Return up to k non-friends of user, most mutual friends first, then smaller id."""
    _check_count("k", k, 0)
    mine = _friends(graph, user)
    counts: Counter[int] = Counter()
    for friend in mine:
        counts.update(graph[friend])
    ranked = ((-count, other) for other, count in counts.items() if other != user and other not in mine)
    return [other for _, other in heapq.nsmallest(k, ranked)]


def mutual_friends_of_all_pairs(graph: Graph) -> dict[tuple[int, int], list[int]]:
    """Map every friendship (a, b) with a < b to its sorted list of mutual friends."""
    return {(a, b): sorted(graph[a] & graph[b]) for a in graph for b in graph[a] if a < b}
