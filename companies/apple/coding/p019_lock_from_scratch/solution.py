"""p019: mutual exclusion locks written without any library lock."""

from __future__ import annotations

import itertools
import math
import threading
import time
from typing import Optional

# The only thing taken from `threading` is get_ident, which names a thread.
# Python has no public compare-and-swap, so two C-level built-ins stand in for
# the atomic instructions. On the standard CPython build, which has a global
# interpreter lock, no other thread runs in the middle of either call:
#   dict.setdefault with a str key plays the role of test-and-set.
#   next() on itertools.count plays the role of fetch-and-add.
# TwoThreadLock and ManyThreadLock use only plain reads and writes.
#
# Ownership checks rely on get_ident. CPython may give the id of a finished thread
# to a new one, so they are reliable only if no thread ends while it holds a lock.

_KEY = "holder"
_YIELDS_BEFORE_SLEEP = 32
_FIRST_SLEEP = 0.00001
_LONGEST_SLEEP = 0.001


def _pause(attempt: int, limit: float = _LONGEST_SLEEP) -> None:
    """Give up the processor, and sleep longer after many failed attempts."""
    if attempt < _YIELDS_BEFORE_SLEEP:
        time.sleep(0)
        return
    doublings = min(attempt - _YIELDS_BEFORE_SLEEP, 10)
    time.sleep(min(_FIRST_SLEEP * 2**doublings, _LONGEST_SLEEP, limit))


def _check_timeout(timeout: Optional[float]) -> None:
    if timeout is None:
        return
    # bool is rejected because acquire(False) means "do not wait" elsewhere.
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ValueError("timeout must be None or a number of seconds")
    if timeout < 0 or math.isnan(min(timeout, 1e18)):
        raise ValueError("timeout must be zero or more")


def _check_slot(slot: int, slots: int) -> None:
    # A negative index would silently pick a slot from the end of the list.
    if isinstance(slot, bool) or not isinstance(slot, int):
        raise ValueError("slot must be an integer")
    if not 0 <= slot < slots:
        raise ValueError(f"slot must be from 0 to {slots - 1}")


class BasicLock:
    """A lock that at most one thread holds at a time. It is not reentrant."""

    def __init__(self) -> None:
        # The dict is empty when the lock is free. Otherwise it maps _KEY to the
        # holder's claim, a one-item list with the holder's thread id.
        self._cell: dict[str, list[int]] = {}

    def acquire(self, timeout: Optional[float] = None) -> bool:
        """Return True once the caller holds the lock.

        None waits without a limit. A number is the most seconds to wait, and 0
        makes one attempt. Return False when the time runs out. Raise ValueError
        for a bad timeout. Raise RuntimeError when the holder calls this with
        None, because that call could never return.
        """
        _check_timeout(timeout)
        deadline = None if timeout is None else time.monotonic() + min(timeout, 1e18)
        # A fresh object per call, compared with `is`. Comparing thread ids
        # would let the holder acquire its own lock a second time.
        claim = [threading.get_ident()]
        attempt = 0
        while True:
            # One atomic step: store the claim if the cell is empty, and return
            # whatever claim is in the cell afterwards.
            if self._cell.setdefault(_KEY, claim) is claim:
                return True
            if deadline is None:
                if self._held_by_caller():
                    raise RuntimeError("the calling thread already holds this lock")
                _pause(attempt)
            else:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False
                _pause(attempt, remaining)
            attempt += 1

    def release(self) -> None:
        """Free the lock. Raise RuntimeError if the caller does not hold it."""
        if not self._held_by_caller():
            raise RuntimeError("the calling thread does not hold this lock")
        # Only the holder gets here, so nobody else can remove the claim.
        del self._cell[_KEY]

    def locked(self) -> bool:
        """Return True if some thread holds the lock at this moment."""
        return _KEY in self._cell

    def _held_by_caller(self) -> bool:
        claim = self._cell.get(_KEY)
        return claim is not None and claim[0] == threading.get_ident()

    def __enter__(self) -> "BasicLock":
        self.acquire()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.release()


class FairLock:
    """A lock that serves threads in the order in which they asked for it."""

    def __init__(self) -> None:
        self._tickets = itertools.count()  # next() hands out 0, 1, 2, ...
        self._serving = 0  # the ticket that may hold the lock now
        self._owner: Optional[int] = None

    def acquire(self) -> None:
        """Return once the caller holds the lock.

        Raise RuntimeError if the caller already holds it.
        """
        me = threading.get_ident()
        if self._owner == me:
            raise RuntimeError("the calling thread already holds this lock")
        ticket = next(self._tickets)
        attempt = 0
        while self._serving != ticket:
            _pause(attempt)
            attempt += 1
        self._owner = me

    def release(self) -> None:
        """Free the lock. Raise RuntimeError if the caller does not hold it."""
        if self._owner != threading.get_ident():
            raise RuntimeError("the calling thread does not hold this lock")
        # Clear the owner first. After the next line another thread may enter.
        self._owner = None
        self._serving += 1  # only the holder writes this, so += is safe

    def __enter__(self) -> "FairLock":
        self.acquire()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.release()


class ReentrantLock:
    """A lock that its holder may acquire again. Each acquire needs a release."""

    def __init__(self) -> None:
        self._inner = BasicLock()
        self._owner: Optional[int] = None
        self._depth = 0

    def acquire(self, timeout: Optional[float] = None) -> bool:
        """Return True once the caller holds the lock, or False on a timeout.

        The timeout has the same meaning as in BasicLock.acquire. A call by the
        holder returns True at once.
        """
        _check_timeout(timeout)
        me = threading.get_ident()
        # This unlocked read is safe. Among live threads, only this one ever stores
        # its own id, so the test is true exactly when this thread holds the lock.
        if self._owner == me:
            self._depth += 1
            return True
        if not self._inner.acquire(timeout):
            return False
        self._owner = me
        self._depth = 1
        return True

    def release(self) -> None:
        """Undo one acquire. The last one frees the lock.

        Raise RuntimeError if the caller does not hold the lock.
        """
        if self._owner != threading.get_ident():
            raise RuntimeError("the calling thread does not hold this lock")
        self._depth -= 1
        if self._depth == 0:
            self._owner = None  # must happen before another thread can enter
            self._inner.release()

    def locked(self) -> bool:
        """Return True if some thread holds the lock at this moment."""
        return self._inner.locked()

    def __enter__(self) -> "ReentrantLock":
        self.acquire()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.release()


class TwoThreadLock:
    """A lock for two threads. One thread uses slot 0 and the other uses slot 1."""

    def __init__(self) -> None:
        self._wants = [False, False]
        self._holds = [False, False]
        self._turn = 0

    def acquire(self, slot: int) -> None:
        """Return once this slot holds the lock.

        Raise ValueError for a slot other than 0 or 1, and RuntimeError if this
        slot already holds the lock.
        """
        _check_slot(slot, 2)
        if self._holds[slot]:
            raise RuntimeError("this slot already holds the lock")
        other = 1 - slot
        # The order matters: announce first, then let the other side go first.
        self._wants[slot] = True
        self._turn = other
        attempt = 0
        while self._wants[other] and self._turn == other:
            _pause(attempt)
            attempt += 1
        self._holds[slot] = True

    def release(self, slot: int) -> None:
        """Free the lock.

        Raise ValueError for a bad slot, and RuntimeError if this slot does not
        hold the lock.
        """
        _check_slot(slot, 2)
        if not self._holds[slot]:
            raise RuntimeError("this slot does not hold the lock")
        self._holds[slot] = False
        self._wants[slot] = False


class ManyThreadLock:
    """A lock for a fixed number of threads. Each one uses its own slot."""

    def __init__(self, slots: int) -> None:
        """Create slots 0 to slots - 1. Raise ValueError if slots is below 1."""
        if isinstance(slots, bool) or not isinstance(slots, int) or slots < 1:
            raise ValueError("slots must be a positive integer")
        self._slots = slots
        self._choosing = [False] * slots
        self._number = [0] * slots  # 0 means "not interested"
        self._holds = [False] * slots

    def acquire(self, slot: int) -> None:
        """Return once this slot holds the lock.

        Raise ValueError for a slot that does not exist, and RuntimeError if
        this slot already holds the lock.
        """
        _check_slot(slot, self._slots)
        if self._holds[slot]:
            raise RuntimeError("this slot already holds the lock")
        # Two threads can pick the same number here, so the slot breaks the tie.
        self._choosing[slot] = True
        mine = 1 + max(self._number)
        self._number[slot] = mine
        self._choosing[slot] = False
        for other in range(self._slots):
            if other == slot:
                continue
            attempt = 0
            # A thread that is still choosing may be about to publish a number
            # that goes before ours, so wait until its number is visible.
            while self._choosing[other]:
                _pause(attempt)
                attempt += 1
            attempt = 0
            while self._goes_before(other, mine, slot):
                _pause(attempt)
                attempt += 1
        self._holds[slot] = True

    def release(self, slot: int) -> None:
        """Free the lock.

        Raise ValueError for a slot that does not exist, and RuntimeError if
        this slot does not hold the lock.
        """
        _check_slot(slot, self._slots)
        if not self._holds[slot]:
            raise RuntimeError("this slot does not hold the lock")
        self._holds[slot] = False
        self._number[slot] = 0

    def _goes_before(self, other: int, mine: int, slot: int) -> bool:
        number = self._number[other]  # read once, because it can change
        return number != 0 and (number, other) < (mine, slot)
