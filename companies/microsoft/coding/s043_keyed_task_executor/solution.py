"""s043: a thread-safe task executor with per-key order, a running limit and a total bound."""

from __future__ import annotations

import logging
import threading
import time
from collections import deque
from collections.abc import Callable

MAX_RUNNING = 4
CAPACITY = 1000

_LOG = logging.getLogger(__name__)
_LONGEST_WAIT_MS = int(threading.TIMEOUT_MAX * 1000) // 2  # The OS cannot wait longer than this.


class Task:
    """One unit of work. Subclasses override run, and may override cancel."""

    def run(self) -> None:
        """Do the work. The executor calls this at most once per accepted submission."""
        raise NotImplementedError

    def cancel(self) -> None:
        """React to being dropped before starting. The default does nothing."""


ErrorHandler = Callable[[str, Task, BaseException], None]


class KeyedTaskExecutor:
    """Run tasks so that tasks with the same key run one at a time, in submission order."""

    def __init__(self, max_running: int = MAX_RUNNING, capacity: int = CAPACITY,
                 on_error: ErrorHandler | None = None) -> None:
        """Allow max_running tasks at once, and capacity tasks waiting or running in total.

        Raise ValueError unless both numbers are positive integers. on_error receives the key,
        the task and the exception when run or cancel raises. Without it, the error is logged.
        """
        for name, value in (("max_running", max_running), ("capacity", capacity)):
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        self._capacity = capacity
        self._on_error = _log_error if on_error is None else on_error

        # One lock guards every field below. Both conditions share it.
        self._lock = threading.Lock()
        self._work_available = threading.Condition(self._lock)
        self._slot_freed = threading.Condition(self._lock)

        self._stopping = False
        self._queued = 0
        self._running = 0
        # A key is present exactly while it has a waiting or running task.
        self._waiting: dict[str, deque[Task]] = {}
        # Keys that have a waiting task and no running task. Each such key appears once.
        self._ready: deque[str] = deque()

        # Daemon threads let the program exit even when a task outlives the shutdown timeout.
        self._threads = [threading.Thread(target=self._work, daemon=True)
                         for _ in range(max_running)]
        for thread in self._threads:
            thread.start()

    # ----- public interface -----

    def submit(self, key: str, task: Task) -> bool:
        """Return True if the task was accepted, and False if it was refused.

        A task is refused after shutdown has begun, or when waiting plus running tasks already
        equal the capacity. The call never waits for a task. Raise TypeError if key is not a
        str or task is not a Task.
        """
        _check_submission(key, task)
        with self._lock:
            return self._try_accept(key, task)

    def shutdown(self, timeout_ms: int) -> bool:
        """Refuse new tasks, cancel every task that has not started, and wait for running ones.

        Wait at most timeout_ms milliseconds. Return True if no task is running at the end, and
        False if the time ran out first. Repeated calls are allowed. Raise ValueError unless
        timeout_ms is an integer of at least 0. Raise RuntimeError, and change nothing, when
        one of this executor's own tasks makes the call.
        """
        seconds = _to_seconds(timeout_ms)
        if threading.current_thread() in self._threads:
            raise RuntimeError("a task cannot shut down its own executor")
        deadline = time.monotonic() + seconds

        with self._lock:
            self._stopping = True
            dropped = self._remove_all_queued()
            self._work_available.notify_all()  # Idle workers wake up and exit.
            self._slot_freed.notify_all()      # Blocked submitters wake up and give up.

        # cancel is user code, so it runs outside the lock.
        for key, task in dropped:
            try:
                task.cancel()
            except BaseException as error:
                self._report(key, task, error)

        with self._lock:
            return self._slot_freed.wait_for(lambda: self._running == 0,
                                             max(0.0, deadline - time.monotonic()))

    def counts(self) -> tuple[int, int]:
        """Return (number of waiting tasks, number of running tasks) at one instant."""
        with self._lock:
            return self._queued, self._running

    # ----- helpers that need the lock to be held -----

    def _try_accept(self, key: str, task: Task) -> bool:
        if self._stopping or self._queued + self._running >= self._capacity:
            return False
        queue = self._waiting.get(key)
        if queue is None:  # The key was idle, so it becomes ready now.
            queue = self._waiting[key] = deque()
            self._ready.append(key)
            self._work_available.notify()
        queue.append(task)
        self._queued += 1
        return True

    def _remove_all_queued(self) -> list[tuple[str, Task]]:
        dropped = [(key, task) for key, queue in self._waiting.items() for task in queue]
        for queue in self._waiting.values():
            queue.clear()
        for key in self._ready:  # A running key stays until its task ends.
            del self._waiting[key]
        self._ready.clear()
        self._queued = 0
        return dropped

    def _finish(self, key: str) -> None:
        self._running -= 1
        if self._waiting[key]:
            self._ready.append(key)  # The back of the line gives other keys a turn.
            self._work_available.notify()
        else:
            del self._waiting[key]
        self._slot_freed.notify_all()

    # ----- worker side -----

    def _work(self) -> None:
        while True:
            with self._lock:
                while not self._ready and not self._stopping:
                    self._work_available.wait()
                if not self._ready:
                    return  # Shutdown began, and it emptied every queue.
                key = self._ready.popleft()
                task = self._waiting[key].popleft()
                self._queued -= 1
                self._running += 1
            try:
                task.run()
            except BaseException as error:  # Even SystemExit must not kill a worker.
                self._report(key, task, error)
            finally:
                with self._lock:
                    self._finish(key)

    def _report(self, key: str, task: Task, error: BaseException) -> None:
        try:
            self._on_error(key, task, error)
        except BaseException:
            _LOG.exception("the error handler itself failed")


class WaitingKeyedTaskExecutor(KeyedTaskExecutor):
    """Variant: a submitter may wait for room when the executor is full."""

    def submit_wait(self, key: str, task: Task, timeout_ms: int) -> bool:
        """Return True once the task is accepted, waiting up to timeout_ms milliseconds for room.

        Return False if there is still no room when the time runs out, or if shutdown has begun
        or begins during the wait. Raise the same errors as submit for a bad key or task, and
        ValueError unless timeout_ms is an integer of at least 0.
        """
        _check_submission(key, task)
        seconds = _to_seconds(timeout_ms)
        with self._lock:
            self._slot_freed.wait_for(
                lambda: self._stopping or self._queued + self._running < self._capacity, seconds)
            return self._try_accept(key, task)


def _check_submission(key: str, task: Task) -> None:
    if not isinstance(key, str):
        raise TypeError("key must be a str")
    if not isinstance(task, Task):
        raise TypeError("task must be a Task")


def _to_seconds(timeout_ms: int) -> float:
    if type(timeout_ms) is not int or timeout_ms < 0:
        raise ValueError("timeout_ms must be an integer of at least 0")
    return min(timeout_ms, _LONGEST_WAIT_MS) / 1000


def _log_error(key: str, task: Task, error: BaseException) -> None:
    _LOG.error("task %r with key %r failed", task, key, exc_info=error)
