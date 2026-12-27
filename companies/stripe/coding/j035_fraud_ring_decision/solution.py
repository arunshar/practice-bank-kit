"""Fraud rings: direct links, ring size, block decision, and variants."""

from __future__ import annotations

from collections import defaultdict
from typing import Collection, Iterable, Mapping, NamedTuple, Sequence

# An identifier is (field position, text), so an email never equals a device.
_Identifier = tuple[int, str]

_ASCII_DIGITS = frozenset("0123456789")
_PLAIN_FIELDS = 5
_SCORED_FIELDS = 6


class _Transaction(NamedTuple):
    transaction_id: str
    user: str
    identifiers: tuple[_Identifier, ...]
    score: int  # 0 when the string has no score field


# ------------------------------------------------------ parsing and validation

def _check_percent(value: object, label: str) -> int:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100:
        raise ValueError(f"{label} must be a whole number from 0 to 100")
    return value


def _check_scores(risk_scores: Mapping[str, int]) -> dict[str, int]:
    return {user: _check_percent(score, f"the risk score of {user!r}")
            for user, score in risk_scores.items()}


def _check_trusted(trusted: Collection[str]) -> frozenset[str]:
    if isinstance(trusted, str):
        raise ValueError("trusted must be a collection of users, not one string")
    return frozenset(trusted)


def _parse(line: str, field_count: int) -> _Transaction:
    if not isinstance(line, str):
        raise ValueError("a transaction must be a string")
    fields = [field.strip() for field in line.split(",")]
    if len(fields) != field_count:
        raise ValueError(f"expected {field_count} fields, got {len(fields)}: {line!r}")
    transaction_id, user = fields[0], fields[1]
    if not transaction_id or not user:
        raise ValueError(f"empty transaction id or user id: {line!r}")
    identifiers = tuple((kind, text) for kind, text in enumerate(fields[2:5]) if text)
    score = 0
    if field_count == _SCORED_FIELDS:
        text = fields[5]
        # int() also accepts signs, underscores and non-ASCII digits.
        if not text or not set(text) <= _ASCII_DIGITS:
            raise ValueError(f"bad risk score: {line!r}")
        score = _check_percent(int(text), "a transaction score")
    return _Transaction(transaction_id, user, identifiers, score)


def _parse_all(lines: Sequence[str], field_count: int = _PLAIN_FIELDS) -> list[_Transaction]:
    if isinstance(lines, str):
        raise ValueError("transactions must be a list of strings, not one string")
    parsed = [_parse(line, field_count) for line in lines]
    if len({row.transaction_id for row in parsed}) != len(parsed):
        raise ValueError("transaction ids must be distinct")
    return parsed


def _require_user(rows: Iterable[_Transaction], target: str) -> None:
    if not any(row.user == target for row in rows):
        raise ValueError(f"unknown user: {target!r}")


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

    def add(self, row: _Transaction) -> list[tuple[str, str]]:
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


def _build(rows: Iterable[_Transaction]) -> _Rings:
    rings = _Rings()
    for row in rows:
        rings.add(row)
    return rings


def _known_score(scores: Mapping[str, int], user: str) -> int:
    if user not in scores:
        raise ValueError(f"no risk score for user {user!r}")
    return scores[user]


def _members_block(members: Iterable[str], scores: Mapping[str, int],
                   trusted: frozenset[str], threshold: int) -> bool:
    values = [_known_score(scores, user) for user in members if user not in trusted]
    # total / count >= threshold, written without division so it is exact.
    return bool(values) and sum(values) >= threshold * len(values)


# ------------------------------------------------------------- the three parts

def direct_links(transactions: Sequence[str], target: str) -> list[str]:
    """Return the sorted users who share at least one identifier with the target."""
    rows = _parse_all(transactions)
    _require_user(rows, target)
    wanted = {item for row in rows if row.user == target for item in row.identifiers}
    linked = {row.user for row in rows if any(item in wanted for item in row.identifiers)}
    linked.discard(target)
    return sorted(linked)


def ring_size(transactions: Sequence[str], target: str) -> int:
    """Return the number of users in the target's ring, counting the target."""
    rows = _parse_all(transactions)
    _require_user(rows, target)
    rings = _build(rows)
    return rings.size[rings.find(target)]


def should_block(transactions: Sequence[str], target: str, risk_scores: Mapping[str, int],
                 trusted: Collection[str], threshold: int) -> bool:
    """Return True when the target's ring must be blocked.

    The average risk score of the untrusted members must be at least threshold.
    A ring with no untrusted member is not blocked.
    """
    scores = _check_scores(risk_scores)
    trusted_users = _check_trusted(trusted)
    _check_percent(threshold, "threshold")
    rows = _parse_all(transactions)
    _require_user(rows, target)
    rings = _build(rows)
    root = rings.find(target)
    members = [user for user in rings.parent if rings.find(user) == root]
    return _members_block(members, scores, trusted_users, threshold)


# ----------------------------------------------------------------- variants

def ring_size_without_trusted(transactions: Sequence[str], target: str,
                              trusted: Collection[str]) -> int:
    """Return the ring size after every transaction of a trusted user is ignored.

    A trusted target gives 1.
    """
    trusted_users = _check_trusted(trusted)
    rows = _parse_all(transactions)
    _require_user(rows, target)
    if target in trusted_users:
        return 1
    rings = _build(row for row in rows if row.user not in trusted_users)
    return rings.size[rings.find(target)]


def should_block_by_transactions(scored_transactions: Sequence[str], target: str,
                                 trusted: Collection[str], threshold: int) -> bool:
    """Return True when the target's ring must be blocked, judged per transaction.

    Each string has a sixth field with a score from 0 to 100. The average covers
    every transaction of the untrusted ring members.
    """
    trusted_users = _check_trusted(trusted)
    _check_percent(threshold, "threshold")
    rows = _parse_all(scored_transactions, _SCORED_FIELDS)
    _require_user(rows, target)
    rings = _build(rows)
    root = rings.find(target)
    values = [row.score for row in rows
              if row.user not in trusted_users and rings.find(row.user) == root]
    return bool(values) and sum(values) >= threshold * len(values)


def ring_size_within(transactions: Sequence[str], target: str, max_degrees: int) -> int:
    """Return how many users are at most max_degrees direct links from the target.

    The target is counted, so max_degrees 0 gives 1.
    """
    if isinstance(max_degrees, bool) or not isinstance(max_degrees, int) or max_degrees < 0:
        raise ValueError("max_degrees must be a whole number of at least 0")
    rows = _parse_all(transactions)
    _require_user(rows, target)
    items_of: dict[str, set[_Identifier]] = defaultdict(set)
    users_of: dict[_Identifier, set[str]] = defaultdict(set)
    for row in rows:
        for item in row.identifiers:
            items_of[row.user].add(item)
            users_of[item].add(row.user)
    seen = {target}
    frontier = [target]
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


def rings_to_block(transactions: Sequence[str], risk_scores: Mapping[str, int],
                   trusted: Collection[str], threshold: int) -> list[list[str]]:
    """Return the sorted member list of every ring that must be blocked.

    The rings are ordered by their first member.
    """
    scores = _check_scores(risk_scores)
    trusted_users = _check_trusted(trusted)
    _check_percent(threshold, "threshold")
    rings = _build(_parse_all(transactions))
    members: dict[str, list[str]] = defaultdict(list)
    for user in sorted(rings.parent):  # sorted users give sorted rings
        members[rings.find(user)].append(user)
    return [group for group in members.values()
            if _members_block(group, scores, trusted_users, threshold)]


class RingTracker:
    """Answer ring questions while transactions arrive one at a time."""

    def __init__(self, risk_scores: Mapping[str, int], trusted: Collection[str],
                 threshold: int) -> None:
        self._scores = _check_scores(risk_scores)
        self._trusted = _check_trusted(trusted)
        self._threshold = _check_percent(threshold, "threshold")
        self._rings = _Rings()
        self._seen_ids: set[str] = set()
        # Totals over untrusted members, stored at the root of each ring.
        self._total: dict[str, int] = {}
        self._count: dict[str, int] = {}

    def add(self, transaction: str) -> None:
        """Store one transaction. A rejected one raises ValueError and changes nothing."""
        row = _parse(transaction, _PLAIN_FIELDS)
        if row.transaction_id in self._seen_ids:
            raise ValueError(f"repeated transaction id: {row.transaction_id!r}")
        counted = row.user not in self._trusted
        score = _known_score(self._scores, row.user) if counted else 0
        # Every check has passed, so the state may change from here on.
        self._seen_ids.add(row.transaction_id)
        if self._rings.ensure(row.user):
            self._total[row.user] = score
            self._count[row.user] = int(counted)
        for kept, absorbed in self._rings.add(row):
            self._total[kept] += self._total.pop(absorbed)
            self._count[kept] += self._count.pop(absorbed)

    def _root(self, user: str) -> str:
        if user not in self._rings.parent:
            raise ValueError(f"unknown user: {user!r}")
        return self._rings.find(user)

    def ring_size(self, user: str) -> int:
        """Return the size of the user's ring so far, counting the user."""
        return self._rings.size[self._root(user)]

    def should_block(self, user: str) -> bool:
        """Return True when the user's ring must be blocked, judged so far."""
        root = self._root(user)
        count = self._count[root]
        return count > 0 and self._total[root] >= self._threshold * count
