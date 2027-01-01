"""Find, group and merge user records that share attribute values."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Optional

Record = Mapping[str, Optional[str]]

NEW = "new"
DUPLICATE = "duplicate"

_ASCII_DIGITS = frozenset("0123456789")
_PHONE_PUNCTUATION = frozenset(" +-.()")


def _check_identifiers(identifiers: Optional[Sequence[str]]) -> Optional[tuple[str, ...]]:
    if identifiers is None:
        return None
    # A bare string would be read as a list of one-letter attributes.
    if isinstance(identifiers, str):
        raise ValueError("identifiers must be a list of names, not one string")
    names = tuple(identifiers)
    if not names:
        raise ValueError("at least one identifier is required")
    if any(not isinstance(name, str) or not name for name in names):
        raise ValueError("every identifier must be a non-empty string")
    if len(set(names)) != len(names):
        raise ValueError("identifiers must not repeat")
    return names


def _present_values(
    record: Record, names: Optional[tuple[str, ...]]
) -> list[tuple[str, str]]:
    """Return the (attribute, value) pairs that are not missing.

    When names is None, every attribute of the record is read.
    """
    pairs = []
    for attribute in record if names is None else names:
        if not isinstance(attribute, str) or not attribute:
            raise ValueError("every attribute name must be a non-empty string")
        value = record.get(attribute)
        if value is None:
            continue
        if not isinstance(value, str):
            raise ValueError(f"{attribute} must be a string or None")
        if value:
            pairs.append((attribute, value))
    return pairs


class _DisjointSets:
    """Union-find that also tracks the smallest member of each set."""

    def __init__(self) -> None:
        self._parent: list[int] = []
        self._size: list[int] = []
        self._smallest: list[int] = []

    def __len__(self) -> int:
        return len(self._parent)

    def add(self) -> int:
        index = len(self._parent)
        self._parent.append(index)
        self._size.append(1)
        self._smallest.append(index)
        return index

    def _root(self, index: int) -> int:
        # Path halving is a loop, so long chains cannot hit the recursion limit.
        parent = self._parent
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(self, a: int, b: int) -> None:
        a, b = self._root(a), self._root(b)
        if a == b:
            return
        if self._size[a] < self._size[b]:
            a, b = b, a
        self._parent[b] = a
        self._size[a] += self._size[b]
        self._smallest[a] = min(self._smallest[a], self._smallest[b])

    def smallest(self, index: int) -> int:
        return self._smallest[self._root(index)]


def find_duplicates(
    records: Sequence[Record], identifiers: Optional[Sequence[str]] = None
) -> list[int]:
    """Return the indices of the duplicate records, smallest first.

    A record is a duplicate when it holds a value that an earlier registered
    record owns for the same attribute. A duplicate registers nothing.
    identifiers names the attributes that count, and None means all of them.
    Raise ValueError for a bad identifier list or a non-string value.
    """
    owners = find_owners(records, identifiers)
    return [index for index, owner in enumerate(owners) if owner is not None]


def find_owners(
    records: Sequence[Record], identifiers: Optional[Sequence[str]] = None
) -> list[Optional[int]]:
    """Return, per record, the smallest index that owns one of its values, or None.

    The rules are those of find_duplicates, so None marks a registered record.
    Raise ValueError for bad input.
    """
    names = _check_identifiers(identifiers)
    owner: dict[tuple[str, str], int] = {}
    result: list[Optional[int]] = []
    for index, record in enumerate(records):
        pairs = _present_values(record, names)
        hits = [owner[pair] for pair in pairs if pair in owner]
        if hits:
            result.append(min(hits))
        else:
            result.append(None)
            for pair in pairs:
                owner[pair] = index
    return result


def label_records(
    records: Sequence[Record], identifiers: Optional[Sequence[str]] = None
) -> list[str]:
    """Return NEW or DUPLICATE for each record, in input order.

    Here a record is a duplicate when it collides with any earlier record, even
    one that is a duplicate itself. Raise ValueError for bad input.
    """
    return [
        NEW if hit is None else DUPLICATE
        for hit in first_collisions(records, identifiers)
    ]


def first_collisions(
    records: Sequence[Record], identifiers: Optional[Sequence[str]] = None
) -> list[Optional[int]]:
    """Return, per record, the earliest earlier index it collides with, or None.

    Two records collide when they hold the same value for the same identifier.
    Raise ValueError for a bad identifier list or a non-string value.
    """
    names = _check_identifiers(identifiers)
    first_holder: dict[tuple[str, str], int] = {}
    result: list[Optional[int]] = []
    for index, record in enumerate(records):
        pairs = _present_values(record, names)
        hits = [first_holder[pair] for pair in pairs if pair in first_holder]
        result.append(min(hits) if hits else None)
        for pair in pairs:
            first_holder.setdefault(pair, index)
    return result


def group_records(
    records: Sequence[Record], identifiers: Optional[Sequence[str]] = None
) -> list[list[int]]:
    """Return groups of record indices linked by a chain of collisions.

    Indices rise inside a group, and groups are ordered by smallest index.
    Raise ValueError for bad input.
    """
    directory = UserDirectory(identifiers)
    for record in records:
        directory.register(record)
    groups: dict[int, list[int]] = {}
    # Each group is first met at its smallest index, so the order is right.
    for index in range(len(records)):
        groups.setdefault(directory.group_of(index), []).append(index)
    return list(groups.values())


def label_records_final(
    records: Sequence[Record], identifiers: Optional[Sequence[str]] = None
) -> list[str]:
    """Return labels where only the earliest record of each group is "new".

    Groups are those of group_records. Raise ValueError for bad input.
    """
    labels = [DUPLICATE] * len(records)
    for group in group_records(records, identifiers):
        labels[group[0]] = NEW
    return labels


def merge_records(
    records: Sequence[Record], identifiers: Optional[Sequence[str]] = None
) -> list[dict[str, list[str]]]:
    """Return one profile per group, in the order of group_records.

    A profile maps each attribute to its distinct values in record order.
    Attributes with no value are left out. Raise ValueError for bad input,
    including a non-string value of any attribute.
    """
    profiles = []
    for group in group_records(records, identifiers):
        # Inner dictionaries act as ordered sets.
        merged: dict[str, dict[str, None]] = {}
        for index in group:
            record = records[index]
            for attribute, value in _present_values(record, None):
                merged.setdefault(attribute, {})[value] = None
        profiles.append({name: list(values) for name, values in merged.items()})
    return profiles


class UserDirectory:
    """Accept records one at a time and answer questions about their groups."""

    def __init__(self, identifiers: Optional[Sequence[str]] = None) -> None:
        """Start empty. Raise ValueError for a bad identifier list."""
        self._identifiers = _check_identifiers(identifiers)
        self._sets = _DisjointSets()
        self._holder: dict[tuple[str, str], int] = {}

    def register(self, record: Record) -> str:
        """Store the record under the next index and return NEW or DUPLICATE.

        The label is DUPLICATE when the record collides with any stored record.
        Raise ValueError for a non-string value, and store nothing in that case.
        """
        # Validation comes first, so a bad record leaves no trace.
        pairs = _present_values(record, self._identifiers)
        index = self._sets.add()
        label = NEW
        for pair in pairs:
            holder = self._holder.setdefault(pair, index)
            if holder != index:
                label = DUPLICATE
                self._sets.union(holder, index)
        return label

    def group_of(self, index: int) -> int:
        """Return the smallest index in the current group of this record.

        Raise ValueError when no record has this index.
        """
        if isinstance(index, bool) or not isinstance(index, int):
            raise ValueError("index must be an integer")
        if not 0 <= index < len(self._sets):
            raise ValueError("unknown record index")
        return self._sets.smallest(index)


def normalize_value(attribute: str, value: str) -> str:
    """Return the standard form of a value.

    An "email" is trimmed and lowercased. A "phone" keeps only its digits 0 to
    9. Other attributes are trimmed. Raise ValueError when a phone holds
    anything except those digits, spaces and the characters + - . ( ), or when
    the value is not a string.
    """
    if not isinstance(value, str):
        raise ValueError(f"{attribute} must be a string")
    if attribute == "email":
        return value.strip().lower()
    if attribute == "phone":
        for char in value:
            if char not in _ASCII_DIGITS and char not in _PHONE_PUNCTUATION:
                raise ValueError(f"unexpected character in phone: {char!r}")
        return "".join(char for char in value if char in _ASCII_DIGITS)
    return value.strip()
