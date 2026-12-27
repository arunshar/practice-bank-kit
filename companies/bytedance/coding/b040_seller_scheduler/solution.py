"""b040: task scheduler with seller tiers and turns.

A task is a dict with the keys task_id, seller_id, tier and priority.

SellerTaskScheduler      base problem with three FIFO queues per seller, O(1) per call
HeapSellerTaskScheduler  the same turns, but any integer is a valid priority (one heap per seller)
LateTurnEndScheduler     a turn ends at the next process call, so new work can extend it
CancellableScheduler     the base rules plus cancel_task(task_id), still O(1) per call

Every constructor accepts a quota table, so new tiers need no code change.
Hash table steps are counted at their average cost of O(1).
"""

from __future__ import annotations

import heapq
from collections import OrderedDict, deque
from typing import Any, Hashable, Mapping, Optional

HIGHEST_PRIORITY = 1
LOWEST_PRIORITY = 3
DEFAULT_QUOTAS = {"VIP": 2, "STANDARD": 1}
TASK_KEYS = ("task_id", "seller_id", "tier", "priority")

SellerAndTask = tuple[Hashable, Hashable]


def _is_plain_int(value: object) -> bool:
    """bool is a subclass of int in Python, so it needs its own check."""
    return isinstance(value, int) and not isinstance(value, bool)


class BucketQueue:
    """Tasks of one seller. Each priority from 1 to 3 has its own FIFO queue."""

    def __init__(self) -> None:
        self._buckets: list[deque[Hashable]] = [
            deque() for _ in range(HIGHEST_PRIORITY, LOWEST_PRIORITY + 1)
        ]

    @staticmethod
    def check_priority(priority: object) -> None:
        # Without this check, priority 0 would index bucket -1, which is the lowest priority.
        if not _is_plain_int(priority) or not HIGHEST_PRIORITY <= priority <= LOWEST_PRIORITY:
            raise ValueError(f"priority must be an integer from 1 to 3, got {priority!r}")

    def push(self, priority: int, task_id: Hashable) -> None:
        self._buckets[priority - HIGHEST_PRIORITY].append(task_id)

    def pop(self) -> Hashable:
        for bucket in self._buckets:
            if bucket:
                return bucket.popleft()
        raise IndexError("pop from an empty queue")

    def __bool__(self) -> bool:
        return any(self._buckets)


class HeapQueue:
    """Tasks of one seller in a heap, for any integer priority."""

    def __init__(self) -> None:
        self._heap: list[tuple[int, int, Hashable]] = []
        self._arrivals = 0

    @staticmethod
    def check_priority(priority: object) -> None:
        if not _is_plain_int(priority):
            raise ValueError(f"priority must be an integer, got {priority!r}")

    def push(self, priority: int, task_id: Hashable) -> None:
        # The arrival number is unique, so Python never compares two task IDs.
        heapq.heappush(self._heap, (priority, self._arrivals, task_id))
        self._arrivals += 1

    def pop(self) -> Hashable:
        return heapq.heappop(self._heap)[2]

    def __bool__(self) -> bool:
        return bool(self._heap)


class _Seller:
    """What the scheduler knows about a seller that has queued tasks."""

    def __init__(self, tier: str, queue: Any) -> None:
        self.tier = tier
        self.queue = queue


class SellerTaskScheduler:
    """Base problem.

    Invariant between calls: the rotation holds every seller with queued tasks exactly once,
    and no other seller. The seller at the front is the one whose turn it is. `_remaining` is
    the number of tasks left in its turn, and 0 means that its turn has not started yet.
    """

    queue_type: Any = BucketQueue

    def __init__(self, quotas: Optional[Mapping[str, int]] = None) -> None:
        self._quotas: dict[str, int] = dict(DEFAULT_QUOTAS if quotas is None else quotas)
        if not self._quotas:
            raise ValueError("at least one tier is needed")
        for tier, quota in self._quotas.items():
            if not _is_plain_int(quota) or quota < 1:
                raise ValueError(f"the quota of tier {tier!r} must be an integer >= 1, got {quota!r}")
        self._sellers: dict[Hashable, _Seller] = {}
        self._rotation: deque[Hashable] = deque()
        self._remaining = 0
        self._queued_ids: set[Hashable] = set()

    def _read_task(self, task: Mapping[str, Any]) -> tuple[Hashable, Hashable, str, int]:
        """Check a task completely, so a bad one changes nothing."""
        for key in TASK_KEYS:
            if key not in task:
                raise ValueError(f"the task has no {key!r}")
        task_id, seller_id, tier, priority = (task[key] for key in TASK_KEYS)
        if not isinstance(tier, str) or tier not in self._quotas:
            raise ValueError(f"unknown tier {tier!r}")
        self.queue_type.check_priority(priority)
        # An unhashable ID raises TypeError here, before any change. The test below is not
        # enough for task_id, because `{1} in some_set` is legal in Python and gives False.
        hash(seller_id)
        hash(task_id)
        if task_id in self._queued_ids:
            raise ValueError(f"task {task_id!r} is already queued")
        return task_id, seller_id, tier, priority

    def receive_task(self, task: Mapping[str, Any]) -> None:
        task_id, seller_id, tier, priority = self._read_task(task)
        seller = self._sellers.get(seller_id)
        if seller is None:
            # The seller had no queued task, so it joins at the back of the rotation.
            seller = self._sellers[seller_id] = _Seller(tier, self.queue_type())
            self._rotation.append(seller_id)
        seller.tier = tier  # the latest tier counts from the seller's next turn
        seller.queue.push(priority, task_id)
        self._queued_ids.add(task_id)

    def process_next_task(self) -> Optional[SellerAndTask]:
        if not self._rotation:
            return None
        seller_id = self._rotation[0]
        seller = self._sellers[seller_id]
        if self._remaining == 0:  # this call starts the turn
            self._remaining = self._quotas[seller.tier]
        task_id = seller.queue.pop()
        self._queued_ids.remove(task_id)
        self._remaining -= 1

        if not seller.queue:  # the seller ran out, so its turn ends and it leaves
            self._rotation.popleft()
            del self._sellers[seller_id]
            self._remaining = 0
        elif self._remaining == 0:  # the quota is used, so the seller goes to the back
            self._rotation.popleft()
            self._rotation.append(seller_id)
        return seller_id, task_id


class HeapSellerTaskScheduler(SellerTaskScheduler):
    """Variant: any integer priority. Both calls take O(log m) for m tasks of the seller."""

    queue_type = HeapQueue


class LateTurnEndScheduler(SellerTaskScheduler):
    """Variant: the end of a turn is decided at the start of the next process call.

    A seller that ran out keeps the front place until then. New work that arrives in between
    can therefore use the rest of its quota. A seller that used its quota goes behind the
    sellers that arrived before the next process call.
    """

    def __init__(self, quotas: Optional[Mapping[str, int]] = None) -> None:
        super().__init__(quotas)
        self._turn_open = False

    def process_next_task(self) -> Optional[SellerAndTask]:
        if self._turn_open:
            front = self._rotation[0]
            has_work = bool(self._sellers[front].queue)
            if self._remaining == 0 or not has_work:
                self._rotation.popleft()
                self._turn_open = False
                if has_work:
                    self._rotation.append(front)
                else:
                    del self._sellers[front]
        if not self._rotation:
            return None
        seller_id = self._rotation[0]
        seller = self._sellers[seller_id]
        if not self._turn_open:
            self._turn_open = True
            self._remaining = self._quotas[seller.tier]
        task_id = seller.queue.pop()
        self._queued_ids.remove(task_id)
        self._remaining -= 1
        return seller_id, task_id


class CancellableScheduler(SellerTaskScheduler):
    """Variant: the base rules plus cancel_task.

    An OrderedDict acts as a FIFO queue that can also delete a key from its middle in O(1).
    It replaces the deque in the rotation and in the priority buckets.
    """

    def __init__(self, quotas: Optional[Mapping[str, int]] = None) -> None:
        super().__init__(quotas)
        self._order: OrderedDict[Hashable, None] = OrderedDict()  # the rotation
        self._tiers: dict[Hashable, str] = {}
        self._buckets: dict[Hashable, list[OrderedDict[Hashable, None]]] = {}
        self._place: dict[Hashable, tuple[Hashable, int]] = {}  # task_id -> (seller_id, bucket)

    def receive_task(self, task: Mapping[str, Any]) -> None:
        task_id, seller_id, tier, priority = self._read_task(task)
        if seller_id not in self._order:
            self._order[seller_id] = None
            self._buckets[seller_id] = [
                OrderedDict() for _ in range(HIGHEST_PRIORITY, LOWEST_PRIORITY + 1)
            ]
        self._tiers[seller_id] = tier
        index = priority - HIGHEST_PRIORITY
        self._buckets[seller_id][index][task_id] = None
        self._place[task_id] = (seller_id, index)
        self._queued_ids.add(task_id)

    def _remove(self, task_id: Hashable) -> bool:
        """Delete a queued task. Return True when its seller ran out and left the rotation."""
        seller_id, index = self._place.pop(task_id)
        self._queued_ids.remove(task_id)
        buckets = self._buckets[seller_id]
        del buckets[index][task_id]
        if any(buckets):
            return False
        if next(iter(self._order)) == seller_id:
            self._remaining = 0  # the front seller left, so the next turn starts fresh
        del self._order[seller_id], self._buckets[seller_id], self._tiers[seller_id]
        return True

    def cancel_task(self, task_id: Hashable) -> bool:
        """Delete a queued task. Return False when no such task is queued."""
        if task_id not in self._place:
            return False
        self._remove(task_id)
        return True

    def process_next_task(self) -> Optional[SellerAndTask]:
        if not self._order:
            return None
        seller_id = next(iter(self._order))
        if self._remaining == 0:
            self._remaining = self._quotas[self._tiers[seller_id]]
        bucket = next(bucket for bucket in self._buckets[seller_id] if bucket)
        task_id = next(iter(bucket))
        self._remaining -= 1
        seller_left = self._remove(task_id)
        if not seller_left and self._remaining == 0:
            self._order.move_to_end(seller_id)
        return seller_id, task_id
