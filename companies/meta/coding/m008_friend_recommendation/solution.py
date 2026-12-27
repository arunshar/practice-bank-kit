"""Friend recommendation on a user graph.

Parts 1 to 3 work on User objects. The September variant works on integer ids and
friend pairs. Every ranking breaks ties by the smaller user id.
"""
from __future__ import annotations

import random
from collections import Counter
from collections.abc import Iterable, Sequence
from heapq import nsmallest


class User:
    """A person in the network, with an integer id and a set of friends."""

    def __init__(self, user_id: int) -> None:
        self.id = user_id
        self.friends: set[User] = set()

    def __repr__(self) -> str:
        return f"User({self.id})"


def _check_k(k: int) -> None:
    if k < 0:
        raise ValueError(f"k must not be negative, got {k}")


# ---------------------------------------------------------------- Part 1

def valid_recommend(user: User, candidate: User) -> bool:
    """Part 1: Return True when candidate may be suggested to user."""
    return candidate is not user and candidate not in user.friends


# ---------------------------------------------------------------- Part 2

def random_recommend(user: User, users: Sequence[User], k: int, rng: random.Random) -> list[User]:
    """Part 2: Return k different valid users picked uniformly at random, or all of them if fewer exist."""
    _check_k(k)
    if k == 0:
        return []
    n = len(users)
    # This is a lower bound on the number of valid users when users holds no repeats.
    eligible = n - 1 - len(user.friends)
    if 2 * eligible >= n and 2 * k <= eligible:
        # At least a quarter of all users stay valid and unpicked until the last pick,
        # so each draw succeeds with probability at least 1/4.
        picked: dict[User, None] = {}  # a dict keeps the pick order, so a seed repeats exactly
        for _ in range(20 * k + 100):  # the budget guarantees that the loop ends
            candidate = users[rng.randrange(n)]
            if valid_recommend(user, candidate):
                picked[candidate] = None  # a repeated draw changes nothing
                if len(picked) == k:
                    return list(picked)
    pool = [c for c in dict.fromkeys(users) if valid_recommend(user, c)]
    return rng.sample(pool, min(k, len(pool)))


def random_recommend_one(user: User, users: Sequence[User], rng: random.Random) -> User | None:
    """Part 2: Return one valid user picked uniformly at random, or None if there is none."""
    picked = random_recommend(user, users, 1, rng)
    return picked[0] if picked else None


# ---------------------------------------------------------------- Part 3

def _mutual_counts(user: User) -> Counter[User]:
    """Count shared friends for every valid candidate that has at least one."""
    counts: Counter[User] = Counter()
    for friend in user.friends:
        counts.update(friend.friends)  # each neighbor of this friend gains one shared friend
    # Removing the exclusions once is cheaper than testing them on every step.
    del counts[user]  # Counter ignores a missing key here
    for friend in user.friends:
        del counts[friend]
    return counts


def top_k_mutual_friends(user: User, k: int) -> list[User]:
    """Part 3: Return up to k valid users with the most friends in common with user."""
    _check_k(k)
    counts = _mutual_counts(user)
    return nsmallest(k, counts, key=lambda c: (-counts[c], c.id))


# ---------------------------------------------------------------- Other rankings

def top_k_popular(user: User, users: Iterable[User], k: int) -> list[User]:
    """Variant 2: Return up to k valid users with the most friends overall."""
    _check_k(k)
    valid = (c for c in users if valid_recommend(user, c))
    return nsmallest(k, valid, key=lambda c: (-len(c.friends), c.id))


def top_k_with_fill(user: User, users: Iterable[User], k: int) -> list[User]:
    """Variant 3: Return k valid users, by mutual friends first and by popularity for the rest."""
    _check_k(k)
    counts = _mutual_counts(user)
    chosen = nsmallest(k, counts, key=lambda c: (-counts[c], c.id))
    if len(chosen) < k:  # here chosen already holds every candidate with a positive count
        rest = [c for c in users if c not in counts]
        chosen += top_k_popular(user, rest, k - len(chosen))
    return chosen


def top_k_jaccard(user: User, k: int) -> list[User]:
    """Follow-up 2: Return up to k valid users with the highest positive Jaccard similarity."""
    _check_k(k)
    counts = _mutual_counts(user)

    def key(c: User) -> tuple[float, int]:
        shared = counts[c]
        return -shared / (len(user.friends) + len(c.friends) - shared), c.id

    return nsmallest(k, counts, key=key)


def top_k_second_degree(user: User, k: int) -> list[User]:
    """Follow-up 1: Return up to k valid users ranked by mutual friends, then by second-degree links."""
    _check_k(k)
    mutual = _mutual_counts(user)  # its keys are exactly the users two steps away
    links: Counter[User] = Counter()
    for middle in mutual:
        links.update(middle.friends)
    del links[user]
    for friend in user.friends:
        del links[friend]
    candidates = mutual.keys() | links.keys()
    return nsmallest(k, candidates, key=lambda c: (-mutual[c], -links[c], c.id))


# ---------------------------------------------------------------- Integer ids and friend pairs

def _check_pairs(n: int, pairs: Iterable[tuple[int, int]]) -> None:
    if n < 1:
        raise ValueError(f"n must be at least 1, got {n}")
    for u, v in pairs:
        # A negative id would silently index from the end of a list, so it is refused here.
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"pair ({u}, {v}) names a user outside 0..{n - 1}")


def build_users(n: int, pairs: Sequence[tuple[int, int]]) -> list[User]:
    """Variant 1: Return users 0 to n-1 with their friends filled in from the pairs."""
    _check_pairs(n, pairs)
    users = [User(i) for i in range(n)]
    for u, v in pairs:
        if u != v:
            users[u].friends.add(users[v])
            users[v].friends.add(users[u])
    return users


def recommend_from_pairs(n: int, pairs: Sequence[tuple[int, int]], target: int, k: int) -> list[int]:
    """Variant 1: Return up to k valid ids with the most friends in common with target."""
    _check_k(k)
    _check_pairs(n, pairs)
    if not 0 <= target < n:
        raise ValueError(f"target {target} is outside 0..{n - 1}")
    # One query needs only the neighbor sets of the target's friends, so the rest is never stored.
    neighbors: dict[int, set[int]] = {}
    for u, v in pairs:
        if u == target:
            neighbors[v] = set()
        elif v == target:
            neighbors[u] = set()
    for u, v in pairs:
        if u in neighbors:
            neighbors[u].add(v)
        if v in neighbors:
            neighbors[v].add(u)
    counts: Counter[int] = Counter()
    for people in neighbors.values():
        counts.update(people)
    del counts[target]  # a self-pair on the target is covered by these removals too
    for friend in neighbors:
        del counts[friend]
    return nsmallest(k, counts, key=lambda c: (-counts[c], c))


def answer_text_query(text: str) -> str:
    """Variant 1: Return the output line for one text input, without a newline."""
    tokens = text.split()
    # str.isdigit also accepts non-ASCII digits, so the ASCII check comes first.
    if not text.isascii() or not all(map(str.isdigit, tokens)):
        raise ValueError("the input may hold only non-negative decimal integers")
    if len(tokens) < 4:
        raise ValueError("the first line needs n, m, target and k")
    n, m, target, k = map(int, tokens[:4])
    numbers = list(map(int, tokens[4:]))
    if len(numbers) != 2 * m:
        raise ValueError(f"expected {m} pairs")
    if not 1 <= k <= n:
        raise ValueError("k must be between 1 and n")
    pairs = list(zip(numbers[::2], numbers[1::2]))
    return " ".join(map(str, recommend_from_pairs(n, pairs, target, k)))


# ---------------------------------------------------------------- Evaluation

def precision_recall_at_k(recommended: Sequence[int], held_out: set[int], k: int) -> tuple[float, float]:
    """Follow-up 3: Return (precision, recall) of the first k recommended ids against the held-out friends."""
    if k < 1:
        raise ValueError(f"k must be at least 1, got {k}")
    if len(set(recommended)) != len(recommended):
        raise ValueError("recommended must not repeat an id")
    hits = sum(1 for c in recommended[:k] if c in held_out)
    return hits / k, (hits / len(held_out) if held_out else 0.0)
