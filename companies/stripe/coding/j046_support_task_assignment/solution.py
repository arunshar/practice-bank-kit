"""Worker task assignment on a support platform, in four parts and three variants."""

from __future__ import annotations

import heapq
from collections.abc import Iterable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Worker:
    """One support worker.

    max_tasks is the most tasks the worker may hold, and None means no limit.
    shift is (start, end) in minutes, and None means that the worker is always on shift.
    """

    name: str
    skills: frozenset[str] | set[str] = frozenset()
    max_tasks: int | None = None
    shift: tuple[int, int] | None = None


@dataclass(frozen=True)
class Task:
    """One support task.

    effort is a positive whole number that is added to the load of the chosen worker.
    An empty account means that the account is unknown.
    minute is the arrival time, and only assign_with_shifts reads it.
    """

    task_id: str
    effort: int = 1
    skills: frozenset[str] | set[str] = frozenset()
    account: str = ""
    minute: int = 0


def assign_least_busy(workers: Sequence[Worker], tasks: Sequence[Task]) -> list[str | None]:
    """Part 1: return the worker name for each task, in task order.

    Only the load decides, and the earlier worker in the input wins a tie.
    An entry is None when nobody can take the task. Bad input raises ValueError.
    """
    return _assign_batch(workers, tasks)


def assign_with_skills(workers: Sequence[Worker], tasks: Sequence[Task]) -> list[str | None]:
    """Part 2: as Part 1, but the worker must have every skill that the task needs."""
    return _assign_batch(workers, tasks, use_skills=True)


def assign_with_affinity(workers: Sequence[Worker], tasks: Sequence[Task]) -> list[str | None]:
    """Part 3: as Part 2, but qualified workers who handled the account before come first."""
    return _assign_batch(workers, tasks, use_skills=True, use_affinity=True)


def assign_with_limits(workers: Sequence[Worker], tasks: Sequence[Task]) -> list[str | None]:
    """Part 4: as Part 3, but a worker who already holds max_tasks tasks is skipped."""
    return _assign_batch(workers, tasks, use_skills=True, use_affinity=True, use_limits=True)


def assign_with_affinity_gap(
    workers: Sequence[Worker], tasks: Sequence[Task], max_gap: int
) -> list[str | None]:
    """Variant 1: as Part 4, but affinity has a limit.

    An earlier handler comes first only when their load is at most max_gap above
    the smallest load among the workers who can take the task.
    A negative or non-integer max_gap raises ValueError.
    """
    _check_int(max_gap, 0, "max_gap")
    return _assign_batch(
        workers, tasks, use_skills=True, use_affinity=True, use_limits=True, max_gap=max_gap
    )


def assign_with_shifts(workers: Sequence[Worker], tasks: Sequence[Task]) -> list[str | None]:
    """Variant 2: as Part 4, but a worker is also skipped outside their shift.

    A shift (start, end) includes minute start and excludes minute end.
    """
    staff = _check_workers(workers)
    _check_tasks(tasks)
    state = _State(staff)
    answer: list[str | None] = []
    for task in tasks:
        on_shift = (
            i
            for i, worker in enumerate(staff)
            if worker.shift is None or worker.shift[0] <= task.minute < worker.shift[1]
        )
        chosen = state.best_of(on_shift, task)
        if chosen is not None:
            state.give(chosen, task)
        answer.append(None if chosen is None else staff[chosen].name)
    return answer


class SupportDesk:
    """Variant 3: the rules of Part 4 on a live desk, where tasks also finish."""

    def __init__(self, workers: Sequence[Worker]) -> None:
        """Start with every worker available and idle. Bad workers raise ValueError."""
        self._staff = _check_workers(workers)
        self._state = _State(self._staff)
        self._index = {worker.name: i for i, worker in enumerate(self._staff)}
        self._available = [True] * len(self._staff)
        self._open: dict[str, tuple[int, int]] = {}  # task id -> (worker index, effort)
        self._used_ids: set[str] = set()

    def assign(self, task: Task) -> str | None:
        """Give the task to a worker and return the name, or None when nobody can take it.

        An id that was assigned before raises ValueError. An unassigned task may be retried.
        """
        _check_tasks([task])
        if task.task_id in self._used_ids:
            raise ValueError(f"task id was already assigned: {task.task_id!r}")
        candidates = (i for i, free in enumerate(self._available) if free)
        chosen = self._state.best_of(candidates, task)
        if chosen is None:
            return None
        self._state.give(chosen, task)
        self._open[task.task_id] = (chosen, task.effort)
        self._used_ids.add(task.task_id)
        return self._staff[chosen].name

    def complete(self, task_id: str) -> None:
        """Finish an open task and lower the load of its worker by the effort.

        An id that is not open raises ValueError. The account history stays.
        """
        if task_id not in self._open:
            raise ValueError(f"task is not open: {task_id!r}")
        worker, effort = self._open.pop(task_id)
        self._state.loads[worker] -= effort
        self._state.counts[worker] -= 1

    def set_available(self, name: str, available: bool) -> None:
        """Turn new tasks on or off for one worker. Open tasks stay with the worker.

        An unknown name raises ValueError.
        """
        if name not in self._index:
            raise ValueError(f"unknown worker: {name!r}")
        self._available[self._index[name]] = bool(available)


# ----- private helpers -----


class _State:
    """Loads, task counts and account history for a fixed list of workers."""

    def __init__(self, staff: Sequence[Worker]) -> None:
        self.staff = staff
        self.loads = [0] * len(staff)
        self.counts = [0] * len(staff)
        self.handlers: dict[str, set[int]] = {}  # account -> workers who handled it

    def has_room(self, i: int) -> bool:
        limit = self.staff[i].max_tasks
        return limit is None or self.counts[i] < limit

    def give(self, i: int, task: Task) -> None:
        self.loads[i] += task.effort
        self.counts[i] += 1
        if task.account:
            self.handlers.setdefault(task.account, set()).add(i)

    def best_of(self, candidates: Iterable[int], task: Task) -> int | None:
        """Full scan with all four rules: earlier handler, then load, then input order."""
        known = self.handlers.get(task.account, set()) if task.account else set()
        able = (
            i for i in candidates if task.skills <= self.staff[i].skills and self.has_room(i)
        )
        return min(able, key=lambda i: (i not in known, self.loads[i], i), default=None)


def _assign_batch(
    workers: Sequence[Worker],
    tasks: Sequence[Task],
    *,
    use_skills: bool = False,
    use_affinity: bool = False,
    use_limits: bool = False,
    max_gap: int | None = None,
) -> list[str | None]:
    """Shared engine for tasks that never finish, so loads and counts only grow."""
    staff = _check_workers(workers)
    _check_tasks(tasks)
    state = _State(staff)
    # One heap of (load, index) per distinct set of needed skills. A stored load may be
    # out of date, but it is never above the real load, because loads only grow.
    heaps: dict[frozenset[str], list[tuple[int, int]]] = {}

    def can_take(i: int) -> bool:
        return not use_limits or state.has_room(i)

    def lightest(heap: list[tuple[int, int]]) -> int | None:
        while heap:
            load, i = heap[0]
            if not can_take(i):
                heapq.heappop(heap)  # a full worker stays full, so drop the entry for good
            elif load != state.loads[i]:
                heapq.heapreplace(heap, (state.loads[i], i))  # refresh an old entry
            else:
                return i
        return None

    answer: list[str | None] = []
    for task in tasks:
        needed = frozenset(task.skills) if use_skills else frozenset()
        if needed not in heaps:
            group = [(state.loads[i], i) for i, w in enumerate(staff) if needed <= w.skills]
            heapq.heapify(group)
            heaps[needed] = group
        chosen = lightest(heaps[needed])
        if chosen is None:
            answer.append(None)
            continue
        if use_affinity and task.account:
            group = state.handlers.get(task.account, set())
            # A full worker stays full, so each one leaves the group only once.
            group.difference_update([i for i in group if not can_take(i)])
            ceiling = None if max_gap is None else state.loads[chosen] + max_gap
            known = [
                i
                for i in group
                if needed <= staff[i].skills
                and (ceiling is None or state.loads[i] <= ceiling)
            ]
            if known:
                chosen = min(known, key=lambda i: (state.loads[i], i))
        state.give(chosen, task)
        answer.append(staff[chosen].name)
    return answer


def _check_int(value: object, minimum: int, label: str) -> None:
    # bool is a subclass of int, so it needs its own test.
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{label} must be a whole number of at least {minimum}: {value!r}")


def _check_skills(skills: object) -> None:
    # A plain string would silently become a set of single letters.
    if not isinstance(skills, (set, frozenset)):
        raise ValueError(f"skills must be a set of names: {skills!r}")


def _check_workers(workers: Sequence[Worker]) -> list[Worker]:
    seen: set[str] = set()
    for worker in workers:
        if not worker.name or worker.name in seen:
            raise ValueError(f"worker name is empty or repeated: {worker.name!r}")
        seen.add(worker.name)
        _check_skills(worker.skills)
        if worker.max_tasks is not None:
            _check_int(worker.max_tasks, 0, "max_tasks")
        if worker.shift is not None:
            start, end = worker.shift
            _check_int(start, 0, "shift start")
            _check_int(end, start, "shift end")
    return list(workers)


def _check_tasks(tasks: Sequence[Task]) -> None:
    seen: set[str] = set()
    for task in tasks:
        if not task.task_id or task.task_id in seen:
            raise ValueError(f"task id is empty or repeated: {task.task_id!r}")
        seen.add(task.task_id)
        _check_skills(task.skills)
        _check_int(task.effort, 1, "effort")
        _check_int(task.minute, 0, "minute")
