"""w002: Merge object histories across two tracking systems."""
from __future__ import annotations

import math
from bisect import insort
from collections import deque
from collections.abc import Hashable, Iterable, Mapping
from dataclasses import dataclass, field

SYSTEMS = ("A", "B")


@dataclass(frozen=True)
class Observation:
    """One record from one tracking system."""

    system: str
    object_id: str
    timestamp: int | float
    metadata: Mapping[str, object] = field(default_factory=dict)


Key = tuple[str, str]  # (system, object_id)


def _check_key(system: str, object_id: str) -> Key:
    """Validate a system name and an ID, and return them as one key."""
    if system not in SYSTEMS:
        raise ValueError(f"system must be one of {SYSTEMS}, got {system!r}")
    if not isinstance(object_id, str) or not object_id:
        raise ValueError(f"object ID must be a non-empty string, got {object_id!r}")
    return (system, object_id)


def _check_observation(obs: Observation) -> Key:
    """Validate a record and return the key that it belongs to."""
    key = _check_key(obs.system, obs.object_id)
    t = obs.timestamp
    if isinstance(t, bool) or not isinstance(t, (int, float)):
        raise ValueError(f"timestamp must be an int or a float, got {t!r}")
    # NaN has no place in an ordering, and infinity is not a real time.
    if isinstance(t, float) and not math.isfinite(t):
        raise ValueError(f"timestamp must be finite, got {t!r}")
    return key


# An entry is (timestamp, arrival number, observation). Arrival numbers are unique, so tuple
# comparison never reaches the observation, and equal timestamps keep their arrival order.
_Entry = tuple[float, int, Observation]


class _DisjointKeys:
    """Union-find over arbitrary hashable keys. Unseen keys are added by find()."""

    def __init__(self) -> None:
        self._parent: dict[Hashable, Hashable] = {}
        self._size: dict[Hashable, int] = {}

    def __contains__(self, key: Hashable) -> bool:
        return key in self._parent

    def find(self, key: Hashable) -> Hashable:
        parent = self._parent
        if key not in parent:
            parent[key] = key
            self._size[key] = 1
            return key
        while parent[key] != key:
            parent[key] = parent[parent[key]]  # path halving, so no recursion is needed
            key = parent[key]
        return key

    def union(self, x: Hashable, y: Hashable) -> tuple[Hashable, Hashable] | None:
        """Join two groups. Return (kept root, absorbed root), or None if already joined."""
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return None
        if self._size[rx] < self._size[ry]:
            rx, ry = ry, rx
        self._parent[ry] = rx
        self._size[rx] += self._size.pop(ry)
        return rx, ry


class ObjectTracker:
    """Base problem."""

    def __init__(self) -> None:
        self._groups = _DisjointKeys()
        self._buckets: dict[Hashable, list[_Entry]] = {}  # group root -> its entries
        self._arrivals = 0

    def addLink(self, a_id: str, b_id: str) -> None:
        """State that an ID of system A and an ID of system B name the same object."""
        a_key, b_key = _check_key("A", a_id), _check_key("B", b_id)
        joined = self._groups.union(a_key, b_key)
        if joined is None:
            return
        kept, absorbed = joined
        large = self._buckets.pop(kept, [])
        small = self._buckets.pop(absorbed, [])
        if len(large) < len(small):
            large, small = small, large
        large.extend(small)  # only the shorter list is copied
        if large:
            self._buckets[kept] = large

    def addObservation(self, observation: Observation) -> None:
        """Store one record from either system."""
        key = _check_observation(observation)
        root = self._groups.find(key)
        entry = (observation.timestamp, self._arrivals, observation)
        self._arrivals += 1
        self._buckets.setdefault(root, []).append(entry)

    def getHistory(self, system: str, object_id: str) -> list[Observation]:
        """Return all records of the object that this ID names, earliest first."""
        key = _check_key(system, object_id)
        if key not in self._groups:  # a query must not register a new ID
            return []
        bucket = self._buckets.get(self._groups.find(key), [])
        return [obs for _, _, obs in sorted(bucket)]


class FastQueryObjectTracker:
    """Variant 2: The contract of ObjectTracker, for a workload that is mostly getHistory calls."""

    def __init__(self) -> None:
        self._groups = _DisjointKeys()
        self._buckets: dict[Hashable, list[_Entry]] = {}  # every list stays sorted
        self._arrivals = 0

    def addLink(self, a_id: str, b_id: str) -> None:
        """State that an ID of system A and an ID of system B name the same object."""
        a_key, b_key = _check_key("A", a_id), _check_key("B", b_id)
        joined = self._groups.union(a_key, b_key)
        if joined is None:
            return
        kept, absorbed = joined
        merged = self._buckets.pop(kept, [])
        merged.extend(self._buckets.pop(absorbed, []))
        # The list is now two sorted runs. Timsort finds both runs and merges them in linear time.
        merged.sort()
        if merged:
            self._buckets[kept] = merged

    def addObservation(self, observation: Observation) -> None:
        """Store one record from either system."""
        key = _check_observation(observation)
        bucket = self._buckets.setdefault(self._groups.find(key), [])
        entry = (observation.timestamp, self._arrivals, observation)
        self._arrivals += 1
        if not bucket or bucket[-1] < entry:
            bucket.append(entry)  # the usual case for a live stream
        else:
            insort(bucket, entry)

    def getHistory(self, system: str, object_id: str) -> list[Observation]:
        """Return all records of the object that this ID names, earliest first."""
        key = _check_key(system, object_id)
        if key not in self._groups:
            return []
        return [obs for _, _, obs in self._buckets.get(self._groups.find(key), [])]


def build_histories(
    links: Iterable[tuple[str, str]], observations: Iterable[Observation]
) -> dict[Key, tuple[Observation, ...]]:
    """Variant 1: Return a dict from every (system, ID) in the input to its object's full history."""
    neighbors: dict[Key, list[Key]] = {}
    for a_id, b_id in links:
        a_key, b_key = _check_key("A", a_id), _check_key("B", b_id)
        neighbors.setdefault(a_key, []).append(b_key)
        neighbors.setdefault(b_key, []).append(a_key)
    records = list(observations)
    for obs in records:
        neighbors.setdefault(_check_observation(obs), [])

    # Label every key with the number of its connected component.
    component: dict[Key, int] = {}
    count = 0
    for start in neighbors:
        if start in component:
            continue
        component[start] = count
        queue = deque([start])
        while queue:
            for nxt in neighbors[queue.popleft()]:
                if nxt not in component:
                    component[nxt] = count
                    queue.append(nxt)
        count += 1

    # One stable sort of the whole input leaves every component's list in order.
    timelines: list[list[Observation]] = [[] for _ in range(count)]
    for obs in sorted(records, key=lambda o: o.timestamp):
        timelines[component[(obs.system, obs.object_id)]].append(obs)
    shared = [tuple(timeline) for timeline in timelines]
    return {key: shared[number] for key, number in component.items()}


class OneToOneObjectTracker:
    """Variant 3: Each ID has at most one partner, and addLink raises ValueError on a conflict."""

    def __init__(self) -> None:
        self._partner: dict[Key, Key] = {}
        self._entries: dict[Key, list[_Entry]] = {}
        self._arrivals = 0

    def addLink(self, a_id: str, b_id: str) -> None:
        """State that an ID of system A and an ID of system B name the same object."""
        a_key, b_key = _check_key("A", a_id), _check_key("B", b_id)
        # Both sides are checked before anything is written, so a failed call changes nothing.
        if self._partner.get(a_key, b_key) != b_key or self._partner.get(b_key, a_key) != a_key:
            raise ValueError(f"link {a_id!r} to {b_id!r} conflicts with an earlier link")
        self._partner[a_key] = b_key
        self._partner[b_key] = a_key

    def addObservation(self, observation: Observation) -> None:
        """Store one record from either system."""
        key = _check_observation(observation)
        self._entries.setdefault(key, []).append(
            (observation.timestamp, self._arrivals, observation))
        self._arrivals += 1

    def getHistory(self, system: str, object_id: str) -> list[Observation]:
        """Return all records of the object that this ID names, earliest first."""
        key = _check_key(system, object_id)
        entries = list(self._entries.get(key, []))
        partner = self._partner.get(key)
        if partner is not None:
            entries += self._entries.get(partner, [])
        return [obs for _, _, obs in sorted(entries)]
