"""Fraud rings: direct links, ring size, block decision, and variants."""

from __future__ import annotations

from collections import defaultdict
from typing import Collection, Iterable, Mapping, NamedTuple, Sequence

# An identifier is (column, text), so a device never equals a card.
_Identifier = tuple[int, str]

_ASCII_DIGITS = frozenset("0123456789")
_LIMIT = 75  # a ring is blocked when its average score is above this


class _Row(NamedTuple):
    user: str
    identifiers: tuple[_Identifier, ...]
    score: int  # 0 when the string has no score field


# ------------------------------------------------------ parsing and validation

def _check_percent(value: object, label: str) -> int:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100:
        raise ValueError(f"{label} must be a whole number from 0 to 100")
    return value


def _parse(line: str, kinds: int, scored: bool) -> _Row:
    """Read user_id, then `kinds` identifiers, then a risk score when scored is True."""
    if not isinstance(line, str):
        raise ValueError("a transaction must be a string")
    fields = [field.strip() for field in line.split(",")]
    expected = 1 + kinds + int(scored)
    if len(fields) != expected:
        raise ValueError(f"expected {expected} fields, got {len(fields)}: {line!r}")
    if not fields[0]:
        raise ValueError(f"empty user id: {line!r}")
    identifiers = tuple((kind, text) for kind, text in enumerate(fields[1:1 + kinds]) if text)
    score = 0
    if scored:
        text = fields[-1]
        # int() also accepts signs, underscores and non-ASCII digits.
        if not text or len(text) > 3 or not set(text) <= _ASCII_DIGITS:
            raise ValueError(f"bad risk score: {line!r}")
        score = _check_percent(int(text), "a risk score")
    return _Row(fields[0], identifiers, score)


def _parse_all(lines: Sequence[str], kinds: int, scored: bool = False) -> list[_Row]:
    if isinstance(lines, str):
        raise ValueError("transactions must be a list of strings, not one string")
    return [_parse(line, kinds, scored) for line in lines]


def _scores_by_user(rows: Iterable[_Row]) -> dict[str, int]:
    """Return one score per user, and refuse a user whose rows disagree."""
    scores: dict[str, int] = {}
    for row in rows:
        if scores.setdefault(row.user, row.score) != row.score:
            raise ValueError(f"user {row.user!r} has two different risk scores")
    return scores


# ------------------------------------------------------------- union-find

class _Rings:
    """Union-find over users, plus the first user seen for each identifier."""

    def __init__(self) -> None:
        self.parent: dict[str, str] = {}
        self.size: dict[str, int] = {}
        self.owner: dict[_Identifier, str] = {}

    def find(self, user: str) -> str:
        parent = self.parent
        while parent[user] != user:
            parent[user] = parent[parent[user]]  # path halving, no recursion
            user = parent[user]
        return user

    def ensure(self, user: str) -> bool:
        """Create a ring of one for a new user. Return True if it was new."""
        if user in self.parent:
            return False
        self.parent[user] = user
        self.size[user] = 1
        return True

    def merge(self, a: str, b: str) -> tuple[str, str] | None:
        """Join two rings. Return (kept root, absorbed root), or None."""
        a, b = self.find(a), self.find(b)
        if a == b:
            return None
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.parent[b] = a
        self.size[a] += self.size[b]
        return a, b

    def add(self, row: _Row) -> list[tuple[str, str]]:
        """Add one transaction and return the merges that it caused."""
        self.ensure(row.user)
        merges = []
        for identifier in row.identifiers:
            # Linking to the first owner is enough, because links are transitive.
            owner = self.owner.setdefault(identifier, row.user)
            merged = self.merge(owner, row.user)
            if merged:
                merges.append(merged)
        return merges

    def members(self, user: str) -> list[str]:
        """Return everyone in the user's ring, or an empty list for an unknown user."""
        if user not in self.parent:
            return []
        root = self.find(user)
        return [other for other in self.parent if self.find(other) == root]

    def ring_size(self, user: str) -> int:
        return self.size[self.find(user)] if user in self.parent else 0


def _build(rows: Iterable[_Row]) -> _Rings:
    rings = _Rings()
    for row in rows:
        rings.add(row)
    return rings


def _is_risky(total: int, count: int) -> bool:
    # total / count > limit, written without division so it is exact.
    # It is False when count is 0, because the total is 0 then.
    return total > _LIMIT * count


def _answer(blocked: bool) -> str:
    return "true" if blocked else "false"


def _ring_is_risky(members: Iterable[str], scores: Mapping[str, int]) -> bool:
    counted = [scores[user] for user in members if scores[user] != 0]
    return _is_risky(sum(counted), len(counted))


# ------------------------------------------------------------- the three tasks

def find_direct_links(transactions: list[str], target_user: str) -> list[str]:
    """Return the sorted users who have used at least one device of the target user.

    Each string is user_id,device_id. The target is left out. An unknown target
    gives an empty list.
    """
    rows = _parse_all(transactions, kinds=1)
    wanted = {item for row in rows if row.user == target_user for item in row.identifiers}
    linked = {row.user for row in rows if any(item in wanted for item in row.identifiers)}
    linked.discard(target_user)
    return sorted(linked)


def fraud_ring_size(transactions: list[str], target_user: str) -> int:
    """Return the number of users in the target user's ring, counting the target.

    Each string is user_id,device_id,credit_card. An unknown target gives 0.
    """
    return _build(_parse_all(transactions, kinds=2)).ring_size(target_user)


def should_block_ring(transactions: list[str], target_user: str) -> str:
    """Return "true" when the target user's ring must be blocked, and "false" otherwise.

    Each string is user_id,device_id,credit_card,risk_score. A user with score 0
    is trusted and does not count in the average, which must be above 75.
    """
    rows = _parse_all(transactions, kinds=2, scored=True)
    scores = _scores_by_user(rows)
    return _answer(_ring_is_risky(_build(rows).members(target_user), scores))


# ----------------------------------------------------------------- variants

def ring_size_without_trusted(transactions: list[str], target_user: str) -> int:
    """Return the ring size after every row of another trusted user is ignored.

    The strings have the Task 3 format. A trusted target gives 1, and an unknown
    target gives 0.
    """
    rows = _parse_all(transactions, kinds=2, scored=True)
    scores = _scores_by_user(rows)
    if scores.get(target_user) == 0:
        return 1
    return _build(row for row in rows if row.score != 0).ring_size(target_user)


def should_block_by_rows(transactions: list[str], target_user: str) -> str:
    """Return "true" when the average over the ring's rows is above 75, else "false".

    The strings have the Task 3 format, but a user may have a different score in
    each row. Rows with score 0 do not count.
    """
    rows = _parse_all(transactions, kinds=2, scored=True)
    ring = set(_build(rows).members(target_user))
    counted = [row.score for row in rows if row.user in ring and row.score != 0]
    return _answer(_is_risky(sum(counted), len(counted)))


def ring_size_within(transactions: list[str], target_user: str, max_degrees: int) -> int:
    """Return how many users are at most max_degrees direct links from the target.

    The strings have the Task 2 format. The target is counted, so max_degrees 0
    gives 1. An unknown target gives 0.
    """
    if isinstance(max_degrees, bool) or not isinstance(max_degrees, int) or max_degrees < 0:
        raise ValueError("max_degrees must be a whole number of at least 0")
    rows = _parse_all(transactions, kinds=2)
    if not any(row.user == target_user for row in rows):
        return 0
    items_of: dict[str, set[_Identifier]] = defaultdict(set)
    users_of: dict[_Identifier, set[str]] = defaultdict(set)
    for row in rows:
        for item in row.identifiers:
            items_of[row.user].add(item)
            users_of[item].add(row.user)
    seen = {target_user}
    frontier = [target_user]
    for _ in range(max_degrees):
        reached = []
        for user in frontier:
            for item in items_of.get(user, ()):
                # pop: one visit finds everyone on this identifier, so drop it.
                for other in users_of.pop(item, ()):
                    if other not in seen:
                        seen.add(other)
                        reached.append(other)
        if not reached:
            break
        frontier = reached
    return len(seen)


def rings_to_block(transactions: list[str]) -> list[list[str]]:
    """Return the sorted member list of every ring that must be blocked.

    The strings have the Task 3 format. The rings are ordered by their first member.
    """
    rows = _parse_all(transactions, kinds=2, scored=True)
    scores = _scores_by_user(rows)
    rings = _build(rows)
    members: dict[str, list[str]] = defaultdict(list)
    for user in sorted(rings.parent):  # sorted users give sorted rings
        members[rings.find(user)].append(user)
    return [group for group in members.values() if _ring_is_risky(group, scores)]


class RingTracker:
    """Answer ring questions while Task 3 strings arrive one at a time."""

    def __init__(self) -> None:
        self._rings = _Rings()
        self._scores: dict[str, int] = {}
        # Totals over members with a score above 0, stored at the root of each ring.
        self._total: dict[str, int] = {}
        self._count: dict[str, int] = {}

    def add(self, transaction: str) -> None:
        """Store one transaction. A rejected one raises ValueError and changes nothing."""
        row = _parse(transaction, kinds=2, scored=True)
        if self._scores.get(row.user, row.score) != row.score:
            raise ValueError(f"user {row.user!r} has two different risk scores")
        # Every check has passed, so the state may change from here on.
        self._scores[row.user] = row.score
        if self._rings.ensure(row.user):
            self._total[row.user] = row.score
            self._count[row.user] = int(row.score != 0)
        for kept, absorbed in self._rings.add(row):
            self._total[kept] += self._total.pop(absorbed)
            self._count[kept] += self._count.pop(absorbed)

    def ring_size(self, user: str) -> int:
        """Return the size of the user's ring so far, or 0 for an unknown user."""
        return self._rings.ring_size(user)

    def should_block(self, user: str) -> str:
        """Return "true" when the user's ring must be blocked so far, and "false" otherwise."""
        if user not in self._scores:
            return "false"
        root = self._rings.find(user)
        return _answer(_is_risky(self._total[root], self._count[root]))


def should_block_custom(transactions: list[str], target_user: str, risk_scores: Mapping[str, int],
                        trusted: Collection[str], threshold: int) -> bool:
    """Return True when the untrusted members average at least the threshold.

    The strings have the Task 2 format, and the scores and the trusted users come
    separately. A ring with no untrusted member gives False.
    """
    scores = {user: _check_percent(score, f"the risk score of {user!r}")
              for user, score in risk_scores.items()}
    if isinstance(trusted, str):
        raise ValueError("trusted must be a collection of users, not one string")
    trusted_users = frozenset(trusted)
    _check_percent(threshold, "threshold")
    members = _build(_parse_all(transactions, kinds=2)).members(target_user)
    counted = []
    for user in members:
        if user in trusted_users:
            continue
        if user not in scores:
            raise ValueError(f"no risk score for user {user!r}")
        counted.append(scores[user])
    return bool(counted) and sum(counted) >= threshold * len(counted)
