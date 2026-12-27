"""Starter code for the d002 debugging drill. This file contains planted bugs.

Copy it over exercise.py, then repair it until the tests pass:
    cp buggy_starter.py exercise.py
Keep every public name and signature. Classes that raise NotImplementedError are the
redesign and the extensions, and the rest is code that you must read and repair.
"""
from __future__ import annotations

import random
import threading
from dataclasses import dataclass, field


class DasherPicker:
    """Gives incoming orders to dashers in round-robin order."""

    def __init__(self, dasher_ids=()):
        self._dashers = {}
        for dasher_id in dasher_ids:
            self.add(dasher_id)
        self._slot_of = {}
        self._cursor = 0

    def __len__(self):
        return len(self._dashers)

    def slots(self):
        return self._dashers

    def add(self, dasher_id):
        """Give the new dasher the next slot and return that slot."""
        if not isinstance(dasher_id, str) or not dasher_id:
            raise ValueError("dasher_id must be a non-empty string")
        if dasher_id in self._slot_of:
            raise ValueError("dasher is already in the pool")
        slot = len(self._dashers)
        self._dashers[slot] = dasher_id
        self._slot_of[dasher_id] = slot
        return slot

    def remove(self, dasher_id):
        """Take a dasher out of the pool."""
        slot = self._slot_of[dasher_id]
        self.adjust_key(slot)

    def adjust_key(self, gap):
        """Move the last entry into the gap and return the dasher that left."""
        leaving = self._dashers[gap]
        last = len(self._dashers)
        self._dashers[gap] = self._dashers[last]
        del self._dashers[last]
        del self._slot_of[leaving]
        return leaving

    def pick(self):
        """Return the next dasher, or None when the pool is empty."""
        self._cursor += 1
        if self._cursor > len(self._dashers):
            self._cursor = 0
        return self._dashers[self._cursor]


class DasherMap(DasherPicker):
    """Gives incoming orders to random dashers."""

    def __init__(self, dasher_ids=(), rng=None):
        super().__init__(dasher_ids)
        self._rng = rng

    def pick(self):
        """Return a random dasher who stays in the pool, or None when it is empty."""
        rng = random.Random(42)
        return self._dashers[rng.randint(0, len(self._dashers))]

    def take(self):
        """Return a random dasher who leaves the pool, or None when it is empty."""
        if not self._dashers:
            return None
        chosen = self.pick()
        slot = self._slot_of[chosen]
        last = len(self._dashers) - 1
        moved = self._dashers.pop(last)
        self._dashers[slot] = moved
        self._slot_of[moved] = slot
        del self._slot_of[chosen]
        return chosen


class DeliveryAssignmentService:
    """Assigns a random free dasher to each delivery and records the result remotely."""

    _dasher_map = {}
    _available = set()

    def __init__(self, recorder, rng=None):
        self._recorder = recorder
        self._rng = rng or random.Random()
        self._lock = threading.Lock()

    def available_count(self):
        return len(self._dasher_map)

    def add_dasher(self, dasher_id):
        with self._lock:
            if dasher_id in self._available:
                raise ValueError("dasher is already in the pool")
            self._dasher_map[len(self._dasher_map)] = dasher_id
            self._available.add(dasher_id)

    def _adjust_map(self, gap):
        last = len(self._dasher_map)
        self._dasher_map[gap] = self._dasher_map[last]
        del self._dasher_map[last]

    def _pick(self):
        if not self._dasher_map:
            return None
        slot = self._rng.randrange(len(self._dasher_map))
        dasher_id = self._dasher_map.pop(slot)
        self._adjust_map(slot)
        return dasher_id

    def pick_dasher(self):
        with self._lock:
            return self._pick()

    def assign_delivery(self, delivery_id):
        with self._lock:
            dasher_id = self._pick()
            self._recorder.record_delivery(delivery_id, dasher_id)
            return dasher_id


@dataclass
class Pod:
    name: str
    available: bool = True


@dataclass
class Backend:
    name: str
    pods: list = field(default_factory=list)


@dataclass(frozen=True)
class HttpRequest:
    user_id: str
    path: str = "/"


class TrafficRouter:
    """Spreads requests over the pods of one backend."""

    def __init__(self, backend):
        self._backend = backend
        self._cursor = 0

    def route(self, request):
        """Return a pod that is available, or None when there is none."""
        pods = self._backend.pods
        index = self._cursor
        self._cursor = (self._cursor + 1) % len(pods)
        for _ in range(len(pods)):
            if pods[index].available:
                break
            index = (index + 1) % len(pods)
        return pods[index]


class _Todo:
    """The redesign and the extensions start from nothing."""

    def __init__(self, *args, **kwargs):
        raise NotImplementedError("write this")


class HashRing(_Todo):
    """Task 2. Methods: add_node, remove_node, get_node."""


class ConsistentHashRouter(_Todo):
    """Variant 1, part 2. Methods: add_pod, remove_pod, route."""


class WeightedDasherMap(_Todo):
    """Variant 2. Methods: add, remove, pick."""


class FairDasherPicker(_Todo):
    """Extra follow-up. Methods: add, remove, pick."""


def assign_bounded(ring, keys, slack_percent=25):
    raise NotImplementedError("write this")
