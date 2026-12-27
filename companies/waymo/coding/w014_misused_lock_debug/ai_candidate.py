"""Thread-safe vehicle moves between depots.

Every read and write of the shared counts happens inside a scoped lock holder,
so each lock is given back on every exit path. The module supports one lock for
the whole fleet and one lock per depot.
"""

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
    """Context manager that holds one or more locks for the length of a block."""

    def __init__(self, *locks: LockLike) -> None:
        self._locks = locks

    def __enter__(self) -> None:
        for lock in self._locks:
            lock.acquire()

    def __exit__(self, *exc_info: object) -> None:
        for lock in reversed(self._locks):
            lock.release()


def _check_move(size: int, capacity: int, source: int, target: int, amount: int) -> None:
    """Raise ValueError for arguments that can never describe a valid move."""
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
    """Validate the move against the current counts and apply it."""
    if counts[source] < amount:
        return False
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

    Moves that use different depots can run at the same time.
    Raise ValueError for the same bad input as move_vehicles, for a list of
    locks with the wrong length, and when two different depots of the move
    share one lock object.
    """
    size = len(counts)
    if len(locks) != size:
        raise ValueError("there must be exactly one lock per depot")
    _check_move(size, capacity, source, target, amount)

    if source == target:
        needed = [locks[source]]
    else:
        if locks[source] is locks[target]:
            raise ValueError("two depots must not share a lock")
        needed = [locks[source], locks[target]]

    with _Holding(*needed):
        return _move_while_held(counts, capacity, source, target, amount)
