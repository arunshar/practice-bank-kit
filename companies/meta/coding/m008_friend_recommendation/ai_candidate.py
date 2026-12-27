"""Friend recommendation on a social graph.

The object API works on linked User instances, and the pair API works on integer ids.
All rankings are deterministic: higher scores come first, and ties go to the smaller id.
"""
from __future__ import annotations

import random
from collections import Counter
from collections.abc import Iterable, Sequence
from functools import lru_cache
from heapq import nsmallest


class User:
    """A person in the network, with an integer id and a set of friends."""

    def __init__(self, user_id: int) -> None:
        self.id = user_id
        self.friends: set[User] = set()

    def __repr__(self) -> str:
        return f"User({self.id})"


def _require_non_negative(k: int) -> None:
    if k < 0:
        raise ValueError(f"k must not be negative, got {k}")


def valid_recommend(user: User, candidate: User) -> bool:
    """Return True when candidate is neither the user nor an existing friend."""
    return candidate is not user and candidate not in user.friends


def random_recommend(user: User, users: Sequence[User], k: int, rng: random.Random) -> list[User]:
    """Return k distinct valid users chosen uniformly, or every valid user if there are fewer than k."""
    _require_non_negative(k)
    if k == 0:
        return []
    total = len(users)
    available = total - 1 - len(user.friends)

    # Rejection sampling is O(k) expected when most of the network is eligible.
    if 2 * available >= total and 2 * k <= available:
        chosen: dict[User, None] = {}
        for _ in range(20 * k + 100):
            candidate = users[rng.randrange(total)]
            if valid_recommend(user, candidate):
                chosen[candidate] = None
                if len(chosen) == k:
                    return list(chosen)

    # Otherwise filter once and sample from the eligible pool.
    pool = [c for c in dict.fromkeys(users) if valid_recommend(user, c)]
    return rng.sample(pool, min(k, len(pool)))


def random_recommend_one(user: User, users: Sequence[User], rng: random.Random) -> User | None:
    """Return one valid user chosen uniformly, or None when nobody is valid."""
    result = random_recommend(user, users, 1, rng)
    return result[0] if result else None


@lru_cache(maxsize=None)
def _mutual_counts(user: User) -> Counter[User]:
    """Map each valid friend of a friend to the number of friends shared with user."""
    counts: Counter[User] = Counter()
    for friend in user.friends:
        counts.update(friend.friends)
    del counts[user]
    for friend in user.friends:
        del counts[friend]
    return counts


def top_k_mutual_friends(user: User, k: int) -> list[User]:
    """Return up to k valid users with the most friends in common with user."""
    _require_non_negative(k)
    counts = _mutual_counts(user)
    return nsmallest(k, counts, key=lambda c: (-counts[c], c.id))


def top_k_popular(user: User, users: Iterable[User], k: int) -> list[User]:
    """Return up to k valid users with the most friends overall."""
    _require_non_negative(k)
    eligible = (c for c in users if valid_recommend(user, c))
    return nsmallest(k, eligible, key=lambda c: (-len(c.friends), c.id))


def top_k_with_fill(user: User, users: Iterable[User], k: int) -> list[User]:
    """Return up to k valid users: scored candidates first, then the most popular of the others."""
    result = top_k_mutual_friends(user, k)
    if len(result) < k:
        already = set(result)
        others = (c for c in users if c not in already)
        result.extend(top_k_popular(user, others, k - len(result)))
    return result


def top_k_jaccard(user: User, k: int) -> list[User]:
    """Return up to k valid users with the highest positive Jaccard similarity."""
    _require_non_negative(k)
    counts = _mutual_counts(user)

    def similarity(c: User) -> float:
        shared = counts[c]
        return shared / (len(user.friends) + len(c.friends) - shared)

    return nsmallest(k, counts, key=lambda c: (-similarity(c), c.id))


def top_k_second_degree(user: User, k: int) -> list[User]:
    """Return up to k valid users ranked by mutual friends, then by links to second-degree users."""
    _require_non_negative(k)
    mutual = _mutual_counts(user)
    links: Counter[User] = Counter()
    for middle in mutual:
        links.update(middle.friends)
    del links[user]
    candidates = mutual.keys() | links.keys()
    return nsmallest(k, candidates, key=lambda c: (-mutual[c], -links[c], c.id))


def _validate_pairs(n: int, pairs: Iterable[tuple[int, int]]) -> None:
    if n < 1:
        raise ValueError(f"n must be at least 1, got {n}")
    for u, v in pairs:
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"pair ({u}, {v}) names a user outside 0..{n - 1}")


def build_users(n: int, pairs: Sequence[tuple[int, int]]) -> list[User]:
    """Return users 0 to n-1 with friendships filled in from the pairs."""
    _validate_pairs(n, pairs)
    users = [User(i) for i in range(n)]
    for u, v in pairs:
        if u != v:
            users[u].friends.add(users[v])
            users[v].friends.add(users[u])
    return users


def recommend_from_pairs(n: int, pairs: Sequence[tuple[int, int]], target: int, k: int) -> list[int]:
    """Return up to k valid ids with the most friends in common with target.

    Two passes over the pairs are enough, so the full graph is never built.
    """
    _require_non_negative(k)
    _validate_pairs(n, pairs)
    if not 0 <= target < n:
        raise ValueError(f"target {target} is outside 0..{n - 1}")

    friends: set[int] = set()
    for u, v in pairs:
        if u == target:
            friends.add(v)
        elif v == target:
            friends.add(u)

    counts: Counter[int] = Counter()
    for u, v in pairs:
        if u in friends:
            counts[v] += 1
        if v in friends:
            counts[u] += 1

    del counts[target]
    for friend in friends:
        del counts[friend]
    return nsmallest(k, counts, key=lambda c: (-counts[c], c))


def answer_text_query(text: str) -> str:
    """Parse one text query and return the chosen ids on one line, without a newline."""
    tokens = text.split()
    if not text.isascii() or not all(token.isdigit() for token in tokens):
        raise ValueError("the input may hold only non-negative decimal integers")
    if len(tokens) < 4:
        raise ValueError("the first line needs n, m, target and k")
    n, m, target, k, *numbers = map(int, tokens)
    if len(numbers) != 2 * m:
        raise ValueError(f"expected {m} pairs")
    if not 1 <= k <= n:
        raise ValueError("k must be between 1 and n")
    pairs = list(zip(numbers[::2], numbers[1::2]))
    return " ".join(map(str, recommend_from_pairs(n, pairs, target, k)))


def precision_recall_at_k(recommended: Sequence[int], held_out: set[int], k: int) -> tuple[float, float]:
    """Return (precision, recall) of the first k recommended ids against the held-out friends."""
    if k < 1:
        raise ValueError(f"k must be at least 1, got {k}")
    if len(set(recommended)) != len(recommended):
        raise ValueError("recommended must not repeat an id")
    hits = sum(1 for c in recommended[:k] if c in held_out)
    recall = hits / len(held_out) if held_out else 0.0
    return hits / k, recall
