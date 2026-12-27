"""Dasher selection, delivery assignment, traffic routing and consistent hashing.

Every picker keeps its dashers in contiguous slots, so adds, removals and picks take
constant time. The weighted picker uses a Fenwick tree and runs in logarithmic time.
The hash ring supports virtual nodes and finds the owner of a key with a binary search.
"""
from __future__ import annotations

import bisect
import hashlib
import random
import threading
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Callable, Iterable, Iterator, Protocol, Sequence


def _require_name(value: object, label: str) -> None:
    """Raise ValueError unless the value is a non-empty string."""
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be a non-empty string, got {value!r}")


class DasherPicker:
    """Round-robin picker over contiguous integer slots."""

    def __init__(self, dasher_ids: Iterable[str] = ()) -> None:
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
        """Place the dasher in the next unused slot and return that slot."""
        _require_name(dasher_id, "dasher_id")
        if dasher_id in self._slot_of:
            raise ValueError(f"dasher {dasher_id!r} is already in the pool")
        slot = len(self._dashers)
        self._dashers[slot] = dasher_id
        self._slot_of[dasher_id] = slot
        return slot

    def remove(self, dasher_id: str) -> None:
        """Take the dasher out of the pool. Raise KeyError when it is unknown."""
        self.adjust_key(self._slot_of[dasher_id])

    def adjust_key(self, gap: int) -> str:
        """Remove the dasher at slot `gap`, fill it with the last entry, and return who left."""
        size = len(self._dashers)
        if type(gap) is not int or gap < 0 or gap >= size:
            raise ValueError(f"slot {gap!r} is not in use")
        leaving = self._dashers[gap]
        tail = self._dashers.pop(size - 1)
        del self._slot_of[leaving]
        if gap != size - 1:
            self._dashers[gap] = tail
            self._slot_of[tail] = gap
        if gap < self._cursor:
            self._cursor -= 1
        elif self._cursor >= len(self._dashers):
            self._cursor = 0
        return leaving

    def pick(self) -> str | None:
        """Return the next dasher in rotation, or None when the pool is empty."""
        if not self._dashers:
            return None
        dasher_id = self._dashers[self._cursor]
        self._cursor = (self._cursor + 1) % len(self._dashers)
        return dasher_id


class FairDasherPicker:
    """Round-robin picker that always serves the dasher who has waited longest."""

    def __init__(self, dasher_ids: Iterable[str] = ()) -> None:
        self._queue: OrderedDict[str, None] = OrderedDict()
        for dasher_id in dasher_ids:
            self.add(dasher_id)

    def __len__(self) -> int:
        return len(self._queue)

    def add(self, dasher_id: str) -> None:
        """Put a new dasher at the back of the queue."""
        _require_name(dasher_id, "dasher_id")
        if dasher_id in self._queue:
            raise ValueError(f"dasher {dasher_id!r} is already in the pool")
        self._queue[dasher_id] = None

    def remove(self, dasher_id: str) -> None:
        """Take the dasher out of the queue. Raise KeyError when it is unknown."""
        del self._queue[dasher_id]

    def pick(self) -> str | None:
        """Return the front dasher and move it to the back, or None when empty."""
        if not self._queue:
            return None
        dasher_id = next(iter(self._queue))
        self._queue.move_to_end(dasher_id)
        return dasher_id


class DasherMap(DasherPicker):
    """Uniform random picker over the same contiguous slots."""

    def __init__(self, dasher_ids: Iterable[str] = (), rng: random.Random | None = None) -> None:
        super().__init__(dasher_ids)
        self._rng = random.Random() if rng is None else rng

    def pick(self) -> str | None:
        """Return a random dasher who stays in the pool, or None when it is empty."""
        if not self._dashers:
            return None
        return self._dashers[self._rng.randrange(len(self._dashers))]

    def take(self) -> str | None:
        """Return a random dasher who leaves the pool, or None when it is empty."""
        if not self._dashers:
            return None
        return self.adjust_key(self._rng.randrange(len(self._dashers)))


class WeightedDasherMap:
    """Random picker whose probabilities are proportional to integer weights."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self._rng = random.Random() if rng is None else rng
        self._ids: list[str] = []
        self._weights: list[int] = []
        self._slot_of: dict[str, int] = {}
        self._tree: list[int] = [0]  # 1-based Fenwick tree over the weights

    def __len__(self) -> int:
        return len(self._ids)

    def _prefix(self, count: int) -> int:
        """Return the sum of the first `count` weights."""
        total = 0
        while count > 0:
            total += self._tree[count]
            count -= count & -count
        return total

    def add(self, dasher_id: str, weight: int) -> None:
        """Add a dasher with a positive integer weight."""
        _require_name(dasher_id, "dasher_id")
        if dasher_id in self._slot_of:
            raise ValueError(f"dasher {dasher_id!r} is already in the pool")
        if type(weight) is not int or weight < 1:
            raise ValueError(f"weight must be a positive integer, got {weight!r}")
        self._slot_of[dasher_id] = len(self._ids)
        self._ids.append(dasher_id)
        self._weights.append(weight)
        position = len(self._ids)
        block_start = position - (position & -position)
        self._tree.append(self._prefix(position - 1) - self._prefix(block_start) + weight)

    def remove(self, dasher_id: str) -> None:
        """Take the dasher out of the pool. Raise KeyError when it is unknown."""
        slot = self._slot_of.pop(dasher_id)
        tail_id, tail_weight = self._ids.pop(), self._weights.pop()
        self._tree.pop()
        if slot == len(self._ids):
            return
        delta = tail_weight - self._weights[slot]
        self._ids[slot] = tail_id
        self._weights[slot] = tail_weight
        self._slot_of[tail_id] = slot
        position = slot + 1
        while position < len(self._tree):
            self._tree[position] += delta
            position += position & -position

    def pick(self) -> str | None:
        """Return a weighted random dasher, or None when the pool is empty."""
        if not self._ids:
            return None
        ticket = self._rng.randrange(self._prefix(len(self._ids)))
        position = 0
        step = 1 << (len(self._ids).bit_length() - 1)
        while step:
            candidate = position + step
            if candidate < len(self._tree) and self._tree[candidate] <= ticket:
                ticket -= self._tree[candidate]
                position = candidate
            step //= 2
        return self._ids[position]


class RemoteDeliveryRecordingService(Protocol):
    """Interface of the external service that stores deliveries."""

    def record_delivery(self, delivery_id: str, dasher_id: str) -> None:
        ...


class DeliveryAssignmentService:
    """Assigns a random free dasher to each delivery and records the assignment."""

    def __init__(self, recorder: RemoteDeliveryRecordingService,
                 rng: random.Random | None = None) -> None:
        self._recorder = recorder
        self._pool = DasherMap(rng=rng)
        self._lock = threading.Lock()

    def available_count(self) -> int:
        """Return the number of free dashers."""
        with self._lock:
            return len(self._pool)

    def add_dasher(self, dasher_id: str) -> None:
        """Register a free dasher. Raise ValueError when it is already free."""
        with self._lock:
            self._pool.add(dasher_id)

    def pick_dasher(self) -> str | None:
        """Return a random free dasher who leaves the pool, or None when nobody is free."""
        with self._lock:
            return self._pool.take()

    def assign_delivery(self, delivery_id: str) -> str | None:
        """Assign and record one delivery, or return None when nobody is free."""
        _require_name(delivery_id, "delivery_id")
        dasher_id = self.pick_dasher()
        if dasher_id is None:
            return None
        try:
            self._recorder.record_delivery(delivery_id, dasher_id)
        except Exception:
            self._restore(dasher_id)
            raise
        return dasher_id

    def _restore(self, dasher_id: str) -> None:
        """Return a dasher to the pool unless another caller already did so."""
        try:
            self.add_dasher(dasher_id)
        except ValueError:
            pass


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
    """Round-robin router over the available pods of one backend."""

    def __init__(self, backend: Backend) -> None:
        self._backend = backend
        self._cursor = 0

    def route(self, request: HttpRequest) -> Pod | None:
        """Return the next available pod, or None when every pod is down."""
        pods = self._backend.pods
        count = len(pods)
        for step in range(count):
            index = (self._cursor + step) % count
            if pods[index].available:
                self._cursor = (index + 1) % count
                return pods[index]
        return None


def _default_hash(text: str) -> int:
    """Return a 64-bit hash that is identical in every process."""
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


class HashRing:
    """Consistent hash ring with virtual nodes."""

    def __init__(self, nodes: Iterable[str] = (), virtual_nodes: int = 100,
                 hash_fn: Callable[[str], int] | None = None) -> None:
        if type(virtual_nodes) is not int or virtual_nodes < 1:
            raise ValueError(f"virtual_nodes must be a positive integer, got {virtual_nodes!r}")
        self._virtual_nodes = virtual_nodes
        self._hash = _default_hash if hash_fn is None else hash_fn
        self._nodes: set[str] = set()
        self._points: list[tuple[int, str]] = []  # sorted by hash, then by node name
        for node in nodes:
            self.add_node(node)

    def __len__(self) -> int:
        return len(self._nodes)

    def add_node(self, node: str) -> None:
        """Add a node and its virtual points. Raise ValueError when it is already present."""
        _require_name(node, "node")
        if node in self._nodes:
            raise ValueError(f"node {node!r} is already present")
        new_points = [(self._hash(f"{node}#{i}"), node) for i in range(self._virtual_nodes)]
        self._points = sorted(self._points + new_points)
        self._nodes.add(node)

    def remove_node(self, node: str) -> None:
        """Remove a node and its points. Raise KeyError when it is not present."""
        self._nodes.remove(node)
        self._points = [point for point in self._points if point[1] != node]

    def _first_index(self, key: str) -> int:
        """Return the index of the point where the clockwise walk for the key begins."""
        if not isinstance(key, str):
            raise ValueError(f"key must be a string, got {key!r}")
        index = bisect.bisect_right(self._points, self._hash(key), key=lambda point: point[0])
        return index % len(self._points) if self._points else 0

    def get_node(self, key: str) -> str | None:
        """Return the node that owns the key, or None when the ring is empty."""
        index = self._first_index(key)
        return self._points[index][1] if self._points else None

    def walk(self, key: str) -> Iterator[str]:
        """Yield every node once in clockwise order, starting with the owner of the key."""
        start = self._first_index(key)
        seen: set[str] = set()
        for offset in range(len(self._points)):
            node = self._points[(start + offset) % len(self._points)][1]
            if node not in seen:
                seen.add(node)
                yield node
                if len(seen) == len(self._nodes):
                    return


class ConsistentHashRouter:
    """Session-affine router that keeps each user on one pod."""

    def __init__(self, backend: Backend, virtual_nodes: int = 100) -> None:
        self._pods: dict[str, Pod] = {}
        self._ring = HashRing(virtual_nodes=virtual_nodes)
        for pod in backend.pods:
            self.add_pod(pod)

    def add_pod(self, pod: Pod) -> None:
        """Add a pod. Raise ValueError when its name is already present."""
        self._pods[pod.name] = pod
        self._ring.add_node(pod.name)

    def remove_pod(self, name: str) -> None:
        """Remove a pod. Raise KeyError when it is not present."""
        self._ring.remove_node(name)
        del self._pods[name]

    def route(self, request: HttpRequest) -> Pod | None:
        """Return the user's pod, or the next available one clockwise, or None."""
        for name in self._ring.walk(request.user_id):
            pod = self._pods[name]
            if pod.available:
                return pod
        return None


def assign_bounded(ring: HashRing, keys: Sequence[str], slack_percent: int = 25) -> list[str]:
    """Return one node per key while no node exceeds its fair share plus the slack.

    The limit per node is ceil(len(keys) * (100 + slack_percent) / (100 * len(ring))).
    """
    if type(slack_percent) is not int or slack_percent < 0:
        raise ValueError(f"slack_percent must be a non-negative integer, got {slack_percent!r}")
    if not keys:
        return []
    if len(ring) == 0:
        raise ValueError("there are no nodes")
    limit = -(-len(keys) * (100 + slack_percent) // (100 * len(ring)))
    load: dict[str, int] = {}
    assignment: list[str] = []
    for key in keys:
        node = next(name for name in ring.walk(key) if load.get(name, 0) < limit)
        load[node] = load.get(node, 0) + 1
        assignment.append(node)
    return assignment
