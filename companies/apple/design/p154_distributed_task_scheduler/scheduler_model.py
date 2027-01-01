"""In-memory model of the scheduler in p154. Standard library only.

One object stands for one partition. Time is a parameter in seconds, so a worker crash can be tested
without waiting. A real partition keeps the same records and orders in a replicated database."""
from __future__ import annotations

import heapq
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import NamedTuple

PENDING, LEASED, SUCCEEDED, FAILED = "pending", "leased", "succeeded", "failed"


class Lease(NamedTuple):
    task_id: str
    token: int
    payload: object
    expires_at: float


@dataclass
class _Task:
    task_id: str
    request: tuple
    payload: object
    queue: str
    priority: int
    ready_at: float
    max_attempts: int
    number: int
    blockers: int = 0
    children: list[str] = field(default_factory=list)
    state: str = PENDING
    attempt: int = 0
    token: int = 0
    lease_owner: str | None = None
    lease_expires_at: float = 0.0
    error: str | None = None


class Scheduler:
    """Hold tasks, hand them to workers for a limited time and track how each one ends."""

    def __init__(self, lease_s: float = 30, base_s: float = 10, cap_s: float = 600, aging_s: float = 60) -> None:
        """A task of priority p is ordered as if it became ready p * aging_s seconds later."""
        self.lease_s, self.base_s, self.cap_s, self.aging_s = lease_s, base_s, cap_s, aging_s
        self._tasks: dict[str, _Task] = {}
        self._waiting: list[tuple[float, int, str]] = []             # (ready_at, number, id)
        self._ready: dict[str, list[tuple[float, int, str]]] = {}    # queue -> (order key, number, id)
        self._leases: list[tuple[float, str, int]] = []              # (expires_at, id, token)

    def submit(self, task_id: str, payload: object, now: float, *, queue: str = "default", priority: int = 5,
               run_at: float = 0, depends_on: Iterable[str] = (), max_attempts: int = 3) -> bool:
        """Add a task and return True, or return False when the same request was accepted before.

        The task becomes ready at the later of `run_at` and the end of its last parent. Priority 0 is
        the most urgent, and 9 is the least. ValueError is raised for a priority outside 0 to 9, for
        max_attempts below 1, for an unknown parent, and for a task id that was used for a different
        request."""
        parents = tuple(dict.fromkeys(depends_on))
        request = (payload, queue, priority, run_at, parents, max_attempts)
        known = self._tasks.get(task_id)
        if known is not None:
            if known.request != request:
                raise ValueError(f"{task_id} was used for a different request")
            return False
        if not 0 <= priority <= 9 or max_attempts < 1:
            raise ValueError("priority must be 0 to 9 and max_attempts at least 1")
        missing = [p for p in parents if p not in self._tasks]
        if missing:
            raise ValueError(f"unknown parent: {missing[0]}")
        task = _Task(task_id, request, payload, queue, priority, max(run_at, now), max_attempts, len(self._tasks))
        self._tasks[task_id] = task
        for parent in map(self._tasks.__getitem__, parents):
            if parent.state == FAILED:
                task.state, task.error = FAILED, "parent_failed"
            elif parent.state != SUCCEEDED:
                task.blockers += 1
                parent.children.append(task_id)
        if task.state == PENDING and task.blockers == 0:
            self._wait(task)
        return True

    def lease(self, worker: str, now: float, queues: Iterable[str] = ("default",)) -> Lease | None:
        """Return the next task for this worker from the given queues, or None when nothing is ready."""
        self.expire(now)
        while self._waiting and self._waiting[0][0] <= now:
            ready_at, number, task_id = heapq.heappop(self._waiting)
            task = self._tasks[task_id]
            if task.state == PENDING and task.ready_at == ready_at:
                key = ready_at + task.priority * self.aging_s
                heapq.heappush(self._ready.setdefault(task.queue, []), (key, number, task_id))
        heads = [self._ready[q] for q in dict.fromkeys(queues) if self._ready.get(q)]
        if not heads:
            return None
        task = self._tasks[heapq.heappop(min(heads, key=lambda heap: heap[0]))[2]]
        task.state, task.lease_owner = LEASED, worker
        task.attempt += 1
        task.token += 1
        task.lease_expires_at = now + self.lease_s
        heapq.heappush(self._leases, (task.lease_expires_at, task.task_id, task.token))
        return Lease(task.task_id, task.token, task.payload, task.lease_expires_at)

    def heartbeat(self, task_id: str, token: int, now: float) -> bool:
        """Extend a live lease to `now + lease_s` and return True. Return False when it is no longer valid."""
        task = self._tasks[task_id]
        if not self._holds(task, token, now):
            return False
        task.lease_expires_at = now + self.lease_s
        return True

    def succeed(self, task_id: str, token: int, now: float) -> bool:
        """Record success and return True. Return False, and change nothing, for an invalid lease."""
        task = self._tasks[task_id]
        if not self._holds(task, token, now):
            return False
        task.state, task.lease_owner = SUCCEEDED, None
        for child in map(self._tasks.__getitem__, task.children):
            child.blockers -= 1
            if child.state == PENDING and child.blockers == 0:
                child.ready_at = max(child.ready_at, now)
                self._wait(child)
        return True

    def fail(self, task_id: str, token: int, now: float, error: str = "error", retryable: bool = True) -> bool:
        """Record a failed attempt and return True. Return False, and change nothing, for an invalid lease."""
        task = self._tasks[task_id]
        if not self._holds(task, token, now):
            return False
        self._end_attempt(task, now, error, retryable)
        return True

    def expire(self, now: float) -> int:
        """End the attempts whose lease ran out, and return how many there were."""
        count = 0
        while self._leases and self._leases[0][0] <= now:
            _, task_id, token = heapq.heappop(self._leases)
            task = self._tasks[task_id]
            if task.state != LEASED or task.token != token:
                continue
            if task.lease_expires_at > now:                          # a heartbeat moved the end
                heapq.heappush(self._leases, (task.lease_expires_at, task_id, token))
                continue
            self._end_attempt(task, now, "lease_expired", True)
            count += 1
        return count

    def status(self, task_id: str) -> dict:
        """Return the state, the number of attempts, the unfinished parents, the ready time and the last error."""
        t = self._tasks[task_id]
        return {"state": t.state, "attempt": t.attempt, "blockers": t.blockers, "ready_at": t.ready_at,
                "lease_owner": t.lease_owner, "error": t.error}

    # Everything below is private.

    def _holds(self, task: _Task, token: int, now: float) -> bool:
        return task.state == LEASED and task.token == token and now < task.lease_expires_at

    def _wait(self, task: _Task) -> None:
        heapq.heappush(self._waiting, (task.ready_at, task.number, task.task_id))

    def _end_attempt(self, task: _Task, now: float, error: str, retryable: bool) -> None:
        task.lease_owner, task.error = None, error
        if retryable and task.attempt < task.max_attempts:
            task.state = PENDING
            task.ready_at = now + min(self.cap_s, self.base_s * 2 ** (task.attempt - 1))
            self._wait(task)
            return
        task.state = FAILED
        stack = list(task.children)
        while stack:                                                 # a loop, so a long chain is safe
            child = self._tasks[stack.pop()]
            if child.state == PENDING:
                child.state, child.error = FAILED, "parent_failed"
                stack.extend(child.children)
