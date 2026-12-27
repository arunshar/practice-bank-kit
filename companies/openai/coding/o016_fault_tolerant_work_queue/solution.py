"""o016: Fault-tolerant work queue with retries and a dead-letter queue."""

from __future__ import annotations

import heapq
import math
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

BLOCKED = "blocked"
READY = "ready"
RESERVED = "reserved"
COOLING = "cooling"
DONE = "done"
DEAD = "dead"


def _check_seconds(name: str, value: float, allow_zero: bool) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    try:
        finite = math.isfinite(value)
    except OverflowError:  # an int such as 10**400 does not fit in a float
        finite = False
    if not finite or value < 0 or (value == 0 and not allow_zero):
        raise ValueError(f"{name} is out of range")


@dataclass
class _Job:
    job_id: str
    enqueued_at: float  # set once, so the place in the queue never changes
    timeout: float
    allowed_failures: int  # the job is dead when failures reaches this number
    failures: int = 0
    state: str = READY
    receipt: int = 0  # number of the latest reservation, 0 before the first one
    reserved_at: float = 0.0
    waiting_on: int = 0  # prerequisites that are not done yet
    dependents: list[_Job] = field(default_factory=list)
    timer: int = 0  # number of the one live timer, 0 when there is none
    in_ready_heap: bool = False


class WorkQueue:
    """A work queue with reservations, retries, dependencies and a dead-letter queue.

    clock returns the current time in seconds and must not go backward.
    With max_retry_is_total=False, max_retry counts the tries after the first
    one. With True, it counts every try.
    """

    def __init__(
        self,
        clock: Callable[[], float] = time.monotonic,
        max_retry_is_total: bool = False,
    ) -> None:
        self._clock = clock
        self._max_retry_is_total = max_retry_is_total
        self._last_time = -math.inf
        self._jobs: dict[str, _Job] = {}
        self._dlq: list[str] = []
        # (enqueued_at, job_id). An entry is skipped if its job is not READY.
        self._ready: list[tuple[float, str]] = []
        # (when, enqueued_at, job_id, timer). Lease ends and cooldown ends.
        self._timers: list[tuple[float, float, str, int]] = []
        self._timer_count = 0

    # ----- public operations -----

    def enqueue(
        self,
        job_id: str,
        timeout: float,
        max_retry: int,
        depends_on: Iterable[str] = (),
    ) -> None:
        """Add a job that can be reserved once every job in depends_on is done.

        Raise ValueError, and change nothing, for a bad or used job_id, a
        timeout that is not a positive finite number, a bad max_retry, or a
        prerequisite that was not enqueued before.
        """
        now = self._advance()
        if not isinstance(job_id, str) or not job_id:
            raise ValueError("job_id must be a non-empty string")
        if job_id in self._jobs:
            raise ValueError(f"job_id {job_id!r} is already used")
        _check_seconds("timeout", timeout, allow_zero=False)
        if isinstance(max_retry, bool) or not isinstance(max_retry, int):
            raise ValueError("max_retry must be an integer")
        if max_retry < (1 if self._max_retry_is_total else 0):
            raise ValueError("max_retry is too small")
        if isinstance(depends_on, str):
            raise ValueError("depends_on must be a list of job ids")
        prerequisites = set(depends_on)  # a repeated id counts once
        # Every edge points to an older job, so no cycle can form.
        for other in prerequisites:
            if other not in self._jobs:
                raise ValueError(f"unknown prerequisite {other!r}")

        allowed = max_retry if self._max_retry_is_total else max_retry + 1
        job = _Job(job_id, now, timeout, allowed)
        self._jobs[job_id] = job
        for other in prerequisites:
            prerequisite = self._jobs[other]
            if prerequisite.state != DONE:
                prerequisite.dependents.append(job)
                job.waiting_on += 1
        if job.waiting_on:
            job.state = BLOCKED
        else:
            self._make_ready(job)

    def reserve(self, job_id: str) -> int | None:
        """Reserve this job and return its receipt, or None if it is not ready.

        The receipts of one job are 1, 2, 3 and so on. Raise KeyError for an
        unknown job.
        """
        now = self._advance()
        job = self._jobs[job_id]
        return self._reserve(job, now) if job.state == READY else None

    def reserve_next(self) -> tuple[str, int] | None:
        """Reserve the first ready job and return (job_id, receipt), or None.

        Jobs are ordered by the time of their enqueue call, then by job_id.
        """
        now = self._advance()
        while self._ready:
            _, job_id = heapq.heappop(self._ready)
            job = self._jobs[job_id]
            job.in_ready_heap = False
            if job.state == READY:  # otherwise it was reserved by name
                return job_id, self._reserve(job, now)
        return None

    def pass_(self, job_id: str, receipt: int | None = 0) -> bool:
        """Mark a reserved job as done. Return False if the call is rejected.

        The call is rejected when the job is not reserved now or when receipt
        belongs to another reservation. A receipt of 0 skips the second check,
        and a receipt of None is always rejected. Raise KeyError for an
        unknown job.
        """
        self._advance()
        job = self._jobs[job_id]
        if not self._holds(job, receipt):
            return False
        job.state = DONE
        job.timer = 0
        for dependent in job.dependents:
            dependent.waiting_on -= 1
            if dependent.waiting_on == 0:
                self._make_ready(dependent)
        job.dependents.clear()
        return True

    def complete(self, job_id: str, receipt: int | None = 0) -> bool:
        """Do the same as pass_, under the other reported name."""
        return self.pass_(job_id, receipt)

    def fail(self, job_id: str, receipt: int | None = 0) -> bool:
        """Record a failed try of a reserved job. Return False if rejected.

        The job becomes ready again or moves to the dead-letter queue. The
        receipt rules and the errors are the same as for pass_.
        """
        self._advance()
        job = self._jobs[job_id]
        if not self._holds(job, receipt):
            return False
        self._record_failure(job)
        return True

    def preempt(
        self,
        job_id: str,
        cooldown: float,
        receipt: int | None = 0,
        preempted_at: float | None = None,
    ) -> bool:
        """Take a reserved job away from its worker. Return False if rejected.

        The job can be reserved again from preempted_at + cooldown onward, and
        no retry is used. preempted_at defaults to the current time. Raise
        ValueError for a negative cooldown, or for a preempted_at in the future
        or before the reservation. The receipt rules are the same as for pass_.
        """
        now = self._advance()
        _check_seconds("cooldown", cooldown, allow_zero=True)
        job = self._jobs[job_id]
        if not self._holds(job, receipt):
            return False
        start = now if preempted_at is None else preempted_at
        if not job.reserved_at <= start <= now:
            raise ValueError("preempted_at is outside the reservation")
        ready_at = start + cooldown
        if ready_at <= now:
            self._make_ready(job)
        else:
            job.state = COOLING
            self._set_timer(job, ready_at)
        return True

    def get_dlq(self) -> list[str]:
        """Return the ids of the jobs that ran out of tries, oldest entry first."""
        self._advance()
        return list(self._dlq)

    def status(self, job_id: str) -> str:
        """Return blocked, ready, reserved, cooling, done or dead."""
        self._advance()
        return self._jobs[job_id].state

    # ----- transitions -----

    def _advance(self) -> float:
        """Read the clock and apply every timer that is due."""
        now = self._clock()
        if not now >= self._last_time:
            raise ValueError("the clock went backward")
        self._last_time = now
        while self._timers and self._timers[0][0] <= now:
            _, _, job_id, timer = heapq.heappop(self._timers)
            job = self._jobs[job_id]
            if job.timer != timer:
                continue  # the job left that state before the timer was due
            if job.state == RESERVED:
                self._record_failure(job)  # a lost worker costs one try
            else:
                self._make_ready(job)  # the cooldown is over
        return now

    def _reserve(self, job: _Job, now: float) -> int:
        job.state = RESERVED
        job.receipt += 1
        job.reserved_at = now
        self._set_timer(job, now + job.timeout)
        return job.receipt

    def _record_failure(self, job: _Job) -> None:
        job.failures += 1
        if job.failures >= job.allowed_failures:
            job.state = DEAD
            job.timer = 0
            self._dlq.append(job.job_id)  # its dependents stay blocked
        else:
            self._make_ready(job)

    def _make_ready(self, job: _Job) -> None:
        job.state = READY
        job.timer = 0
        # The key never changes, so an entry that is still there is still right.
        if not job.in_ready_heap:
            job.in_ready_heap = True
            heapq.heappush(self._ready, (job.enqueued_at, job.job_id))

    def _set_timer(self, job: _Job, when: float) -> None:
        self._timer_count += 1
        job.timer = self._timer_count
        heapq.heappush(self._timers, (when, job.enqueued_at, job.job_id, job.timer))

    @staticmethod
    def _holds(job: _Job, receipt: int | None) -> bool:
        return job.state == RESERVED and (receipt == 0 or receipt == job.receipt)
