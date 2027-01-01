"""j019: records linked by weighted equal fields, and the variants.

The first three functions are the reported version with user records and decimal
weights. The merchant functions below them use whole-number weights.
"""

from __future__ import annotations

import math
from collections import defaultdict, deque
from decimal import Decimal
from fractions import Fraction
from typing import Any, Callable, Mapping, Optional, Sequence, Union

Record = Mapping[str, Optional[str]]
UserId = Union[int, str]
Number = Union[int, float, Decimal, Fraction]

# The largest number of fields that a call may compare.
MAX_FIELDS = 8

# One row per record, one entry per compared field. None means "missing".
_Row = tuple[Optional[str], ...]
# Field positions that agree, with the total weight of those fields.
_Subset = tuple[tuple[int, ...], int]


# ---------------------------------------------------------------- validation

def _check_fields(fields: Sequence[str]) -> list[str]:
    if isinstance(fields, str):
        raise ValueError("fields must be a collection of names, not one string")
    names = list(fields)
    if not 1 <= len(names) <= MAX_FIELDS:
        raise ValueError(f"expected 1 to {MAX_FIELDS} fields")
    for name in names:
        if not isinstance(name, str) or not name or name == "id":
            raise ValueError(f"bad field name: {name!r}")
    if len(set(names)) != len(names):
        raise ValueError("field names must be distinct")
    return names


def _check_positive_int(value: object, label: str) -> int:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{label} must be a whole number of at least 1")
    return value


def _check_rule(weights: Mapping[str, int], threshold: int) -> tuple[list[str], list[int]]:
    if not isinstance(weights, Mapping):
        raise ValueError("weights must map a field name to a whole number")
    fields = _check_fields(list(weights))
    points = [_check_positive_int(weights[name], "a weight") for name in fields]
    _check_positive_int(threshold, "threshold")
    return fields, points


def _read_values(source: Mapping[str, Any], fields: Sequence[str], owner: object) -> _Row:
    row = []
    for name in fields:
        value = source.get(name)
        if value is not None and not isinstance(value, str):
            raise ValueError(f"field {name!r} of {owner!r} must be a string or None")
        row.append(value or None)  # the empty string counts as missing
    return tuple(row)


def _read_record(record: Record, fields: Sequence[str]) -> tuple[str, _Row]:
    if not isinstance(record, Mapping):
        raise ValueError("a record must be a mapping")
    record_id = record.get("id")
    if not isinstance(record_id, str) or not record_id:
        raise ValueError("a record needs a non-empty string id")
    return record_id, _read_values(record, fields, record_id)


def _read_all(records: Sequence[Record], fields: Sequence[str]) -> tuple[list[str], list[_Row]]:
    ids: list[str] = []
    rows: list[_Row] = []
    for record in records:
        record_id, row = _read_record(record, fields)
        ids.append(record_id)
        rows.append(row)
    if len(set(ids)) != len(ids):
        raise ValueError("record ids must be distinct")
    return ids, rows


def _find(ids: Sequence[UserId], target_id: UserId) -> int:
    if not isinstance(target_id, bool):  # True would equal the id 1
        for index, record_id in enumerate(ids):
            if record_id == target_id:
                return index
    raise ValueError(f"unknown target id: {target_id!r}")


def _check_user_ids(rows: Sequence[Mapping[str, Any]]) -> list[UserId]:
    ids: list[UserId] = []
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError("a record must be a mapping")
        user_id = row.get("id")
        if isinstance(user_id, bool) or not isinstance(user_id, (int, str)) or user_id == "":
            raise ValueError(f"an id must be an integer or a non-empty string, got {user_id!r}")
        ids.append(user_id)
    if len(set(ids)) != len(ids):
        raise ValueError("record ids must be distinct")
    return ids


def _exact(value: Number, label: str) -> Fraction:
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal, Fraction)):
        raise ValueError(f"{label} must be a number, got {value!r}")
    # str shows the short decimal form of a float, so 0.1 means exactly one tenth here.
    number = Fraction(str(value))
    if not 0 < number <= 1:
        raise ValueError(f"{label} must be above 0 and at most 1, got {value!r}")
    return number


def _read_user_problem(
    rows: Sequence[Mapping[str, Any]], weights: Mapping[str, Number], threshold: Number,
    target_user_id: UserId,
) -> tuple[list[UserId], list[_Row], list[int], int, int]:
    """Check everything. Return ids, compared values, whole weights, whole threshold, target."""
    if not isinstance(weights, Mapping):
        raise ValueError("weights must map a field name to a number")
    names = _check_fields(list(weights))
    shares = [_exact(weights[name], "a weight") for name in names]
    total = sum(shares)
    if abs(total - 1) > Fraction(1, 10 ** 9):
        raise ValueError("the weights must sum to 1")
    if total < 1:  # rounded shares such as 1/3: equal records must still reach a threshold of 1
        shares = [share / total for share in shares]
    limit = _exact(threshold, "threshold")
    # One common scale turns all shares into whole numbers, so every sum is exact.
    scale = math.lcm(limit.denominator, *(share.denominator for share in shares))
    points = [int(share * scale) for share in shares]
    ids = _check_user_ids(rows)
    values = [_read_values(row, names, user_id) for row, user_id in zip(rows, ids)]
    return ids, values, points, int(limit * scale), _find(ids, target_user_id)


# ------------------------------------------------------------ shared helpers

def _score(a: _Row, b: _Row, points: Sequence[int]) -> int:
    """Total weight of the fields where both rows hold the same present value."""
    return sum(w for x, y, w in zip(a, b, points) if x is not None and x == y)


def _direct(rows: Sequence[_Row], target: int, points: Sequence[int],
            threshold: int) -> dict[int, int]:
    """Map the index of each direct link of the target to its score."""
    found = {}
    for index, row in enumerate(rows):
        if index != target:
            score = _score(rows[target], row, points)
            if score >= threshold:
                found[index] = score
    return found


def _linking_subsets(points: Sequence[int], threshold: int) -> list[_Subset]:
    """Every set of fields whose total weight is enough to link two records."""
    subsets = []
    for mask in range(1, 1 << len(points)):
        chosen = tuple(i for i in range(len(points)) if mask >> i & 1)
        weight = sum(points[i] for i in chosen)
        if weight >= threshold:
            subsets.append((chosen, weight))
    return subsets


def _smallest_subsets(points: Sequence[int], threshold: int) -> list[_Subset]:
    """The linking sets that stop linking when any one field is dropped.

    Every linking set contains one of these, so they find the same links. They do
    not give the full score.
    """
    return [(chosen, weight) for chosen, weight in _linking_subsets(points, threshold)
            if weight - min(points[i] for i in chosen) < threshold]


def _key(row: _Row, chosen: tuple[int, ...]) -> Optional[tuple[str, ...]]:
    """The row's values on the chosen fields, or None when one is missing."""
    values = tuple(row[i] for i in chosen)
    return None if None in values else values  # type: ignore[return-value]


def _second_hop(rows: Sequence[_Row], target: int, direct: Mapping[int, int],
                subsets: Sequence[_Subset], join: Callable[[int, int], int]) -> dict[int, int]:
    """Map each record at exactly two hops to its best path score.

    join(first, second) must never fall when either argument grows.
    """
    # best[s][key]: the strongest first hop among middles that show this key.
    best: list[dict[tuple[str, ...], int]] = [{} for _ in subsets]
    for middle, first in direct.items():
        for table, (chosen, _) in zip(best, subsets):
            key = _key(rows[middle], chosen)
            if key is not None and first > table.get(key, 0):
                table[key] = first

    found: dict[int, int] = {}
    for index, row in enumerate(rows):
        if index == target or index in direct:
            continue
        top = 0
        for table, (chosen, weight) in zip(best, subsets):
            key = _key(row, chosen)
            if key is not None and key in table:
                top = max(top, join(table[key], weight))
        if top:
            found[index] = top
    return found


def _buckets(rows: Sequence[_Row], subsets: Sequence[_Subset]) -> list[dict]:
    tables: list[dict] = []
    for chosen, _ in subsets:
        table = defaultdict(list)
        for index, row in enumerate(rows):
            key = _key(row, chosen)
            if key is not None:
                table[key].append(index)
        tables.append(table)
    return tables


def _spread(rows: Sequence[_Row], start: int, subsets: Sequence[_Subset], tables: list[dict],
            max_hops: Optional[int] = None) -> dict[int, int]:
    """Map every record reachable from start to its hop count. Consumes the tables."""
    hops = {start: 0}
    queue = deque([start])
    while queue:
        index = queue.popleft()
        if hops[index] == max_hops:
            break  # the queue is ordered by hops, so nothing closer is left
        for table, (chosen, _) in zip(tables, subsets):
            key = _key(rows[index], chosen)
            # A bucket is emptied on first use, so no pair is looked at twice.
            for other in table.pop(key, ()) if key is not None else ():
                if other not in hops:
                    hops[other] = hops[index] + 1
                    queue.append(other)
    return hops


# ------------------------------------------- the reported parts, user records

def directly_linked(rows: Sequence[Mapping[str, Any]], weights: Mapping[str, Number],
                    threshold: Number, target_user_id: UserId) -> list[UserId]:
    """Part 1: Return the ids of the records that are linked directly to the target.

    Two records are linked when the total weight of their equal fields is at least the
    threshold. Ids come back in input order, without the target. Bad input raises ValueError.
    """
    ids, values, points, limit, target = _read_user_problem(
        rows, weights, threshold, target_user_id)
    return [ids[i] for i in _direct(values, target, points, limit)]


def linked_through_one(rows: Sequence[Mapping[str, Any]], weights: Mapping[str, Number],
                       threshold: Number, target_user_id: UserId) -> list[UserId]:
    """Part 2: Return the ids linked directly or through exactly one record in between.

    Order, the missing target and errors follow directly_linked.
    """
    ids, values, points, limit, target = _read_user_problem(
        rows, weights, threshold, target_user_id)
    subsets = _smallest_subsets(points, limit)
    hops = _spread(values, target, subsets, _buckets(values, subsets), max_hops=2)
    return [ids[i] for i in range(len(ids)) if i in hops and i != target]


def connected_records(rows: Sequence[Mapping[str, Any]], weights: Mapping[str, Number],
                      threshold: Number, target_user_id: UserId) -> list[UserId]:
    """Part 3: Return the ids of all records that chains of links join to the target.

    The target itself is part of the result. Order and errors follow directly_linked.
    """
    ids, values, points, limit, target = _read_user_problem(
        rows, weights, threshold, target_user_id)
    subsets = _smallest_subsets(points, limit)
    hops = _spread(values, target, subsets, _buckets(values, subsets))
    return [ids[i] for i in range(len(ids)) if i in hops]


# ------------------------------------- Variant 1: merchants in a different order

def linked_by_any_field(records: Sequence[Record], target_id: str,
                        fields: Sequence[str] = ("email", "name")) -> list[str]:
    """Variant 1: Return the ids of records that share at least one listed field with the target.

    Ids come back in input order, without the target. Bad input raises ValueError.
    """
    names = _check_fields(fields)
    ids, rows = _read_all(records, names)
    target = _find(ids, target_id)
    return [ids[i] for i in _direct(rows, target, [1] * len(names), 1)]


def linked_by_score(records: Sequence[Record], target_id: str,
                    weights: Mapping[str, int], threshold: int) -> list[tuple[str, int]]:
    """Return (id, score) for each record whose score with the target meets the threshold.

    The score is the total weight of the fields that hold equal values. Pairs come
    back in input order, without the target. Bad input raises ValueError.
    """
    names, points = _check_rule(weights, threshold)
    ids, rows = _read_all(records, names)
    direct = _direct(rows, _find(ids, target_id), points, threshold)
    return [(ids[i], score) for i, score in direct.items()]


def linked_within_two_hops(records: Sequence[Record], target_id: str,
                           weights: Mapping[str, int],
                           threshold: int) -> list[tuple[str, int, int]]:
    """Return (id, hops, score) for each record at one or two hops from the target.

    A direct link has hops 1 and its own score. Any other result has hops 2, and its
    score is the lower of the two link scores on its best path. Each id appears once,
    in input order, without the target. Bad input raises ValueError.
    """
    names, points = _check_rule(weights, threshold)
    ids, rows = _read_all(records, names)
    target = _find(ids, target_id)
    direct = _direct(rows, target, points, threshold)
    second = _second_hop(rows, target, direct, _linking_subsets(points, threshold), min)
    result = []
    for index, record_id in enumerate(ids):
        if index in direct:
            result.append((record_id, 1, direct[index]))
        elif index in second:
            result.append((record_id, 2, second[index]))
    return result


# ----------------------------------------- Variant 2: accounts of the same person

class _Sets:
    """Groups of indexes that can be joined."""

    def __init__(self, size: int) -> None:
        self._parent = list(range(size))
        self._rank = [0] * size

    def find(self, item: int) -> int:
        """Return the representative of the item's group."""
        root = item
        while self._parent[root] != root:
            root = self._parent[root]
        while self._parent[item] != root:  # path compression
            self._parent[item], item = root, self._parent[item]
        return root

    def join(self, first: int, second: int) -> None:
        """Join the groups of both items."""
        a, b = self.find(first), self.find(second)
        if a == b:
            return
        if self._rank[a] < self._rank[b]:  # union by rank
            a, b = b, a
        self._parent[b] = a
        self._rank[a] += self._rank[a] == self._rank[b]


def _read_accounts(accounts: Sequence[Mapping[str, Any]],
                   fields: Sequence[str]) -> tuple[list[UserId], list[_Row]]:
    names = _check_fields(fields)
    ids = _check_user_ids(accounts)
    values = []
    for account, account_id in zip(accounts, ids):
        metadata = account.get("metadata")
        if not isinstance(metadata, Mapping):
            raise ValueError(f"account {account_id!r} needs a metadata dictionary")
        values.append(_read_values(metadata, names, account_id))
    return ids, values


def same_person_pairs(accounts: Sequence[Mapping[str, Any]],
                      fields: Sequence[str] = ("name",)) -> list[tuple[UserId, UserId]]:
    """Variant 2: Return each pair of accounts that holds an equal value in a listed field.

    Both the pairs and the two ids inside a pair follow input order. Bad input raises
    ValueError.
    """
    ids, values = _read_accounts(accounts, fields)
    return [(ids[i], ids[j]) for i in range(len(ids)) for j in range(i + 1, len(ids))
            if any(x is not None and x == y for x, y in zip(values[i], values[j]))]


def same_person_groups(accounts: Sequence[Mapping[str, Any]],
                       fields: Sequence[str] = ("name",)) -> list[list[UserId]]:
    """Variant 2: Return all accounts in groups, where chains of matching pairs form a group.

    Groups are ordered by their first account, and ids keep input order inside a group.
    Bad input raises ValueError.
    """
    ids, values = _read_accounts(accounts, fields)
    sets = _Sets(len(ids))
    first_holder: dict[tuple[int, str], int] = {}
    for index, row in enumerate(values):
        for position, value in enumerate(row):
            if value is not None:
                sets.join(first_holder.setdefault((position, value), index), index)
    groups: dict[int, list[UserId]] = {}
    for index, account_id in enumerate(ids):
        groups.setdefault(sets.find(index), []).append(account_id)
    return list(groups.values())


# ------------------------------------------------------- variants for merchants

def linked_at_exactly_two_hops(records: Sequence[Record], target_id: str,
                               weights: Mapping[str, int],
                               threshold: int) -> list[tuple[str, int]]:
    """Return (id, score) for each record at two hops that is not a direct link.

    Scores and order follow linked_within_two_hops. Bad input raises ValueError.
    """
    return [(record_id, score)
            for record_id, hops, score
            in linked_within_two_hops(records, target_id, weights, threshold)
            if hops == 2]


def linked_within_two_hops_product(records: Sequence[Record], target_id: str,
                                   weights: Mapping[str, int],
                                   threshold: int) -> list[tuple[str, int, Fraction]]:
    """Return (id, hops, confidence) for each record at one or two hops.

    The confidence of one link is its score divided by the sum of all weights. A two
    hop result gets the largest product of two link confidences over its paths. The
    threshold applies to the score of each link. Order and errors follow
    linked_within_two_hops.
    """
    names, points = _check_rule(weights, threshold)
    ids, rows = _read_all(records, names)
    target = _find(ids, target_id)
    total = sum(points)
    direct = _direct(rows, target, points, threshold)
    second = _second_hop(rows, target, direct, _linking_subsets(points, threshold),
                         lambda first, last: first * last)
    result = []
    for index, record_id in enumerate(ids):
        if index in direct:
            result.append((record_id, 1, Fraction(direct[index], total)))
        elif index in second:
            result.append((record_id, 2, Fraction(second[index], total * total)))
    return result


def linked_by_all_fields(records: Sequence[Record], target_id: str,
                         fields: Sequence[str]) -> list[str]:
    """Return the ids of records that equal the target on every listed field.

    A missing value equals nothing. Ids come back in input order, without the target.
    Bad input raises ValueError.
    """
    names = _check_fields(fields)
    ids, rows = _read_all(records, names)
    target = _find(ids, target_id)
    return [ids[i] for i in _direct(rows, target, [1] * len(names), len(names))]


def linked_transitively(records: Sequence[Record], target_id: str,
                        weights: Mapping[str, int], threshold: int) -> list[tuple[str, int]]:
    """Return (id, hops) for each record that a chain of links connects to the target.

    Hops is the smallest number of links in such a chain. Pairs come back in input
    order, without the target. Bad input raises ValueError.
    """
    names, points = _check_rule(weights, threshold)
    ids, rows = _read_all(records, names)
    target = _find(ids, target_id)
    subsets = _smallest_subsets(points, threshold)
    hops = _spread(rows, target, subsets, _buckets(rows, subsets))
    return [(ids[i], hops[i]) for i in range(len(ids)) if i in hops and i != target]


def link_groups(records: Sequence[Record], weights: Mapping[str, int],
                threshold: int) -> list[list[str]]:
    """Return all records split into groups, where chains of links join a group.

    Groups are ordered by their first record, and ids keep input order inside a
    group. A record with no link is a group of one. Bad input raises ValueError.
    """
    names, points = _check_rule(weights, threshold)
    ids, rows = _read_all(records, names)
    subsets = _smallest_subsets(points, threshold)
    tables = _buckets(rows, subsets)
    seen: set[int] = set()
    groups = []
    for start in range(len(ids)):
        if start not in seen:
            members = _spread(rows, start, subsets, tables)
            seen.update(members)
            groups.append([ids[i] for i in sorted(members)])
    return groups


class MerchantDirectory:
    """Holds merchant records that arrive over time and answers link queries."""

    def __init__(self, weights: Mapping[str, int], threshold: int) -> None:
        """Set the scoring rule. A bad rule raises ValueError."""
        self._fields, self._points = _check_rule(weights, threshold)
        self._threshold = threshold
        self._rows: dict[str, _Row] = {}
        self._order: dict[str, int] = {}
        self._holders: dict[tuple[int, str], list[str]] = defaultdict(list)

    def add(self, record: Record) -> None:
        """Store one record. A bad record or a known id raises ValueError and stores nothing."""
        record_id, row = _read_record(record, self._fields)
        if record_id in self._rows:
            raise ValueError(f"id already stored: {record_id!r}")
        self._order[record_id] = len(self._order)
        self._rows[record_id] = row
        for position, value in enumerate(row):
            if value is not None:
                self._holders[position, value].append(record_id)

    def direct_links(self, target_id: str) -> list[tuple[str, int]]:
        """Return what linked_by_score returns for the records stored so far."""
        if target_id not in self._rows:
            raise ValueError(f"unknown target id: {target_id!r}")
        scores: dict[str, int] = defaultdict(int)
        for position, value in enumerate(self._rows[target_id]):
            if value is not None:
                for other in self._holders[position, value]:
                    scores[other] += self._points[position]
        scores.pop(target_id, None)
        kept = [(other, s) for other, s in scores.items() if s >= self._threshold]
        kept.sort(key=lambda pair: self._order[pair[0]])
        return kept
