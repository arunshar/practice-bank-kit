"""Group users by their most recent movies, plus variants and the pair follow-up."""

import sys
from collections import Counter, defaultdict, deque
from itertools import combinations
from typing import Callable, Hashable, Sequence

UserRow = Sequence[Hashable]  # [user_id, oldest_movie, ..., newest_movie]


def _check_int(name: str, value: int, minimum: int) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")


def _check_user_id(user_id: Hashable) -> None:
    if not isinstance(user_id, str):
        raise ValueError("a user id must be a string")


def _check_rows(users: Sequence[UserRow]) -> None:
    seen: set[str] = set()
    for row in users:
        if not isinstance(row, (list, tuple)) or not row:
            raise ValueError("each row must be a list or tuple that starts with a user id")
        _check_user_id(row[0])
        if row[0] in seen:
            raise ValueError(f"duplicate user id: {row[0]!r}")
        seen.add(row[0])


def _window(row: UserRow, k: int) -> UserRow:
    """Return the last k movies. Index 0 is the user id, so never start before 1."""
    return row[max(1, len(row) - k):]


def _last_distinct(row: UserRow, k: int) -> frozenset:
    """Walk back from the newest view until k different movies are found."""
    found: set[Hashable] = set()
    for i in range(len(row) - 1, 0, -1):
        found.add(row[i])
        if len(found) == k:
            break
    return frozenset(found)


def _group_by_key(
    users: Sequence[UserRow], k: int, make_key: Callable[[UserRow, int], Hashable]
) -> list[tuple[str, ...]]:
    _check_int("k", k, 1)
    _check_rows(users)
    groups: dict[Hashable, list[str]] = defaultdict(list)
    for row in users:
        groups[make_key(row, k)].append(row[0])
    # A dict keeps insertion order, so groups come out by first member.
    return [tuple(sorted(group)) for group in groups.values()]


def group_users_by_last_k_movies(users: Sequence[UserRow], k: int) -> list[tuple[str, ...]]:
    """Return groups of users whose last k movies form the same set.

    Each row is [user_id, oldest movie, ..., newest movie]. Ids inside a group
    are in lexicographic order. Groups are ordered by their first member in
    the input. A user with fewer than k movies is compared on all of them.
    Raise ValueError for an invalid k, an invalid row or a repeated user id.
    """
    return _group_by_key(users, k, lambda row, size: frozenset(_window(row, size)))


def group_users_counting_repeats(users: Sequence[UserRow], k: int) -> list[tuple[str, ...]]:
    """Return groups of users whose last k views hold the same movies equally often.

    The input, the output order and the errors are the same as in
    group_users_by_last_k_movies.
    """
    return _group_by_key(
        users, k, lambda row, size: frozenset(Counter(_window(row, size)).items())
    )


def group_users_by_last_k_distinct_movies(
    users: Sequence[UserRow], k: int
) -> list[tuple[str, ...]]:
    """Return groups of users whose k most recent different movies are the same.

    A rewatch does not use up one of the k places. The input, the output order
    and the errors are the same as in group_users_by_last_k_movies.
    """
    return _group_by_key(users, k, _last_distinct)


def pairs_with_shared_movies(
    users: Sequence[UserRow], k: int, m: int
) -> list[tuple[str, str]]:
    """Return all pairs of users whose last k movies share at least m movies.

    A repeated movie counts once. Each pair has the smaller id first, and the
    list is sorted. m = 0 returns every pair. Raise ValueError for an invalid
    k, m or row, and for a repeated user id.
    """
    _check_int("k", k, 1)
    _check_int("m", m, 0)
    _check_rows(users)
    if m == 0:
        return list(combinations(sorted(row[0] for row in users), 2))

    # Visit users in id order, so each earlier viewer has the smaller id.
    viewers: dict[Hashable, list[str]] = defaultdict(list)
    pairs: list[tuple[str, str]] = []
    for row in sorted(users, key=lambda r: r[0]):
        user_id = row[0]
        shared: Counter[str] = Counter()
        for movie in set(_window(row, k)):
            shared.update(viewers[movie])
            viewers[movie].append(user_id)
        pairs.extend((other, user_id) for other, count in shared.items() if count >= m)
    pairs.sort()
    return pairs


class RecentMovieGroups:
    """Keep users grouped by the set of their last k movies as views arrive."""

    def __init__(self, k: int) -> None:
        """Start with no users. Raise ValueError unless k is an integer of at least 1."""
        _check_int("k", k, 1)
        self._limit = min(k, sys.maxsize)  # A deque rejects a larger maxlen.
        self._recent: dict[str, deque] = {}
        self._key: dict[str, frozenset] = {}
        self._members: dict[frozenset, set[str]] = {}

    def record_view(self, user_id: str, movie_id: Hashable) -> None:
        """Record that the user just watched the movie.

        Raise ValueError when the user id is not a string.
        """
        _check_user_id(user_id)
        hash(movie_id)  # Fail before any state changes.
        window = self._recent.setdefault(user_id, deque(maxlen=self._limit))
        window.append(movie_id)  # A full deque drops its oldest view.
        new_key = frozenset(window)
        old_key = self._key.get(user_id)
        if new_key == old_key:
            return
        if old_key is not None:
            old_group = self._members[old_key]
            old_group.remove(user_id)
            if not old_group:
                del self._members[old_key]  # Do not keep empty groups forever.
        self._key[user_id] = new_key
        self._members.setdefault(new_key, set()).add(user_id)

    def group_of(self, user_id: str) -> tuple[str, ...]:
        """Return the current group of the user, in lexicographic order.

        Raise ValueError when the user has no recorded view.
        """
        if user_id not in self._key:
            raise ValueError(f"unknown user id: {user_id!r}")
        return tuple(sorted(self._members[self._key[user_id]]))

    def groups(self) -> list[tuple[str, ...]]:
        """Return all current groups, ordered by the member who was recorded first.

        Ids inside each group are in lexicographic order.
        """
        # _recent keeps users in the order of their first view.
        ordered_keys = dict.fromkeys(self._key[user_id] for user_id in self._recent)
        return [tuple(sorted(self._members[key])) for key in ordered_keys]


if __name__ == "__main__":
    sample = [["user1", 1, 2, 3], ["user2", 3, 1, 2], ["user3", 1, 2, 3]]
    print(group_users_by_last_k_movies(sample, 2))
    print(pairs_with_shared_movies(sample, 2, 2))
