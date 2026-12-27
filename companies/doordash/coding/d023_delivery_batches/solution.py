"""Reference solution for d023: fewest batches under a capacity and a time window."""
from __future__ import annotations

import heapq
from collections.abc import Sequence

# The largest number of items that count_sized_batches accepts.
MAX_ANY_GROUP_ITEMS = 12


def _check_whole(name: str, value: int, lowest: int | None = None) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be a whole number, got {value!r}")
    if lowest is not None and value < lowest:
        raise ValueError(f"{name} must be at least {lowest}, got {value!r}")


def _check_limits(capacity: int, window: int) -> None:
    _check_whole("capacity", capacity, 1)
    _check_whole("window", window, 0)


def _check_items(items: Sequence[tuple[int, int]], capacity: int) -> None:
    for timepoint, size in items:
        _check_whole("each timepoint", timepoint)
        _check_whole("each size", size, 1)
        if size > capacity:
            raise ValueError(f"size {size} is above the capacity {capacity}")


def batch_timepoints(
    timepoints: Sequence[int], capacity: int, window: int
) -> list[list[int]]:
    """Return the fewest valid batches, in time order, with each batch in rising order."""
    _check_limits(capacity, window)
    for timepoint in timepoints:
        _check_whole("each timepoint", timepoint)

    batches: list[list[int]] = []
    for timepoint in sorted(timepoints):
        # The last batch is the only open one. Its first item is its earliest.
        if (
            batches
            and len(batches[-1]) < capacity
            and timepoint - batches[-1][0] <= window
        ):
            batches[-1].append(timepoint)
        else:
            batches.append([timepoint])
    return batches


def count_batches(timepoints: Sequence[int], capacity: int, window: int) -> int:
    """Return the smallest number of valid batches that hold every timepoint."""
    return len(batch_timepoints(timepoints, capacity, window))


class LiveBatcher:
    """Group timepoints that arrive one at a time, in time order."""

    def __init__(self, capacity: int, window: int) -> None:
        """Set the largest batch length and the longest allowed time gap in a batch."""
        _check_limits(capacity, window)
        self._capacity = capacity
        self._window = window
        self._open: list[int] = []
        self._clock: int | None = None  # The latest time seen so far.

    def add(self, timepoint: int) -> list[int] | None:
        """Take one arrival and return the batch that it closed, or None."""
        # At most one batch closes per call. If the old batch expires here, it
        # held an item without being full, so capacity >= 2 and the new batch
        # of one item is not full.
        closed = self.advance(timepoint)
        self._open.append(timepoint)
        if len(self._open) == self._capacity:
            closed = self.flush()
        return closed

    def advance(self, now: int) -> list[int] | None:
        """Report that time reached `now` and return the batch that this closed, or None."""
        _check_whole("time", now)
        if self._clock is not None and now < self._clock:
            raise ValueError(f"time {now} is earlier than {self._clock}")
        self._clock = now
        if self._open and now - self._open[0] > self._window:
            return self.flush()
        return None

    def flush(self) -> list[int] | None:
        """Close the open batch and return it, or return None if there is none."""
        if not self._open:
            return None
        closed, self._open = self._open, []
        return closed


def batch_sized_in_order(
    items: Sequence[tuple[int, int]], capacity: int, window: int
) -> list[list[tuple[int, int]]]:
    """Return the fewest valid batches of (timepoint, size) items that keep time order.

    The total size of a batch is at most `capacity`.
    """
    _check_limits(capacity, window)
    _check_items(items, capacity)

    batches: list[list[tuple[int, int]]] = []
    load = 0  # The total size of the last batch.
    # The sort is stable, so equal timepoints keep their input order.
    for timepoint, size in sorted(items, key=lambda item: item[0]):
        if (
            batches
            and load + size <= capacity
            and timepoint - batches[-1][0][0] <= window
        ):
            batches[-1].append((timepoint, size))
            load += size
        else:
            batches.append([(timepoint, size)])
            load = size
    return batches


def count_sized_batches(
    items: Sequence[tuple[int, int]], capacity: int, window: int
) -> int:
    """Return the smallest number of valid batches when any items may share a batch.

    The total size of a batch is at most `capacity`. More than
    MAX_ANY_GROUP_ITEMS items raises ValueError.
    """
    _check_limits(capacity, window)
    _check_items(items, capacity)
    n = len(items)
    if n > MAX_ANY_GROUP_ITEMS:
        raise ValueError(f"at most {MAX_ANY_GROUP_ITEMS} items are supported, got {n}")

    # Bit i of a mask says that item i is in the set.
    fits = [False] * (1 << n)
    for mask in range(1, 1 << n):
        chosen = [items[i] for i in range(n) if mask >> i & 1]
        times = [timepoint for timepoint, _ in chosen]
        fits[mask] = (
            sum(size for _, size in chosen) <= capacity
            and max(times) - min(times) <= window
        )

    # best[mask] is the fewest batches that hold exactly the items in mask.
    best = [0] * (1 << n)
    for mask in range(1, 1 << n):
        lowest = mask & -mask
        rest = mask ^ lowest
        fewest = n
        # Some batch holds the lowest item, so try every partner set for it.
        partners = rest
        while True:
            if fits[partners | lowest]:
                fewest = min(fewest, 1 + best[rest ^ partners])
            if partners == 0:
                break
            partners = (partners - 1) & rest
        best[mask] = fewest
    return best[-1]


def plan_dispatches(
    orders: Sequence[tuple[int, int]], capacity: int
) -> list[tuple[int, list[int]]]:
    """Return the fewest dispatches as (time, order indices) pairs, in time order.

    Each order is a (ready, deadline) pair, and it leaves within those two
    times, both included. A dispatch takes at most `capacity` orders.
    """
    _check_whole("capacity", capacity, 1)
    for ready, deadline in orders:
        _check_whole("each ready time", ready)
        _check_whole("each deadline", deadline)
        if deadline < ready:
            raise ValueError(f"deadline {deadline} is before ready time {ready}")

    by_ready = sorted(range(len(orders)), key=lambda index: orders[index][0])
    waiting: list[tuple[int, int]] = []  # A heap of (deadline, index).
    plan: list[tuple[int, list[int]]] = []
    position = 0
    while position < len(by_ready) or waiting:
        # Admit every order that is ready by the earliest waiting deadline.
        # A new order can bring that deadline forward, so test it every time.
        while position < len(by_ready) and (
            not waiting or orders[by_ready[position]][0] <= waiting[0][0]
        ):
            index = by_ready[position]
            heapq.heappush(waiting, (orders[index][1], index))
            position += 1
        # Wait as long as the most urgent order allows, then take the most
        # urgent orders that fit.
        leave_at = waiting[0][0]
        taken = [
            heapq.heappop(waiting)[1] for _ in range(min(capacity, len(waiting)))
        ]
        plan.append((leave_at, taken))
    return plan
