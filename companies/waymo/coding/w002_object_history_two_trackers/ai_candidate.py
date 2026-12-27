"""Merge object histories from two tracking systems.

Every (system, object_id) pair is a node and every link is an edge, so a physical object is one
connected component. Union-find maintains the components, and each root owns its records.
"""
from __future__ import annotations

import math
from bisect import insort
from collections.abc import Hashable, Iterable, Mapping
from dataclasses import dataclass, field
from operator import itemgetter

SYSTEMS = ("A", "B")


@dataclass(frozen=True)
class Observation:
    """One record from one tracking system."""

    system: str
    object_id: str
    timestamp: int | float
    metadata: Mapping[str, object] = field(default_factory=dict)


Key = tuple[str, str]  # (system, object_id)
_Entry = tuple[float, int, Observation]  # (timestamp, arrival number, observation)


def _validate_key(system: str, object_id: str) -> Key:
    """Return (system, object_id), or raise ValueError if either part is invalid."""
    if system not in SYSTEMS:
        raise ValueError(f"unknown system {system!r}, expected one of {SYSTEMS}")
    if not isinstance(object_id, str) or not object_id:
        raise ValueError(f"object ID must be a non-empty string, got {object_id!r}")
    return (system, object_id)


def _validate_observation(obs: Observation) -> Key:
    """Return the key of a record, or raise ValueError if the record is invalid."""
    key = _validate_key(obs.system, obs.object_id)
    t = obs.timestamp
    if isinstance(t, bool) or not isinstance(t, (int, float)):
        raise ValueError(f"timestamp must be an int or a float, got {t!r}")
    if isinstance(t, float) and not math.isfinite(t):
        raise ValueError(f"timestamp must be finite, got {t!r}")
    return key


class _UnionFind:
    """Union-find with union by size and iterative path compression."""

    def __init__(self) -> None:
        self._parent: dict[Hashable, Hashable] = {}
        self._size: dict[Hashable, int] = {}

    def __contains__(self, key: Hashable) -> bool:
        return key in self._parent

    def __iter__(self):
        return iter(self._parent)

    def add(self, key: Hashable) -> None:
        """Register a key as its own group if it is new."""
        if key not in self._parent:
            self._parent[key] = key
            self._size[key] = 1

    def find(self, key: Hashable) -> Hashable:
        """Return the root of a registered key."""
        root = key
        while self._parent[root] != root:
            root = self._parent[root]
        while self._parent[key] != root:
            self._parent[key], key = root, self._parent[key]
        return root

    def union(self, x: Hashable, y: Hashable) -> tuple[Hashable, Hashable] | None:
        """Join two groups and return (kept root, absorbed root), or None if already joined."""
        self.add(x)
        self.add(y)
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return None
        if self._size[rx] < self._size[ry]:
            rx, ry = ry, rx
        self._parent[ry] = rx
        self._size[rx] += self._size.pop(ry)
        return rx, ry


class ObjectTracker:
    """Tracker for many-to-many links, with cheap writes and a sort on every query."""

    def __init__(self) -> None:
        self._groups = _UnionFind()
        self._records: dict[Hashable, list[_Entry]] = {}
        self._arrivals = 0

    def addLink(self, a_id: str, b_id: str) -> None:
        """State that an ID of system A and an ID of system B name the same object."""
        a_key, b_key = _validate_key("A", a_id), _validate_key("B", b_id)
        joined = self._groups.union(a_key, b_key)
        if joined is None:
            return
        kept, absorbed = joined
        target = self._records.pop(kept, [])
        source = self._records.pop(absorbed, [])
        if len(target) < len(source):
            target, source = source, target
        target.extend(source)
        if target:
            self._records[kept] = target

    def addObservation(self, observation: Observation) -> None:
        """Store one record from either system."""
        key = _validate_observation(observation)
        self._groups.add(key)
        entry = (observation.timestamp, self._arrivals, observation)
        self._arrivals += 1
        self._records.setdefault(self._groups.find(key), []).append(entry)

    def getHistory(self, system: str, object_id: str) -> list[Observation]:
        """Return all records of the object that this ID names, earliest first."""
        key = _validate_key(system, object_id)
        if key not in self._groups:
            return []
        entries = self._records.get(self._groups.find(key), [])
        return [obs for _, _, obs in sorted(entries, key=itemgetter(0))]


class FastQueryObjectTracker:
    """Tracker that keeps every history sorted, so a query only copies it."""

    def __init__(self) -> None:
        self._groups = _UnionFind()
        self._timelines: dict[Hashable, list[_Entry]] = {}
        self._arrivals = 0

    def addLink(self, a_id: str, b_id: str) -> None:
        """State that an ID of system A and an ID of system B name the same object."""
        a_key, b_key = _validate_key("A", a_id), _validate_key("B", b_id)
        joined = self._groups.union(a_key, b_key)
        if joined is None:
            return
        kept, absorbed = joined
        timeline = self._timelines.pop(kept, [])
        timeline.extend(self._timelines.pop(absorbed, []))
        timeline.sort()  # Timsort merges the two sorted runs in linear time
        if timeline:
            self._timelines[kept] = timeline

    def addObservation(self, observation: Observation) -> None:
        """Store one record from either system."""
        key = _validate_observation(observation)
        self._groups.add(key)
        timeline = self._timelines.setdefault(self._groups.find(key), [])
        entry = (observation.timestamp, self._arrivals, observation)
        self._arrivals += 1
        if not timeline or timeline[-1] < entry:
            timeline.append(entry)
        else:
            insort(timeline, entry)

    def getHistory(self, system: str, object_id: str) -> list[Observation]:
        """Return all records of the object that this ID names, earliest first."""
        key = _validate_key(system, object_id)
        if key not in self._groups:
            return []
        return [obs for _, _, obs in self._timelines.get(self._groups.find(key), [])]


def build_histories(
    links: Iterable[tuple[str, str]], observations: Iterable[Observation]
) -> dict[Key, tuple[Observation, ...]]:
    """Return a dict from every (system, ID) in the input to its object's full history."""
    groups = _UnionFind()
    for a_id, b_id in links:
        groups.union(_validate_key("A", a_id), _validate_key("B", b_id))

    records = list(observations)
    for obs in records:
        groups.add(_validate_observation(obs))

    # Sort once globally, then deal the records out so that every timeline is already ordered.
    timelines: dict[Hashable, list[Observation]] = {}
    for obs in sorted(records, key=lambda o: float(o.timestamp)):
        root = groups.find((obs.system, obs.object_id))
        timelines.setdefault(root, []).append(obs)

    shared = {root: tuple(timeline) for root, timeline in timelines.items()}
    return {key: shared.get(groups.find(key), ()) for key in groups}


class OneToOneObjectTracker:
    """Tracker for strict one-to-one links. A conflicting link raises ValueError."""

    def __init__(self) -> None:
        self._partner: dict[Key, Key] = {}
        self._records: dict[Key, list[_Entry]] = {}
        self._arrivals = 0

    def addLink(self, a_id: str, b_id: str) -> None:
        """State that an ID of system A and an ID of system B name the same object."""
        a_key, b_key = _validate_key("A", a_id), _validate_key("B", b_id)
        if self._partner.get(a_key, b_key) != b_key:
            raise ValueError(f"{a_id!r} is already linked to {self._partner[a_key][1]!r}")
        self._partner[a_key] = b_key
        self._partner[b_key] = a_key

    def addObservation(self, observation: Observation) -> None:
        """Store one record from either system."""
        key = _validate_observation(observation)
        entry = (observation.timestamp, self._arrivals, observation)
        self._arrivals += 1
        self._records.setdefault(key, []).append(entry)

    def getHistory(self, system: str, object_id: str) -> list[Observation]:
        """Return all records of the object that this ID names, earliest first."""
        key = _validate_key(system, object_id)
        entries = list(self._records.get(key, []))
        partner = self._partner.get(key)
        if partner is not None:
            entries.extend(self._records.get(partner, []))
        return [obs for _, _, obs in sorted(entries)]
