"""w014: move vehicles between depots safely when many threads share the counts."""

from __future__ import annotations

from typing import Callable, MutableSequence, Protocol, Sequence, TypeVar

T = TypeVar("T")


class LockLike(Protocol):
    """A lock that is not reentrant and offers acquire() and release()."""

    def acquire(self) -> object:
        """Wait until the lock is free, then take it."""

    def release(self) -> None:
        """Give the lock back."""


class _Holding:
    """Hold a lock for exactly one block. This is Python's form of a C++ RAII guard."""

    def __init__(self, lock: LockLike) -> None:
        self._lock = lock  # A reference to the caller's lock, never a new lock.

    def __enter__(self) -> None:
        # If acquire() raises, __exit__ does not run, so we never release
        # a lock that we do not hold.
        self._lock.acquire()

    def __exit__(self, *exc_info: object) -> None:
        # This runs on return, on fall-through and on an exception.
        # Returning None lets an exception continue to the caller.
        self._lock.release()


def _check_move(size: int, capacity: int, source: int, target: int, amount: int) -> None:
    """Raise ValueError for bad arguments. This reads no shared count."""
    if not 0 <= source < size:
        raise ValueError(f"source {source} is outside 0..{size - 1}")
    if not 0 <= target < size:
        raise ValueError(f"target {target} is outside 0..{size - 1}")
    if amount < 0:
        raise ValueError("amount must not be negative")
    if capacity < 0:
        raise ValueError("capacity must not be negative")


def _move_while_held(
    counts: MutableSequence[int], capacity: int, source: int, target: int, amount: int
) -> bool:
    """Check and update. The caller must already hold every lock that is needed."""
    if counts[source] < amount:
        return False
    if source == target:
        return True
    if counts[target] + amount > capacity:
        return False
    counts[source] -= amount
    counts[target] += amount
    return True


def move_vehicles(
    counts: MutableSequence[int],
    capacity: int,
    source: int,
    target: int,
    amount: int,
    lock: LockLike,
) -> bool:
    """Move amount vehicles from source to target in counts, which lock protects.

    Return True when the move happens. Return False and change nothing when the
    source has too few vehicles or the target would exceed capacity.
    Raise ValueError for an index out of range, a negative amount or a negative
    capacity. The lock is free again when the call ends.
    """
    _check_move(len(counts), capacity, source, target, amount)
    with _Holding(lock):
        return _move_while_held(counts, capacity, source, target, amount)


def run_while_locked(lock: LockLike, action: Callable[[], T]) -> T:
    """Call action() while lock is held and return its result.

    The lock is free again when the call ends, even if action raises. The
    exception from action reaches the caller.
    """
    with _Holding(lock):
        return action()


def read_counts(counts: Sequence[int], lock: LockLike) -> list[int]:
    """Return a new list with all counts as they were at one moment."""
    with _Holding(lock):
        return list(counts)


def move_vehicles_per_depot(
    counts: MutableSequence[int],
    capacity: int,
    source: int,
    target: int,
    amount: int,
    locks: Sequence[LockLike],
) -> bool:
    """Do the same as move_vehicles when locks[i] protects only counts[i].

    Calls that run at the same time never block each other forever.
    Raise ValueError for the same bad input as move_vehicles, for a list of
    locks with the wrong length, and when two different depots of the move
    share one lock object.
    """
    size = len(counts)
    if len(locks) != size:
        raise ValueError("there must be exactly one lock per depot")
    _check_move(size, capacity, source, target, amount)

    if source == target:
        # Taking the same non-reentrant lock twice would block this thread forever.
        with _Holding(locks[source]):
            return _move_while_held(counts, capacity, source, target, amount)

    if locks[source] is locks[target]:
        raise ValueError("two depots must not share a lock")

    # Every call takes the lower index first, so no cycle of waiting can form.
    first, second = min(source, target), max(source, target)
    with _Holding(locks[first]):
        with _Holding(locks[second]):
            return _move_while_held(counts, capacity, source, target, amount)
