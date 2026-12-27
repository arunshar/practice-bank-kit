"""c025: Scheduler that runs submitted functions with their arguments.

The reported round used C++, and task_scheduler.hpp holds that version. This file models
the same design in Python, with a hand-written result handle in the role of std::future.

One condition variable guards two things together: the waiting tasks and the "accepting"
flag. The subclasses change only the order in which waiting tasks are taken.
"""
from __future__ import annotations

import heapq
import math
import threading
import time
from collections import deque
from typing import Any, Callable, Generic, TypeVar

T = TypeVar("T")


class TaskHandle(Generic[T]):
    """The caller's view of one accepted task."""

    def __init__(self) -> None:
        self._finished = threading.Event()
        self._value: Any = None
        self._error: BaseException | None = None

    def result(self, timeout: float | None = None) -> T:
        """Return the task's value, or raise the exception that the task raised.

        The call blocks until the task has finished. It raises TimeoutError when `timeout`
        seconds pass first. It may be called more than once.
        """
        if not self._finished.wait(timeout):
            raise TimeoutError("the task has not finished yet")
        if self._error is not None:
            raise self._error
        return self._value

    def done(self) -> bool:
        """Return True when the task has finished, with a value or with an exception."""
        return self._finished.is_set()

    # The scheduler calls exactly one of these two methods, exactly once.
    def _set_value(self, value: Any) -> None:
        self._value = value  # write the value first, then publish it through the event
        self._finished.set()

    def _set_error(self, error: BaseException) -> None:
        self._error = error
        self._finished.set()


class _Job:
    """A function, its arguments and the handle that receives the outcome."""

    __slots__ = ("fn", "args", "kwargs", "handle")

    def __init__(self, fn: Callable[..., Any], args: tuple, kwargs: dict[str, Any]) -> None:
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.handle: TaskHandle[Any] = TaskHandle()

    def run(self) -> None:
        # BaseException also covers SystemExit. Anything that escaped here would end the
        # worker thread and leave the caller waiting on a handle that never finishes.
        try:
            value = self.fn(*self.args, **self.kwargs)
        except BaseException as error:
            self.handle._set_error(error)
        else:
            self.handle._set_value(value)


class TaskScheduler:
    """Base problem: run submitted functions on worker threads."""

    def __init__(self, worker_count: int) -> None:
        if isinstance(worker_count, bool) or not isinstance(worker_count, int) or worker_count < 1:
            raise ValueError("worker_count must be a positive integer")
        self._changed = threading.Condition()  # guards the waiting tasks and _accepting
        self._accepting = True
        self._workers: list[threading.Thread] = []
        self._make_store()
        try:
            for _ in range(worker_count):
                worker = threading.Thread(target=self._work, daemon=True)
                worker.start()
                self._workers.append(worker)
        except BaseException:
            # A thread failed to start. Stop the ones that did, so that none is leaked.
            self.shutdown()
            raise

    def submit(self, fn: Callable[..., T], /, *args: Any, **kwargs: Any) -> TaskHandle[T]:
        """Return a handle for the call fn(*args, **kwargs), which a worker will run."""
        return self._accept(None, fn, args, kwargs)

    def shutdown(self) -> None:
        """Reject new tasks, finish every accepted task, and join the workers."""
        if threading.current_thread() in self._workers:
            # A worker cannot join itself. Refuse before any state changes.
            raise RuntimeError("shutdown cannot be called from a task of this scheduler")
        with self._changed:
            self._accepting = False
            self._changed.notify_all()
        # Every caller joins, so a second concurrent caller also waits for the drain.
        for worker in self._workers:
            worker.join()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.shutdown()

    # ----- shared private machinery -----

    def _accept(self, key: Any, fn: Callable[..., T], args: tuple,
                kwargs: dict[str, Any]) -> TaskHandle[T]:
        if not callable(fn):
            raise TypeError("fn must be callable")
        job = _Job(fn, args, kwargs)
        with self._changed:
            # The check and the insert share one critical section with shutdown's write.
            if not self._accepting:
                raise RuntimeError("the scheduler is shut down")
            self._put(key, job)
            self._changed.notify()
        return job.handle

    def _work(self) -> None:
        while True:
            job = self._next_job()
            if job is None:
                return
            job.run()  # the lock is not held here
            del job  # do not keep the arguments alive while this worker waits

    def _next_job(self) -> _Job | None:
        """Block until a task may start. Return None when the worker should exit."""
        with self._changed:
            while True:
                delay = self._delay()
                if delay is None:
                    if not self._accepting:
                        return None
                    self._changed.wait()
                elif delay <= 0:
                    return self._take()
                else:
                    self._changed.wait(min(delay, threading.TIMEOUT_MAX))

    # ----- the ordering policy; each method runs with the lock held -----

    def _make_store(self) -> None:
        self._fifo: deque[_Job] = deque()

    def _put(self, key: Any, job: _Job) -> None:
        self._fifo.append(job)

    def _delay(self) -> float | None:
        """Seconds until the next task may start, or None when no task is waiting."""
        return 0.0 if self._fifo else None

    def _take(self) -> _Job:
        return self._fifo.popleft()


class PriorityTaskScheduler(TaskScheduler):
    """Variant 1: the most urgent waiting task starts first."""

    def submit(self, fn: Callable[..., T], /, *args: Any, **kwargs: Any) -> TaskHandle[T]:
        """Return a handle for the call, which has priority 0."""
        return self._accept(0, fn, args, kwargs)

    def submit_with_priority(self, priority: int, fn: Callable[..., T], /, *args: Any,
                             **kwargs: Any) -> TaskHandle[T]:
        """Return a handle for the call. A larger priority number is more urgent."""
        if isinstance(priority, bool) or not isinstance(priority, int):
            raise ValueError("priority must be an integer")
        return self._accept(priority, fn, args, kwargs)

    def _make_store(self) -> None:
        # Entries are (-priority, arrival number, job). Arrival numbers are unique, so a
        # comparison never reaches the job.
        self._heap: list[tuple[int, int, _Job]] = []
        self._arrivals = 0

    def _put(self, key: int, job: _Job) -> None:
        heapq.heappush(self._heap, (-key, self._arrivals, job))
        self._arrivals += 1

    def _delay(self) -> float | None:
        return 0.0 if self._heap else None

    def _take(self) -> _Job:
        return heapq.heappop(self._heap)[2]


class TimedTaskScheduler(TaskScheduler):
    """Variant 2: a task starts at a set time, or as soon after it as a worker is free."""

    def submit(self, fn: Callable[..., T], /, *args: Any, **kwargs: Any) -> TaskHandle[T]:
        """Return a handle for the call, which may start now."""
        return self._accept(time.monotonic(), fn, args, kwargs)

    def submit_at(self, run_at: float, fn: Callable[..., T], /, *args: Any,
                  **kwargs: Any) -> TaskHandle[T]:
        """Return a handle for the call. `run_at` is a reading of time.monotonic()."""
        if isinstance(run_at, bool) or not isinstance(run_at, (int, float)):
            raise ValueError("run_at must be a number")
        try:
            moment = float(run_at)
        except OverflowError:
            moment = math.inf
        if not math.isfinite(moment):
            raise ValueError("run_at must be finite")
        return self._accept(moment, fn, args, kwargs)

    def _make_store(self) -> None:
        self._heap: list[tuple[float, int, _Job]] = []  # (run_at, arrival number, job)
        self._arrivals = 0

    def _put(self, key: float, job: _Job) -> None:
        heapq.heappush(self._heap, (key, self._arrivals, job))
        self._arrivals += 1

    def _delay(self) -> float | None:
        return self._heap[0][0] - time.monotonic() if self._heap else None

    def _take(self) -> _Job:
        job = heapq.heappop(self._heap)[2]
        if self._heap:
            # The notify for the next task may have gone to this worker while another one
            # sleeps without a deadline. Wake one worker to watch the new earliest task.
            self._changed.notify()
        return job


if __name__ == "__main__":
    with TaskScheduler(2) as scheduler:
        total = scheduler.submit(lambda a, b: a + b, 3, 4)
        effect = scheduler.submit(print, "side effect")
        print(total.result(), effect.result())
