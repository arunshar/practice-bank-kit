"""Fixed-size queue for a latency-sensitive path, and how to size it.

This is a Python model of the index logic. The C++ version with atomics is in
low_latency_queue.hpp, because Python cannot show C++ memory ordering.
"""
from __future__ import annotations

from typing import Any, Hashable, Optional

MICROS_PER_SECOND = 1_000_000


def _check_int(name: str, value: Any, low: int) -> int:
    """Reject bools, non-integers and values below `low`."""
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise ValueError(f"{name} must be an integer of at least {low}")
    return value


def _ceil_div(top: int, bottom: int) -> int:
    return -(-top // bottom)


def _power_of_two_at_least(value: int) -> int:
    return 1 if value <= 1 else 1 << (value - 1).bit_length()


# ---------------------------------------------------------------- base queue

class BoundedQueue:
    """Queue with a fixed capacity for one writer and one reader."""

    def __init__(self, capacity: int) -> None:
        self._capacity = _check_int("capacity", capacity, 1)
        slots = _power_of_two_at_least(capacity)
        self._mask = slots - 1
        self._slots: list[Any] = [None] * slots  # the only allocation of storage
        self._head = 0  # count of pops so far, written only by the reader
        self._tail = 0  # count of pushes so far, written only by the writer

    def __len__(self) -> int:
        """Return the number of items held."""
        return self._tail - self._head

    def try_push(self, item: Any) -> bool:
        """Return True if the item was added, or False if the queue is full."""
        tail = self._tail
        if tail - self._head >= self._capacity:  # C++: acquire load of head
            return False
        self._slots[tail & self._mask] = item
        self._tail = tail + 1  # C++: release store, after the slot is written
        return True

    def try_pop(self) -> tuple[bool, Any]:
        """Return (True, oldest item), or (False, None) if the queue is empty."""
        head = self._head
        if head == self._tail:  # C++: acquire load of tail
            return False, None
        slot = head & self._mask
        item = self._slots[slot]
        self._slots[slot] = None  # do not keep a popped object alive
        self._head = head + 1  # C++: release store, after the slot is read
        return True, item


# -------------------------------------------------------------------- sizing

def minimum_capacity(burst: int, arrival_rate: int, service_rate: int,
                     pause_us: int, window_us: int) -> int:
    """Return the smallest capacity that loses no message when the pause comes on top of the window."""
    _check_int("burst", burst, 0)
    _check_int("arrival_rate", arrival_rate, 0)
    _check_int("service_rate", service_rate, 0)
    _check_int("pause_us", pause_us, 0)
    _check_int("window_us", window_us, 0)
    growth = max(0, arrival_rate - service_rate)
    # rate (1/s) times time (us) gives millionths of a message, so nothing is rounded early
    micro_messages = arrival_rate * pause_us + growth * window_us
    return burst + _ceil_div(micro_messages, MICROS_PER_SECOND)


def provisioned_capacity(required: int, headroom_percent: int) -> int:
    """Return the smallest power of two that is at least `required` plus the margin."""
    _check_int("required", required, 0)
    _check_int("headroom_percent", headroom_percent, 0)
    return _power_of_two_at_least(_ceil_div(required * (100 + headroom_percent), 100))


def peak_backlog(burst: int, arrival_rate: int, service_rate: int,
                 pause_us: int, window_us: int) -> int:
    """Variant 2: Return the largest backlog, rounded up, when the pause lies inside the window."""
    _check_int("pause_us", pause_us, 0)
    _check_int("window_us", window_us, 0)
    paused = min(pause_us, window_us)
    # The pause uses up part of the window, so the reader works for the rest of it.
    return minimum_capacity(burst, arrival_rate, service_rate, paused, window_us - paused)


def safe_run_time_us(capacity: int, burst: int, arrival_rate: int,
                     service_rate: int, pause_us: int) -> Optional[int]:
    """Follow-up 3: Return the whole microseconds that are safe from loss, or None if loss never happens."""
    _check_int("capacity", capacity, 1)
    _check_int("burst", burst, 0)
    _check_int("arrival_rate", arrival_rate, 0)
    _check_int("service_rate", service_rate, 0)
    _check_int("pause_us", pause_us, 0)
    if burst > capacity:
        raise ValueError("the burst alone is larger than the capacity")
    room = (capacity - burst) * MICROS_PER_SECOND
    filled_by_pause = arrival_rate * pause_us
    if filled_by_pause > room:  # the queue overflows before the reader is back
        return room // arrival_rate
    growth = arrival_rate - service_rate
    if growth <= 0:
        return None
    return pause_us + (room - filled_by_pause) // growth


# ------------------------------------------------- several writers or readers

class SharedQueue:
    """Variant 1: Queue with a fixed capacity for any number of writers and readers."""

    # Each slot has a stamp. Stamp 2t means "free for ticket t", and stamp 2t + 1 means
    # "holds the item of ticket t". Freeing the slot sets 2(t + capacity), the next lap.

    def __init__(self, capacity: int) -> None:
        self._capacity = _check_int("capacity", capacity, 1)
        self._items: list[Any] = [None] * capacity
        self._stamps = [2 * i for i in range(capacity)]
        self._next_push = 0
        self._next_pop = 0

    def begin_push(self) -> Optional[int]:
        """Return a ticket for the next place in line, or None if no place is free."""
        ticket = self._next_push
        if self._stamps[ticket % self._capacity] != 2 * ticket:
            return None
        self._next_push = ticket + 1  # C++: compare-and-swap, and retry if it fails
        return ticket

    def finish_push(self, ticket: int, item: Any) -> None:
        """Store the item for an open push ticket."""
        slot = self._open_slot(ticket, self._next_push, filled=0)
        self._items[slot] = item
        self._stamps[slot] = 2 * ticket + 1  # C++: release store publishes the item

    def begin_pop(self) -> Optional[int]:
        """Return a ticket for the oldest unclaimed item, or None if that item is not ready."""
        ticket = self._next_pop
        if self._stamps[ticket % self._capacity] != 2 * ticket + 1:
            return None
        self._next_pop = ticket + 1  # C++: compare-and-swap, and retry if it fails
        return ticket

    def finish_pop(self, ticket: int) -> Any:
        """Return the item for an open pop ticket and free its place."""
        slot = self._open_slot(ticket, self._next_pop, filled=1)
        item = self._items[slot]
        self._items[slot] = None
        self._stamps[slot] = 2 * (ticket + self._capacity)  # C++: release store
        return item

    def _open_slot(self, ticket: int, issued: int, filled: int) -> int:
        """Return the slot of a ticket that was issued and not finished yet."""
        _check_int("ticket", ticket, 0)
        slot = ticket % self._capacity
        if ticket >= issued or self._stamps[slot] != 2 * ticket + filled:
            raise ValueError("this ticket is not open")
        return slot


# ------------------------------------------------------------ overload policy

class LatestPerKeyQueue:
    """Follow-up 2: Queue that holds at most one waiting value for each key."""

    def __init__(self, capacity: int) -> None:
        self._capacity = _check_int("capacity", capacity, 1)
        # A dict keeps insertion order, and replacing a value keeps the key's place.
        self._waiting: dict[Hashable, Any] = {}

    def __len__(self) -> int:
        """Return the number of keys that wait."""
        return len(self._waiting)

    def try_push(self, key: Hashable, value: Any) -> bool:
        """Return True if the value was stored, or False if the key is new and the queue is full."""
        if key not in self._waiting and len(self._waiting) >= self._capacity:
            return False
        self._waiting[key] = value
        return True

    def try_pop(self) -> tuple[bool, Any]:
        """Return (True, (key, value)) for the key that waited longest, or (False, None)."""
        if not self._waiting:
            return False, None
        key = next(iter(self._waiting))
        return True, (key, self._waiting.pop(key))
