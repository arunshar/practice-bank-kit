"""s054: run gen and score tasks in parallel, with each score after the gen of the same id."""

from __future__ import annotations

import threading
from collections import deque
from collections.abc import Callable, Hashable, Iterable
from typing import Any, NamedTuple

GEN = "gen"
SCORE = "score"

OK = "ok"
FAILED = "failed"
SKIPPED = "skipped"

# States of the gen task of one id.
_NEW, _RUNNING, _DONE, _BROKEN = "new", "running", "done", "broken"
_LONGEST_WAIT = threading.TIMEOUT_MAX / 2  # The OS refuses much longer waits.


class GenFailedError(RuntimeError):
    """The gen task of this id failed, so its score tasks cannot run."""


class MissingGenError(RuntimeError):
    """No gen task was ever submitted for the id of this score task."""


class Task(NamedTuple):
    """One unit of work: its kind ("gen" or "score"), its id, and a function without arguments."""

    kind: str
    task_id: Hashable
    action: Callable[[], Any]


class TaskResult(NamedTuple):
    """The outcome of one task: status "ok", "failed" or "skipped", the value, and the error if any."""

    status: str
    value: Any = None
    error: BaseException | None = None


class _IdState:
    """What the lock knows about one id. The shared mutex guards every field."""

    def __init__(self, mutex: threading.Lock) -> None:
        self.gen = _NEW
        self.active_scores = 0
        # Each id has its own condition, so finishing one gen wakes only its own scores.
        self.gen_ended = threading.Condition(mutex)


class TaskLock:
    """Decide when a gen or score task may start. Many threads may share one instance."""

    def __init__(self) -> None:
        """Start with no known ids."""
        self._mutex = threading.Lock()
        self._states: dict[Hashable, _IdState] = {}

    def acquire(self, kind: str, task_id: Hashable, timeout: float | None = None) -> bool:
        """Return True when the task may start, or False when timeout seconds pass first.

        A gen task may start at once. A score task blocks until the gen task of its id completes.
        Raise GenFailedError for a score whose gen failed. Raise ValueError for an unknown kind,
        a negative timeout, or a second gen task for the same id.
        """
        _check_kind(kind)
        if timeout is not None:
            if not timeout >= 0:  # This form also rejects NaN.
                raise ValueError("timeout must be None or at least 0")
            timeout = min(timeout, _LONGEST_WAIT)

        with self._mutex:
            state = self._state(task_id)
            if kind == GEN:
                if state.gen != _NEW:
                    raise ValueError(f"id {task_id!r} already had a gen task")
                state.gen = _RUNNING
                return True

            # wait_for checks the state before it sleeps, so an early finish is never missed.
            ended = state.gen_ended.wait_for(lambda: state.gen in (_DONE, _BROKEN), timeout)
            if not ended:
                return False
            if state.gen == _BROKEN:
                raise GenFailedError(f"the gen task of id {task_id!r} failed")
            state.active_scores += 1
            return True

    def release(self, kind: str, task_id: Hashable, ok: bool = True) -> None:
        """Report that a started task has ended. ok tells whether it succeeded.

        Raise ValueError for an unknown kind, and RuntimeError when no such task is running.
        """
        _check_kind(kind)
        with self._mutex:
            state = self._states.get(task_id)
            if kind == GEN:
                if state is None or state.gen != _RUNNING:
                    raise RuntimeError(f"no gen task of id {task_id!r} is running")
                state.gen = _DONE if ok else _BROKEN
                state.gen_ended.notify_all()  # Every score of this id may move now.
            else:
                if state is None or state.active_scores == 0:
                    raise RuntimeError(f"no score task of id {task_id!r} is running")
                state.active_scores -= 1

    def _state(self, task_id: Hashable) -> _IdState:
        """Return the state of an id and create it on first use. The caller holds the mutex."""
        state = self._states.get(task_id)
        if state is None:
            state = self._states[task_id] = _IdState(self._mutex)
        return state


def run_pool(tasks: Iterable[Task], workers: int) -> list[TaskResult]:
    """Run every task on the given number of threads and return the results in input order.

    A score starts only after the gen of its id completes. A score whose gen failed is SKIPPED.
    Raise ValueError, before any action runs, for a worker count below 1, an unknown kind,
    two gen tasks with one id, or a score whose id has no gen task in the input.
    """
    _check_workers(workers)
    tasks = list(tasks)
    gen_ids: set[Hashable] = set()
    for task in tasks:
        _check_kind(task.kind)
        if task.kind == GEN:
            if task.task_id in gen_ids:
                raise ValueError(f"id {task.task_id!r} has two gen tasks")
            gen_ids.add(task.task_id)
    for task in tasks:
        if task.task_id not in gen_ids:
            raise ValueError(f"id {task.task_id!r} has a score task and no gen task")

    # All gens come first. A worker that holds a score then waits only for a gen that another
    # worker is already running, so the pool cannot fill up with scores that nobody can free.
    order = deque(sorted(range(len(tasks)), key=lambda index: tasks[index].kind != GEN))
    task_lock = TaskLock()
    results: list[TaskResult | None] = [None] * len(tasks)
    order_mutex = threading.Lock()

    def work() -> None:
        while True:
            with order_mutex:
                if not order:
                    return
                index = order.popleft()
            results[index] = _run_with_lock(task_lock, tasks[index])

    threads = [threading.Thread(target=work) for _ in range(min(workers, len(tasks)))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return results


class TaskPool:
    """Run tasks that arrive over time. A task that may not start yet occupies no worker."""

    def __init__(self, workers: int) -> None:
        """Start the given number of threads. Raise ValueError for a count below 1."""
        _check_workers(workers)
        # One mutex guards every field. Idle workers sleep on the condition.
        self._changed = threading.Condition()
        self._tasks: list[Task] = []
        self._results: list[TaskResult | None] = []
        self._ready: deque[int] = deque()  # Tickets that may start now.
        self._parked: dict[Hashable, list[int]] = {}  # Scores that wait for their gen, by id.
        self._gens: dict[Hashable, str] = {}
        self._unfinished = 0
        self._closed = False
        self._threads = [threading.Thread(target=self._work, daemon=True) for _ in range(workers)]
        for thread in self._threads:
            thread.start()

    def submit(self, task: Task) -> int:
        """Accept a task and return its ticket: 0 for the first task, then 1, and so on.

        Raise ValueError for an unknown kind or a second gen with the same id, and RuntimeError
        after close. A rejected task gets no ticket.
        """
        _check_kind(task.kind)
        with self._changed:
            if self._closed:
                raise RuntimeError("the pool is closed")
            gen = self._gens.get(task.task_id, _NEW)
            if task.kind == GEN and gen != _NEW:
                raise ValueError(f"id {task.task_id!r} already had a gen task")

            ticket = len(self._tasks)
            self._tasks.append(task)
            self._results.append(None)
            self._unfinished += 1
            if task.kind == GEN:
                self._gens[task.task_id] = _RUNNING  # Accepted counts as running here.
                self._make_ready([ticket])
            elif gen == _DONE:
                self._make_ready([ticket])
            elif gen == _BROKEN:
                self._skip([ticket], GenFailedError)
            else:
                self._parked.setdefault(task.task_id, []).append(ticket)
            return ticket

    def close(self) -> list[TaskResult]:
        """Stop new submissions, wait for the accepted tasks, and return results by ticket.

        A score whose gen never arrived is SKIPPED with a MissingGenError. A later call returns
        the same results. Raise RuntimeError when an action of this pool makes the call.
        """
        if threading.current_thread() in self._threads:
            raise RuntimeError("close would wait for the action that called it")
        with self._changed:
            self._closed = True
            for task_id in [key for key in self._parked if key not in self._gens]:
                self._skip(self._parked.pop(task_id), MissingGenError)
            self._changed.notify_all()
        for thread in self._threads:
            thread.join()
        return list(self._results)

    def _work(self) -> None:
        while True:
            with self._changed:
                self._changed.wait_for(
                    lambda: self._ready or (self._closed and self._unfinished == 0))
                if not self._ready:
                    return
                ticket = self._ready.popleft()
                task = self._tasks[ticket]
            result = _run_action(task)  # The mutex is free while the action runs.
            with self._changed:
                self._finish(ticket, result)
                if task.kind == GEN:
                    scores = self._parked.pop(task.task_id, [])
                    if result.status == OK:
                        self._gens[task.task_id] = _DONE
                        self._make_ready(scores)
                    else:
                        self._gens[task.task_id] = _BROKEN
                        self._skip(scores, GenFailedError)

    # The caller of each helper below holds the mutex.

    def _make_ready(self, tickets: list[int]) -> None:
        self._ready.extend(tickets)
        self._changed.notify(len(tickets))

    def _skip(self, tickets: list[int], error: type[RuntimeError]) -> None:
        for ticket in tickets:
            task_id = self._tasks[ticket].task_id
            self._finish(ticket, TaskResult(SKIPPED, None, error(f"id {task_id!r}")))

    def _finish(self, ticket: int, result: TaskResult) -> None:
        self._results[ticket] = result
        self._unfinished -= 1
        if self._unfinished == 0:
            self._changed.notify_all()  # Idle workers may exit after close.


def _run_with_lock(task_lock: TaskLock, task: Task) -> TaskResult:
    """Run one task between acquire and release."""
    try:
        task_lock.acquire(task.kind, task.task_id)
    except GenFailedError as error:
        return TaskResult(SKIPPED, None, error)
    result = _run_action(task)
    task_lock.release(task.kind, task.task_id, ok=result.status == OK)
    return result


def _run_action(task: Task) -> TaskResult:
    """Call the action and turn any exception into a result, so that no worker dies."""
    try:
        return TaskResult(OK, task.action())
    except BaseException as error:  # SystemExit must not end the worker without a release.
        return TaskResult(FAILED, None, error)


def _check_kind(kind: str) -> None:
    if kind not in (GEN, SCORE):
        raise ValueError(f"kind must be {GEN!r} or {SCORE!r}, not {kind!r}")


def _check_workers(workers: int) -> None:
    if type(workers) is not int or workers < 1:
        raise ValueError("workers must be an integer of at least 1")
