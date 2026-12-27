"""d002: Debugging round: dasher picker and load balancer (reference solution).

The file holds the repaired round-robin picker, the random and weighted pickers, the
delivery assignment service, the traffic router, and the consistent hashing redesign.
"""
from __future__ import annotations

import bisect
import hashlib
import random
import threading
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Callable, Iterable, Protocol, Sequence


def _check_name(value: object, what: str) -> None:
    """Reject anything that is not a non-empty string."""
    if not isinstance(value, str) or not value:
        raise ValueError(f"{what} must be a non-empty string, got {value!r}")


# ---------------------------------------------------------------------------
# Base problem: the round-robin picker
# ---------------------------------------------------------------------------
class DasherPicker:
    """Base problem.

    Invariants that hold between calls:
      1. The keys of _dashers are exactly 0 .. n-1.
      2. _slot_of[d] == s if and only if _dashers[s] == d.
      3. 0 <= _cursor < n, or _cursor == 0 when the pool is empty.
    """

    def __init__(self, dasher_ids: Iterable[str] = ()) -> None:
        # Every field exists before add() runs, because add() reads both maps.
        self._dashers: dict[int, str] = {}
        self._slot_of: dict[str, int] = {}
        self._cursor = 0
        for dasher_id in dasher_ids:
            self.add(dasher_id)

    def __len__(self) -> int:
        return len(self._dashers)

    def slots(self) -> dict[int, str]:
        """Return a copy of the slot-to-dasher map."""
        return dict(self._dashers)

    def add(self, dasher_id: str) -> int:
        """Return the slot given to the new dasher, which is the next unused integer."""
        _check_name(dasher_id, "dasher_id")
        if dasher_id in self._slot_of:
            raise ValueError(f"dasher {dasher_id!r} is already in the pool")
        slot = len(self._dashers)
        self._dashers[slot] = dasher_id
        self._slot_of[dasher_id] = slot
        return slot

    def remove(self, dasher_id: str) -> None:
        """Raise KeyError when the dasher is not in the pool."""
        if dasher_id not in self._slot_of:
            raise KeyError(dasher_id)
        self.adjust_key(self._slot_of[dasher_id])

    def adjust_key(self, gap: int) -> str:
        """Return the dasher that left slot `gap` after the last entry has filled it."""
        # The range check matters: a caller must not reach a slot that does not exist.
        if type(gap) is not int or not 0 <= gap < len(self._dashers):
            raise ValueError(f"slot {gap!r} is outside 0..{len(self._dashers) - 1}")
        leaving = self._dashers[gap]
        last = len(self._dashers) - 1  # read the size before anything is deleted
        moved = self._dashers[last]
        # When gap == last these two writes are harmless, and the deletes below undo them.
        self._dashers[gap] = moved
        self._slot_of[moved] = gap
        del self._dashers[last]
        del self._slot_of[leaving]
        if self._cursor >= len(self._dashers):
            self._cursor = 0
        return leaving

    def pick(self) -> str | None:
        """Return the dasher at the cursor, or None when the pool is empty."""
        if not self._dashers:
            return None
        chosen = self._dashers[self._cursor]  # read first, then advance
        self._cursor = (self._cursor + 1) % len(self._dashers)
        return chosen


# ---------------------------------------------------------------------------
# Extra follow-up: a rotation that removals cannot disturb
# ---------------------------------------------------------------------------
class FairDasherPicker:
    """Extra follow-up: a rotation whose sequence survives removals."""

    def __init__(self, dasher_ids: Iterable[str] = ()) -> None:
        # The front of the ordered map is the dasher that has waited longest.
        self._waiting: OrderedDict[str, None] = OrderedDict()
        for dasher_id in dasher_ids:
            self.add(dasher_id)

    def __len__(self) -> int:
        return len(self._waiting)

    def add(self, dasher_id: str) -> None:
        """Raise ValueError when the dasher is already in the pool."""
        _check_name(dasher_id, "dasher_id")
        if dasher_id in self._waiting:
            raise ValueError(f"dasher {dasher_id!r} is already in the pool")
        self._waiting[dasher_id] = None

    def remove(self, dasher_id: str) -> None:
        """Raise KeyError when the dasher is not in the pool."""
        del self._waiting[dasher_id]

    def pick(self) -> str | None:
        """Return the dasher that has waited longest, or None when the pool is empty."""
        if not self._waiting:
            return None
        chosen = next(iter(self._waiting))
        self._waiting.move_to_end(chosen)
        return chosen


# ---------------------------------------------------------------------------
# Variants 2, 3 and 4: random picks
# ---------------------------------------------------------------------------
class DasherMap(DasherPicker):
    """Variants 2, 3 and 4: the same slots, with a random pick."""

    def __init__(self, dasher_ids: Iterable[str] = (), rng: random.Random | None = None) -> None:
        super().__init__(dasher_ids)
        # One generator lives as long as the object. A generator that is seeded again
        # on each call would return the same slot every time.
        self._rng = rng if rng is not None else random.Random()

    def pick(self) -> str | None:
        """Return a uniformly random dasher who stays in the pool, or None when it is empty."""
        if not self._dashers:
            return None
        return self._dashers[self._rng.randrange(len(self._dashers))]  # the end is excluded

    def take(self) -> str | None:
        """Return a uniformly random dasher who leaves the pool, or None when it is empty."""
        if not self._dashers:
            return None
        return self.adjust_key(self._rng.randrange(len(self._dashers)))


class WeightedDasherMap:
    """Variant 2: a random pick in proportion to integer weights."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self._rng = rng if rng is not None else random.Random()
        self._ids: list[str] = []
        self._weights: list[int] = []
        self._slot_of: dict[str, int] = {}
        # A 1-based Fenwick tree: _tree[i] sums the weights of the block that ends at i.
        # Slots are 0-based, so slot s owns tree position s + 1.
        self._tree: list[int] = [0]
        self._total = 0

    def __len__(self) -> int:
        return len(self._ids)

    def add(self, dasher_id: str, weight: int) -> None:
        """Raise ValueError for a repeated dasher or a weight that is not a positive integer."""
        _check_name(dasher_id, "dasher_id")
        if dasher_id in self._slot_of:
            raise ValueError(f"dasher {dasher_id!r} is already in the pool")
        if type(weight) is not int or weight <= 0:
            raise ValueError(f"weight must be a positive integer, got {weight!r}")
        self._slot_of[dasher_id] = len(self._ids)
        self._ids.append(dasher_id)
        self._weights.append(weight)
        self._total += weight
        # The new position covers its own weight plus the blocks directly below it.
        position = len(self._ids)
        block, child, stop = weight, position - 1, position - (position & -position)
        while child > stop:
            block += self._tree[child]
            child -= child & -child
        self._tree.append(block)

    def remove(self, dasher_id: str) -> None:
        """Raise KeyError when the dasher is not in the pool."""
        slot = self._slot_of.pop(dasher_id)
        last = len(self._ids) - 1
        self._total -= self._weights[slot]
        if slot != last:
            change = self._weights[last] - self._weights[slot]
            self._ids[slot] = self._ids[last]
            self._weights[slot] = self._weights[last]
            self._slot_of[self._ids[slot]] = slot
            position = slot + 1
            while position < len(self._tree):
                self._tree[position] += change
                position += position & -position
        # No smaller position covers the last one, so the tail can simply be dropped.
        self._ids.pop()
        self._weights.pop()
        self._tree.pop()

    def pick(self) -> str | None:
        """Return a dasher with probability weight / total weight, or None when it is empty."""
        if not self._ids:
            return None
        ticket = self._rng.randrange(self._total)  # 0 <= ticket < total
        # Find the largest position whose weights sum to at most `ticket`.
        position = 0
        step = 1 << len(self._ids).bit_length()
        while step:
            nxt = position + step
            if nxt < len(self._tree) and self._tree[nxt] <= ticket:
                position = nxt
                ticket -= self._tree[nxt]
            step >>= 1
        return self._ids[position]


# ---------------------------------------------------------------------------
# Variant 5: the delivery assignment service
# ---------------------------------------------------------------------------
class RemoteDeliveryRecordingService(Protocol):
    """The outside service, which the prompt says is correct."""

    def record_delivery(self, delivery_id: str, dasher_id: str) -> None:
        ...


class DeliveryAssignmentService:
    """Variant 5: a pick takes the dasher out of the pool, then the delivery is recorded."""

    def __init__(self, recorder: RemoteDeliveryRecordingService,
                 rng: random.Random | None = None) -> None:
        self._recorder = recorder
        self._rng = rng if rng is not None else random.Random()
        self._lock = threading.Lock()  # guards both maps
        # The maps belong to the instance. A class-level dict would be shared by all services.
        self._dasher_map: dict[int, str] = {}
        self._available: set[str] = set()

    def available_count(self) -> int:
        """Return the number of dashers in the pool."""
        with self._lock:
            return len(self._dasher_map)

    def add_dasher(self, dasher_id: str) -> None:
        """Raise ValueError when the dasher is already in the pool."""
        _check_name(dasher_id, "dasher_id")
        with self._lock:
            if dasher_id in self._available:
                raise ValueError(f"dasher {dasher_id!r} is already in the pool")
            self._dasher_map[len(self._dasher_map)] = dasher_id
            self._available.add(dasher_id)

    def _adjust_map(self, gap: int) -> str:
        """Fill `gap` with the last entry in O(1). The caller must hold the lock."""
        leaving = self._dasher_map[gap]
        self._dasher_map[gap] = self._dasher_map[len(self._dasher_map) - 1]
        del self._dasher_map[len(self._dasher_map) - 1]
        self._available.discard(leaving)
        return leaving

    def pick_dasher(self) -> str | None:
        """Return a uniformly random dasher who leaves the pool, or None when it is empty."""
        with self._lock:
            if not self._dasher_map:
                return None
            return self._adjust_map(self._rng.randrange(len(self._dasher_map)))

    def assign_delivery(self, delivery_id: str) -> str | None:
        """Return the dasher recorded for the delivery, or None when nobody is available."""
        _check_name(delivery_id, "delivery_id")
        dasher_id = self.pick_dasher()
        if dasher_id is None:
            return None
        try:
            # The lock is free here, so a slow remote call blocks only this delivery.
            self._recorder.record_delivery(delivery_id, dasher_id)
        except Exception:
            try:
                self.add_dasher(dasher_id)
            except ValueError:
                pass  # another caller has already put this dasher back
            raise
        return dasher_id


# ---------------------------------------------------------------------------
# Variant 1, part 1: the traffic router
# ---------------------------------------------------------------------------
@dataclass
class Pod:
    """One server process with an availability flag."""
    name: str
    available: bool = True


@dataclass
class Backend:
    """A named group of pods."""
    name: str
    pods: list[Pod] = field(default_factory=list)


@dataclass(frozen=True)
class HttpRequest:
    """One request from one user."""
    user_id: str
    path: str = "/"


class TrafficRouter:
    """Variant 1: part 1, an even spread over the pods that are up."""

    def __init__(self, backend: Backend) -> None:
        self._backend = backend
        self._cursor = 0

    def route(self, request: HttpRequest) -> Pod | None:
        """Return the pod that serves the request, or None when no pod is available."""
        pods = self._backend.pods
        for offset in range(len(pods)):  # each pod is tried at most once
            index = (self._cursor + offset) % len(pods)
            if pods[index].available:
                # Continue after the pod that was used. A plain "+ 1" on the old cursor
                # would send the traffic of a dead pod to its right-hand neighbor.
                self._cursor = (index + 1) % len(pods)
                return pods[index]
        return None


# ---------------------------------------------------------------------------
# Task 2: consistent hashing
# ---------------------------------------------------------------------------
def _stable_hash(text: str) -> int:
    """64 bits of SHA-256. The built-in hash() of a string changes between processes."""
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


class HashRing:
    """Task 2: a key keeps its node while other nodes come and go."""

    def __init__(self, nodes: Iterable[str] = (), virtual_nodes: int = 100,
                 hash_fn: Callable[[str], int] | None = None) -> None:
        if type(virtual_nodes) is not int or virtual_nodes < 1:
            raise ValueError(f"virtual_nodes must be a positive integer, got {virtual_nodes!r}")
        self._virtual_nodes = virtual_nodes
        self._hash = hash_fn if hash_fn is not None else _stable_hash
        self._nodes: set[str] = set()
        # Sorted by (hash, node), so equal hashes have one fixed winner and the layout
        # does not depend on the sequence of additions.
        self._points: list[tuple[int, str]] = []
        for node in nodes:
            self.add_node(node)

    def __len__(self) -> int:
        return len(self._nodes)

    def add_node(self, node: str) -> None:
        """Raise ValueError when the node is already present."""
        _check_name(node, "node")
        if node in self._nodes:
            raise ValueError(f"node {node!r} is already present")
        # Hash everything first. If the hash fails, the ring stays as it was.
        points = [(self._hash(f"{node}#{i}"), node) for i in range(self._virtual_nodes)]
        self._nodes.add(node)
        self._points.extend(points)
        self._points.sort()

    def remove_node(self, node: str) -> None:
        """Raise KeyError when the node is not present."""
        self._nodes.remove(node)
        self._points = [point for point in self._points if point[1] != node]

    def _start(self, key: str) -> int:
        """Index of the first point whose hash is at least the key's hash."""
        if not isinstance(key, str):
            raise ValueError(f"key must be a string, got {key!r}")
        # A 1-tuple sorts before every 2-tuple with the same hash, so equality counts as a hit.
        return bisect.bisect_left(self._points, (self._hash(key),))

    def get_node(self, key: str) -> str | None:
        """Return the node that owns the key, or None when there are no nodes."""
        start = self._start(key)
        if not self._points:
            return None
        return self._points[start % len(self._points)][1]

    def _nodes_for(self, key: str) -> list[str]:
        """Return every node once, the owner first and then the fallbacks for this key."""
        start = self._start(key)
        found: dict[str, None] = {}  # a dict keeps the first-seen sequence
        for offset in range(len(self._points)):
            found.setdefault(self._points[(start + offset) % len(self._points)][1])
            if len(found) == len(self._nodes):
                break
        return list(found)


class ConsistentHashRouter:
    """Variant 1: part 2, a user keeps the same pod."""

    def __init__(self, backend: Backend, virtual_nodes: int = 100) -> None:
        self._pods: dict[str, Pod] = {}
        self._ring = HashRing(virtual_nodes=virtual_nodes)
        for pod in backend.pods:
            self.add_pod(pod)

    def add_pod(self, pod: Pod) -> None:
        """Raise ValueError when a pod with this name is already present."""
        self._ring.add_node(pod.name)
        self._pods[pod.name] = pod

    def remove_pod(self, name: str) -> None:
        """Raise KeyError when the pod is not present."""
        self._ring.remove_node(name)
        del self._pods[name]

    def route(self, request: HttpRequest) -> Pod | None:
        """Return the pod that serves this user, or None when no pod is available."""
        owner = self._ring.get_node(request.user_id)
        if owner is None:
            return None
        if self._pods[owner].available:  # the usual case needs one lookup
            return self._pods[owner]
        for name in self._ring._nodes_for(request.user_id):
            if self._pods[name].available:
                return self._pods[name]
        return None


def assign_bounded(ring: HashRing, keys: Sequence[str], slack_percent: int = 25) -> list[str]:
    """Return one node per key, with no node above its share plus slack_percent, rounded up.

    The limit is ceil(len(keys) * (100 + slack_percent) / (100 * len(ring))).
    """
    if type(slack_percent) is not int or slack_percent < 0:
        raise ValueError(f"slack_percent must be an integer of at least 0, got {slack_percent!r}")
    if not keys:
        return []
    if not len(ring):
        raise ValueError("there are no nodes")
    top, bottom = len(keys) * (100 + slack_percent), 100 * len(ring)
    limit = (top + bottom - 1) // bottom  # an exact ceiling with integers
    load: dict[str, int] = {}
    result = []
    for key in keys:
        # n * limit >= len(keys), so a node with room exists for every key.
        node = next(n for n in ring._nodes_for(key) if load.get(n, 0) < limit)
        load[node] = load.get(node, 0) + 1
        result.append(node)
    return result
