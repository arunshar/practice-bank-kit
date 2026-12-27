"""o031 drill file 2: the same scheduler with four quieter bugs.

Copy this file over exercise.py, then work from the second set of reports in question.md.
"""

import asyncio
import heapq
import inspect
import math
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class JobStatus(Enum):
    """The state of a job."""

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(eq=False)
class Job:
    """One call to make at the clock reading run_at."""

    func: Callable[..., Any]
    args: tuple = ()
    kwargs: dict[str, Any] = field(default_factory=dict)
    run_at: float = 0.0
    status: JobStatus = JobStatus.PENDING
    result: Any = None
    error: BaseException | None = None


_MAX_SLEEP = 3600.0


def _check_job(job: Job) -> None:
    """Raise when a job cannot be scheduled."""
    if not callable(job.func):
        raise TypeError("func must be callable")
    if isinstance(job.run_at, bool) or not isinstance(job.run_at, (int, float)):
        raise ValueError("run_at must be a number")
    try:
        finite = math.isfinite(job.run_at)
    except OverflowError:  # an int that no float can hold
        finite = False
    if not finite:
        raise ValueError("run_at must be finite and fit in a float")
    if job.status is not JobStatus.PENDING:
        raise ValueError("the job has already finished")


class _JobHeap:
    """Jobs ordered by run time. It is not thread safe."""

    def __init__(self) -> None:
        self._heap: list[tuple[float, Job]] = []

    def push(self, job: Job) -> None:
        heapq.heappush(self._heap, (job.run_at, job))

    def pop_due(self, now: float) -> list[Job]:
        """Remove and return every job with run_at <= now, earliest first."""
        due = []
        while self._heap and self._heap[0][0] <= now:
            due.append(heapq.heappop(self._heap)[1])
        return due

    def sleep_time(self, now: float) -> float | None:
        """Return the seconds until the next job is due, or None when the heap is empty."""
        if not self._heap:
            return None
        return min(max(self._heap[0][0] - now, 0.0), _MAX_SLEEP)


class InMemoryScheduler:
    """Part 1: runs each due job on its own thread."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._jobs = _JobHeap()
        self._changed = threading.Condition()
        self._active: set[int] = set()
        self._token: object | None = None
        self._dispatcher: threading.Thread | None = None

    def submit(self, job: Job) -> None:
        """Add a job, which stays PENDING until it has run."""
        with self._changed:
            _check_job(job)
            if id(job) in self._active:
                raise ValueError("the job is already submitted")
            self._active.add(id(job))
            self._jobs.push(job)

    def run_pending(self) -> list[Job]:
        """Start every job that is due now and return those jobs in starting sequence."""
        with self._changed:
            due = self._jobs.pop_due(self._clock())
        for job in due:
            threading.Thread(target=self._execute, args=(job,), daemon=True).start()
        return due

    def start(self) -> None:
        """Start jobs in the background as they become due."""
        with self._changed:
            if self._token is not None:
                return
            self._token = object()
            self._dispatcher = threading.Thread(target=self._dispatch, args=(self._token,), daemon=True)
            self._dispatcher.start()

    def stop(self) -> None:
        """Stop starting jobs. Running jobs continue and waiting jobs stay PENDING."""
        with self._changed:
            dispatcher = self._dispatcher
            self._token = self._dispatcher = None
            self._changed.notify_all()
        if dispatcher is not None:
            dispatcher.join()

    def wait(self, job: Job, timeout: float | None = None) -> bool:
        """Return True once the job has finished, or False after timeout real seconds."""
        with self._changed:
            if job.status is JobStatus.PENDING and id(job) not in self._active:
                raise ValueError("the job was never submitted")
            return self._changed.wait_for(lambda: job.status is not JobStatus.PENDING, timeout)

    def _dispatch(self, token: object) -> None:
        while True:
            with self._changed:
                while self._token is token and (pause := self._jobs.sleep_time(self._clock())) != 0:
                    self._changed.wait(pause)
                if self._token is not token:
                    return
            self.run_pending()

    def _execute(self, job: Job) -> None:
        try:
            with self._changed:
                result = job.func(*job.args, **job.kwargs)
        except BaseException as error:
            self._finish(job, JobStatus.FAILED, error=error)
        else:
            self._finish(job, JobStatus.COMPLETED, result=result)

    def _finish(self, job: Job, status: JobStatus, result: Any = None, error: BaseException | None = None) -> None:
        with self._changed:
            job.result, job.error = result, error
            job.status = status
            self._active.discard(id(job))
            self._changed.notify_all()


class AsyncScheduler:
    """Part 2: runs each due job on the event loop of the caller."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._jobs = _JobHeap()
        self._changed = asyncio.Event()
        self._active: dict[int, asyncio.Event] = {}
        self._tasks: set[asyncio.Task[None]] = set()
        self._token: object | None = None
        self._worker: asyncio.Task[None] | None = None

    def submit(self, job: Job) -> None:
        """Add a job, which stays PENDING until it has run. Call this on the event loop thread."""
        _check_job(job)
        if id(job) in self._active:
            raise ValueError("the job is already submitted")
        self._active[id(job)] = asyncio.Event()
        self._jobs.push(job)

    def run_pending(self) -> list[Job]:
        """Start every job that is due now and return those jobs in starting sequence."""
        due = self._jobs.pop_due(self._clock())
        for job in due:
            task = asyncio.get_running_loop().create_task(self._execute(job))
            self._tasks.add(task)
            task.add_done_callback(lambda done, job=job: self._forget(done, job))
        return due

    def _forget(self, task: asyncio.Task[None], job: Job) -> None:
        self._tasks.discard(task)
        if not task.cancelled():
            task.exception()
        if job.status is JobStatus.PENDING:
            self._finish(job, JobStatus.FAILED, error=asyncio.CancelledError())

    def start(self) -> None:
        """Start jobs in the background as they become due. An event loop must be running."""
        if self._token is not None:
            return
        loop = asyncio.get_running_loop()
        self._token = object()
        self._worker = loop.create_task(self._run(self._token))

    async def stop(self) -> None:
        """Stop starting jobs. Running jobs continue and waiting jobs stay PENDING."""
        worker = self._worker
        self._token = self._worker = None
        self._changed.set()
        if worker is not None:
            await worker

    async def wait(self, job: Job, timeout: float | None = None) -> bool:
        """Return True once the job has finished, or False after timeout real seconds."""
        finished = self._active.get(id(job))
        if finished is None:
            if job.status is JobStatus.PENDING:
                raise ValueError("the job was never submitted")
            return True
        try:
            await asyncio.wait_for(finished.wait(), timeout)
        except asyncio.TimeoutError:
            pass
        return job.status is not JobStatus.PENDING

    async def _run(self, token: object) -> None:
        while self._token is token:
            self.run_pending()
            self._changed.clear()
            pause = self._jobs.sleep_time(self._clock())
            try:
                await asyncio.wait_for(self._changed.wait(), pause)
            except asyncio.TimeoutError:
                pass

    async def _execute(self, job: Job) -> None:
        try:
            result = job.func(*job.args, **job.kwargs)
            if inspect.isawaitable(result):
                result = await result
        except BaseException as error:
            self._finish(job, JobStatus.FAILED, error=error)
            if not isinstance(error, Exception):
                raise
        else:
            self._finish(job, JobStatus.COMPLETED, result=result)

    def _finish(self, job: Job, status: JobStatus, result: Any = None, error: BaseException | None = None) -> None:
        job.result, job.error = result, error
        job.status = status
        self._active.pop(id(job)).set()
