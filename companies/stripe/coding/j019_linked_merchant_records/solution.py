"""Linked merchant records: direct links, scored links, two hops, and variants."""

from __future__ import annotations

from collections import defaultdict, deque
from fractions import Fraction
from typing import Callable, Mapping, Optional, Sequence

Record = Mapping[str, Optional[str]]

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


def _read_record(record: Record, fields: Sequence[str]) -> tuple[str, _Row]:
    if not isinstance(record, Mapping):
        raise ValueError("a record must be a mapping")
    record_id = record.get("id")
    if not isinstance(record_id, str) or not record_id:
        raise ValueError("a record needs a non-empty string id")
    row = []
    for name in fields:
        value = record.get(name)
        if value is not None and not isinstance(value, str):
            raise ValueError(f"field {name!r} of {record_id!r} must be a string or None")
        row.append(value or None)  # the empty string counts as missing
    return record_id, tuple(row)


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


def _find(ids: Sequence[str], target_id: str) -> int:
    for index, record_id in enumerate(ids):
        if record_id == target_id:
            return index
    raise ValueError(f"unknown target id: {target_id!r}")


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


# --------------------------------------------------------------- the 3 parts

def linked_by_any_field(records: Sequence[Record], target_id: str,
                        fields: Sequence[str] = ("email", "name")) -> list[str]:
    """Return the ids of records that share at least one listed field with the target.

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


# ------------------------------------------------------------------ variants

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


def _spread(rows: Sequence[_Row], start: int, subsets: Sequence[_Subset],
            tables: list[dict]) -> dict[int, int]:
    """Map every record reachable from start to its hop count. Consumes the tables."""
    hops = {start: 0}
    queue = deque([start])
    while queue:
        index = queue.popleft()
        for table, (chosen, _) in zip(tables, subsets):
            key = _key(rows[index], chosen)
            # A bucket is emptied on first use, so no pair is looked at twice.
            for other in table.pop(key, ()) if key is not None else ():
                if other not in hops:
                    hops[other] = hops[index] + 1
                    queue.append(other)
    return hops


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
