"""Worker task assignment on a support platform, in four steps and four variants."""

from __future__ import annotations

import heapq
from collections.abc import Callable, Iterable, Sequence
from typing import Any, NamedTuple, Optional


class _Worker(NamedTuple):
    name: str
    skills: frozenset[str]  # one specialty in the base problem, and several in Variant 3
    max_tasks: Optional[int]


class _Task(NamedTuple):
    task_id: str
    duration: int
    required: Optional[frozenset[str]]  # None means that the task has no skill rule
    account: Optional[str]  # None means that the account is unknown


# ---------- reading and checking the input ----------


def _check_int(value: object, minimum: int, label: str) -> int:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{label} must be a whole number of at least {minimum}: {value!r}")
    return value


def _check_name(value: object, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} must be text that is not empty: {value!r}")
    return value


def _read_skills(value: object) -> frozenset[str]:
    # A plain string would silently become a set of single letters.
    if not isinstance(value, (list, tuple, set, frozenset)):
        raise ValueError(f"expected a list of skills: {value!r}")
    return frozenset(_check_name(skill, "a skill") for skill in value)


def _read_workers(workers: Sequence[Any], several_skills: bool = False) -> list[_Worker]:
    staff: list[_Worker] = []
    seen: set[str] = set()
    for row in workers:
        row = {"name": row} if isinstance(row, str) else row
        name = _check_name(row["name"], "a worker name")
        if name in seen:
            raise ValueError(f"repeated worker name: {name!r}")
        seen.add(name)
        limit = None
        if several_skills:
            skills = _read_skills(row["specialties"])
            if row.get("maxTasks") is not None:
                limit = _check_int(row["maxTasks"], 0, "maxTasks")
        else:
            skills = _read_skills([row["specialty"]] if "specialty" in row else [])
        staff.append(_Worker(name, skills, limit))
    return staff


def _read_task(row: dict) -> _Task:
    task_id = _check_name(row["id"], "a task id")
    duration = _check_int(row["duration"], 0, "duration")
    required = None
    if "requiredSpecialties" in row:
        required = _read_skills(row["requiredSpecialties"])
    return _Task(task_id, duration, required, row.get("accountId") or None)


def _read_tasks(tasks: Sequence[dict]) -> list[_Task]:
    result = [_read_task(row) for row in tasks]
    if len({task.task_id for task in result}) != len(result):
        raise ValueError("repeated task id")
    return result


def _read_events(events: Iterable[dict], staff: list[_Worker], with_status: bool = False
                 ) -> dict[int, list[tuple[int, bool]]]:
    """Group the events as {task index: [(worker position, is online afterwards)]}."""
    position = {worker.name: i for i, worker in enumerate(staff)}
    grouped: dict[int, list[tuple[int, bool]]] = {}
    for event in events:
        if event["worker"] not in position:
            raise ValueError(f"unknown worker: {event['worker']!r}")
        status = event["status"] if with_status else "offline"
        if status not in ("online", "offline"):
            raise ValueError(f"unknown status: {status!r}")
        index = _check_int(event["afterTaskIndex"], 0, "afterTaskIndex")
        grouped.setdefault(index, []).append((position[event["worker"]], status == "online"))
    return grouped


# ---------- the four steps ----------


def assign_tasks(
    workers: Sequence[Any], tasks: Sequence[dict], offlineEvents: Sequence[dict] = ()
) -> list[dict]:
    """Return {"taskId", "worker"} for each task that somebody can take, in task order.

    A worker is a name or {"name", "specialty"}. A task that nobody can take is
    left out. Bad input raises ValueError.
    """
    staff, jobs = _read_workers(workers), _read_tasks(tasks)
    leaving = _read_events(offlineEvents, staff)
    loads = [0] * len(staff)
    online = [True] * len(staff)
    specialty_of = [next(iter(worker.skills), None) for worker in staff]

    # One heap of (load, position) per specialty, so each worker is in exactly one heap.
    # A stored load may be old, but it is never above the real one, because loads only grow.
    heaps: dict[Optional[str], list[tuple[int, int]]] = {}
    for i, specialty in enumerate(specialty_of):
        heaps.setdefault(specialty, []).append((0, i))  # equal loads, so this is a heap

    def lightest(heap: list[tuple[int, int]]) -> Optional[int]:
        while heap:
            load, i = heap[0]
            if not online[i]:
                heapq.heappop(heap)  # nobody comes back, so drop the entry for good
            elif load != loads[i]:
                heapq.heapreplace(heap, (loads[i], i))  # refresh an old entry
            else:
                return i
        return None

    # account -> specialty -> the last worker with that specialty who got a task of the account.
    # Two online workers with one specialty never share an account, because the second one
    # is chosen only when the first one is gone.
    handlers: dict[str, dict[Optional[str], int]] = {}
    answer: list[dict] = []
    for index, task in enumerate(jobs):
        # Apply the events of the task before this one here, at the top of the loop. Code at
        # the bottom would miss them when that task was skipped.
        for i, _ in leaving.get(index - 1, ()):
            online[i] = False
        groups = heaps.keys() if task.required is None else heaps.keys() & task.required

        known = handlers.get(task.account, {}) if task.account else {}
        candidates = [known[g] for g in groups if g in known and online[known[g]]]
        if not candidates:
            tops = (lightest(heaps[g]) for g in groups)
            candidates = [i for i in tops if i is not None]
        if not candidates:
            continue
        chosen = min(candidates, key=lambda i: (loads[i], i))

        loads[chosen] += task.duration
        if task.account:
            handlers.setdefault(task.account, {})[specialty_of[chosen]] = chosen
        answer.append({"taskId": task.task_id, "worker": staff[chosen].name})
    return answer


# ---------- variants ----------


class _State:
    """Loads, task counts and account history for a fixed list of workers."""

    def __init__(self, staff: list[_Worker]) -> None:
        self.staff = staff
        self.loads = [0] * len(staff)
        self.counts = [0] * len(staff)
        self.online = [True] * len(staff)
        self.history: set[tuple[int, str]] = set()  # (worker position, account)

    def knows(self, i: int, account: Optional[str]) -> bool:
        return account is not None and (i, account) in self.history

    def give(self, i: int, task: _Task) -> None:
        self.loads[i] += task.duration
        self.counts[i] += 1
        if task.account is not None:
            self.history.add((i, task.account))

    def has_any_skill(self, i: int, task: _Task) -> bool:
        return task.required is None or not task.required.isdisjoint(self.staff[i].skills)

    def choose(self, task: _Task, able: Callable[[int, _Task], bool],
               max_gap: Optional[int] = None) -> Optional[int]:
        """Scan everybody: earlier handler first, then load, then list order."""
        group = [i for i in range(len(self.staff)) if self.online[i] and able(i, task)]
        if not group:
            return None
        ceiling = None if max_gap is None else min(self.loads[i] for i in group) + max_gap

        def key(i: int) -> tuple[bool, int, int]:
            close = ceiling is None or self.loads[i] <= ceiling
            return not (close and self.knows(i, task.account)), self.loads[i], i

        return min(group, key=key)


def _run(state: _State, jobs: list[_Task], events: dict[int, list[tuple[int, bool]]],
         able: Callable[[int, _Task], bool], max_gap: Optional[int] = None) -> list[dict]:
    answer = []
    for index, task in enumerate(jobs):
        for i, is_online in events.get(index - 1, ()):
            state.online[i] = is_online
        chosen = state.choose(task, able, max_gap)
        if chosen is not None:
            state.give(chosen, task)
            answer.append({"taskId": task.task_id, "worker": state.staff[chosen].name})
    return answer


def assign_with_status_events(
    workers: Sequence[Any], tasks: Sequence[dict], status_events: Sequence[dict]
) -> list[dict]:
    """Return the same list as assign_tasks when workers can also come back (Variant 1).

    An event is {"worker", "afterTaskIndex", "status"}, and the status is
    "online" or "offline". Events after the same task apply in list order.
    """
    state = _State(_read_workers(workers))
    jobs = _read_tasks(tasks)
    return _run(state, jobs, _read_events(status_events, state.staff, True), state.has_any_skill)


def assign_with_affinity_gap(
    workers: Sequence[Any], tasks: Sequence[dict], offlineEvents: Sequence[dict], max_gap: int
) -> list[dict]:
    """Return the same list as assign_tasks when affinity has a limit (Variant 2).

    An earlier handler comes first only when their load is at most max_gap above
    the smallest load among the workers who can take the task.
    """
    _check_int(max_gap, 0, "max_gap")
    state = _State(_read_workers(workers))
    jobs = _read_tasks(tasks)
    return _run(state, jobs, _read_events(offlineEvents, state.staff), state.has_any_skill, max_gap)


def assign_with_limits(workers: Sequence[dict], tasks: Sequence[dict]) -> list[dict]:
    """Return the list when a worker needs every skill and has a task limit (Variant 3).

    A worker is {"name", "specialties", "maxTasks"}. A maxTasks of None, or a
    missing one, means that there is no limit.
    """
    state = _State(_read_workers(workers, several_skills=True))

    def able(i: int, task: _Task) -> bool:
        limit = state.staff[i].max_tasks
        has_room = limit is None or state.counts[i] < limit
        return has_room and (task.required or frozenset()) <= state.staff[i].skills

    return _run(state, _read_tasks(tasks), {}, able)


class SupportDesk:
    """Variant 4: the rules of Step 4 on a live desk, where tasks also finish."""

    def __init__(self, workers: Sequence[Any]) -> None:
        """Start with every worker online and idle. Bad workers raise ValueError."""
        self._state = _State(_read_workers(workers))
        self._position = {worker.name: i for i, worker in enumerate(self._state.staff)}
        self._open: dict[str, tuple[int, int]] = {}  # task id -> (worker position, duration)
        self._used_ids: set[str] = set()

    def assign(self, task: dict) -> Optional[str]:
        """Give the task to a worker and return the name, or None when nobody can take it.

        An id that was assigned before raises ValueError. An unassigned task may be retried.
        """
        job = _read_task(task)
        if job.task_id in self._used_ids:
            raise ValueError(f"task id was already assigned: {job.task_id!r}")
        chosen = self._state.choose(job, self._state.has_any_skill)
        if chosen is None:
            return None
        self._state.give(chosen, job)
        self._open[job.task_id] = (chosen, job.duration)
        self._used_ids.add(job.task_id)
        return self._state.staff[chosen].name

    def complete(self, task_id: str) -> None:
        """Finish an open task and lower the load of its worker by the duration.

        An id that is not open raises ValueError. The account history stays.
        """
        if task_id not in self._open:
            raise ValueError(f"task is not open: {task_id!r}")
        worker, duration = self._open.pop(task_id)
        self._state.loads[worker] -= duration

    def set_available(self, name: str, available: bool) -> None:
        """Turn new tasks on or off for one worker. Open tasks stay with the worker.

        An unknown name raises ValueError.
        """
        if name not in self._position:
            raise ValueError(f"unknown worker: {name!r}")
        self._state.online[self._position[name]] = bool(available)
