"""o026: ModalLock and FairModalLock.

A modal lock is shared by holders of one mode and closed to every other mode.
FairModalLock also grants modes in the order in which they were requested.
TimedFairModalLock is an extension: a waiter may give up.
"""

from __future__ import annotations

import threading
from collections import deque


def _check_mode(mode: str) -> None:
    if not isinstance(mode, str):
        raise ValueError(f"mode must be a string, got {mode!r}")


class ModalLock:
    """A lock that many holders may share, as long as they all use one mode."""

    def __init__(self) -> None:
        self._changed = threading.Condition()  # guards both fields below
        self._mode: str | None = None  # meaningful only while _holders > 0
        self._holders = 0

    def acquire(self, mode: str) -> None:
        """Block until this caller holds the lock in `mode`, then return None.

        Raise ValueError if `mode` is not a string.
        """
        _check_mode(mode)
        with self._changed:
            # wait_for re-checks after every wake-up, because another mode may
            # have taken the idle lock before this thread ran again.
            self._changed.wait_for(lambda: self._holders == 0 or self._mode == mode)
            self._mode = mode
            self._holders += 1

    def release(self, mode: str) -> None:
        """Give up one hold on `mode` and return None.

        Raise RuntimeError, and change nothing, if the lock is not held in
        `mode`. Raise ValueError if `mode` is not a string.
        """
        _check_mode(mode)
        with self._changed:
            if self._holders == 0 or self._mode != mode:
                raise RuntimeError(f"release of {mode!r}, which is not held")
            self._holders -= 1
            if self._holders == 0:
                self._changed.notify_all()


class _Batch:
    """Neighboring waiters that want the same mode and will enter together."""

    def __init__(self, mode: str, mutex: threading.Lock) -> None:
        self.mode = mode
        self.size = 0
        self.admitted = False
        self.ready = threading.Condition(mutex)  # wakes this batch only


class FairModalLock:
    """A ModalLock that grants modes in the order in which they were requested.

    An acquire never succeeds before an earlier acquire of a different mode.
    Callers of one mode still hold the lock together whenever that rule allows.
    """

    # Invariant between calls: if anyone waits, then someone holds the lock.
    # The last release hands the lock straight to the next batch, so the lock
    # is never idle in a moment when a newcomer could slip in.

    def __init__(self) -> None:
        self._mutex = threading.Lock()  # guards everything below
        self._mode: str | None = None  # meaningful only while _holders > 0
        self._holders = 0  # counts admitted threads, even if not yet awake
        self._queue: deque[_Batch] = deque()  # batches that are not admitted

    def acquire(self, mode: str) -> None:
        """Block until this caller holds the lock in `mode`, then return None.

        Raise ValueError if `mode` is not a string.
        """
        _check_mode(mode)
        with self._mutex:
            if self._try_enter(mode):
                return
            batch = self._join_queue(mode)
            # The releasing thread has already counted us when this returns.
            batch.ready.wait_for(lambda: batch.admitted)

    def release(self, mode: str) -> None:
        """Give up one hold on `mode` and return None.

        Raise RuntimeError, and change nothing, if the lock is not held in
        `mode`. Raise ValueError if `mode` is not a string.
        """
        _check_mode(mode)
        with self._mutex:
            if self._holders == 0 or self._mode != mode:
                raise RuntimeError(f"release of {mode!r}, which is not held")
            self._holders -= 1
            self._admit()

    # The helpers below run with self._mutex held.

    def _try_enter(self, mode: str) -> bool:
        if self._queue:  # a different mode asked earlier
            return False
        if self._holders > 0 and self._mode != mode:
            return False
        self._mode = mode
        self._holders += 1
        return True

    def _join_queue(self, mode: str) -> _Batch:
        # Only the last batch may grow. Joining an older batch of the same mode
        # would jump over the batches behind it.
        if not self._queue or self._queue[-1].mode != mode:
            self._queue.append(_Batch(mode, self._mutex))
        batch = self._queue[-1]
        batch.size += 1
        return batch

    def _admit(self) -> None:
        """Let in every batch at the front that may run now."""
        while self._queue and (
            self._holders == 0 or self._queue[0].mode == self._mode
        ):
            batch = self._queue.popleft()
            self._mode = batch.mode
            self._holders += batch.size
            batch.admitted = True
            batch.ready.notify_all()


class TimedFairModalLock(FairModalLock):
    """A FairModalLock whose waiters may give up.

    A caller that gave up no longer counts as an earlier request.
    """

    def acquire(self, mode: str, timeout: float | None = None) -> bool:
        """Return True once this caller holds the lock in `mode`.

        Return False, holding nothing, if `timeout` seconds pass first. A
        timeout of 0 does not wait, and None waits without a limit. If an
        exception interrupts the wait, the caller holds nothing afterward.
        Raise ValueError if `mode` is not a string, or if `timeout` is
        negative, NaN, or above threading.TIMEOUT_MAX.
        """
        _check_mode(mode)
        if timeout is not None and not 0 <= timeout <= threading.TIMEOUT_MAX:
            raise ValueError(f"bad timeout: {timeout!r}")
        with self._mutex:
            if self._try_enter(mode):
                return True
            batch = self._join_queue(mode)
            try:
                if batch.ready.wait_for(lambda: batch.admitted, timeout):
                    return True
            except BaseException:
                self._withdraw(batch)
                raise
            self._withdraw(batch)
            return False

    def _withdraw(self, batch: _Batch) -> None:
        if batch.admitted:  # admitted, but interrupted before it returned
            self._holders -= 1
        else:
            batch.size -= 1
            if batch.size == 0:
                self._queue.remove(batch)
        # The batch behind may now match the current holders.
        self._admit()
