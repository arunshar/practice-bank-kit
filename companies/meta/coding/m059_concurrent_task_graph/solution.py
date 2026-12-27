"""Run dependent tasks concurrently: the base problem and three variants."""

from __future__ import annotations

import heapq
import math
from collections import deque
from collections.abc import Callable, Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor
from queue import SimpleQueue
from typing import Any, NamedTuple

# An action receives {prerequisite name: its result} and returns its own result.
Action = Callable[[dict[str, Any]], Any]


class CycleError(ValueError):
    """The prerequisites contain a cycle.

    ``cycle`` is a list of distinct task names. Each task lists the next one as
    a prerequisite, and the last task lists the first one.
    """

    def __init__(self, cycle: list[str]) -> None:
        super().__init__(f"cycle in prerequisites: {cycle}")
        self.cycle = cycle


class TaskFailedError(RuntimeError):
    """An action raised an exception.

    ``task`` is the failed task, ``completed`` maps every task that succeeded to
    its result, and ``__cause__`` is the exception that the action raised.
    """

    def __init__(self, task: str, completed: dict[str, Any]) -> None:
        super().__init__(f"task {task!r} failed")
        self.task = task
        self.completed = completed


class RunReport(NamedTuple):
    """The outcome of every task, with each field in the input order of tasks."""

    results: dict[str, Any]  # tasks that succeeded
    errors: dict[str, BaseException]  # tasks that failed, with the last exception
    skipped: tuple[str, ...]  # tasks that never started


class _Graph(NamedTuple):
    names: list[str]
    prerequisites: dict[str, list[str]]  # without duplicates
    dependents: dict[str, list[str]]
    order: list[str]  # every prerequisite comes before its dependents


def _positive_int(value: int, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{label} must be a positive integer")


def _is_finite_number(value: object) -> bool:
    if isinstance(value, bool):
        return False
    return isinstance(value, int) or (isinstance(value, float) and math.isfinite(value))


def _build_graph(
    names: Iterable[str], dependencies: Mapping[str, Iterable[str]]
) -> _Graph:
    """Copy and check the input. Raise before any task has started."""
    name_list = list(names)
    if any(not isinstance(name, str) for name in name_list):
        raise ValueError("task names must be strings")
    known = set(name_list)
    if len(known) != len(name_list):
        raise ValueError("task names must be distinct")

    prerequisites: dict[str, list[str]] = {name: [] for name in name_list}
    dependents: dict[str, list[str]] = {name: [] for name in name_list}
    for task, listed in dependencies.items():
        if task not in known:
            raise ValueError(f"unknown task {task!r}")
        # A bare string would silently be read as one name per character.
        if isinstance(listed, str) or not isinstance(listed, Iterable):
            raise ValueError(f"prerequisites of {task!r} must be a collection")
        entries = list(listed)
        # Check the type first, because an unhashable entry breaks the lookup.
        if any(not isinstance(entry, str) for entry in entries):
            raise ValueError(f"prerequisites of {task!r} must be strings")
        # Keep one copy of a repeated prerequisite, in the listed order.
        unique = list(dict.fromkeys(entries))
        for prerequisite in unique:
            if prerequisite not in known:
                raise ValueError(f"unknown prerequisite {prerequisite!r}")
            dependents[prerequisite].append(task)
        prerequisites[task] = unique

    waiting = {name: len(prerequisites[name]) for name in name_list}
    ready = deque(name for name in name_list if waiting[name] == 0)
    order: list[str] = []
    while ready:
        task = ready.popleft()
        order.append(task)
        for dependent in dependents[task]:
            waiting[dependent] -= 1
            if waiting[dependent] == 0:
                ready.append(dependent)
    if len(order) < len(name_list):
        raise CycleError(_find_cycle(name_list, prerequisites, set(order)))
    return _Graph(name_list, prerequisites, dependents, order)


def _find_cycle(
    names: list[str], prerequisites: dict[str, list[str]], ordered: set[str]
) -> list[str]:
    """Walk backward from a stuck task until a task repeats.

    Every stuck task has at least one stuck prerequisite, so the walk cannot
    end before it repeats a task.
    """
    task = next(name for name in names if name not in ordered)
    position: dict[str, int] = {}
    path: list[str] = []
    while task not in position:
        position[task] = len(path)
        path.append(task)
        task = next(p for p in prerequisites[task] if p not in ordered)
    return path[position[task]:]


def _execute(
    tasks: Mapping[str, Action],
    dependencies: Mapping[str, Iterable[str]],
    max_workers: int,
    priorities: Mapping[str, float] | None,
    max_attempts: int,
    stop_on_failure: bool,
) -> tuple[dict[str, Any], dict[str, BaseException], list[str]]:
    """Return results and errors in completion order, plus the input order."""
    _positive_int(max_workers, "max_workers")
    _positive_int(max_attempts, "max_attempts")
    actions = dict(tasks)
    graph = _build_graph(actions, dependencies)
    for name, action in actions.items():
        if not callable(action):
            raise ValueError(f"action of {name!r} is not callable")
    priority = dict(priorities or {})
    for name, value in priority.items():
        if name not in actions:
            raise ValueError(f"priority for unknown task {name!r}")
        if not _is_finite_number(value):
            raise ValueError(f"priority of {name!r} must be a finite number")

    results: dict[str, Any] = {}
    errors: dict[str, BaseException] = {}
    if not actions:
        return results, errors, graph.names

    # Only this coordinating thread touches the counts, the heap and the
    # result maps. Workers report through one thread-safe queue, so the graph
    # state needs no lock.
    finished: SimpleQueue[tuple[str, Any, BaseException | None]] = SimpleQueue()

    def work(name: str, inputs: dict[str, Any]) -> None:
        for attempt in range(1, max_attempts + 1):
            try:
                value = actions[name](inputs.copy())
            except Exception as error:
                if attempt == max_attempts:
                    finished.put((name, None, error))
            except BaseException as error:
                # Even SystemExit must be reported. Otherwise the coordinator
                # would wait forever for this task.
                finished.put((name, None, error))
                return
            else:
                finished.put((name, value, None))
                return

    index = {name: i for i, name in enumerate(graph.names)}
    waiting = {name: len(graph.prerequisites[name]) for name in graph.names}
    ready: list[tuple[float, int, str]] = []

    def make_ready(name: str) -> None:
        heapq.heappush(ready, (-priority.get(name, 0), index[name], name))

    for name in graph.names:
        if waiting[name] == 0:
            make_ready(name)

    limit = min(max_workers, len(actions))
    running = 0
    with ThreadPoolExecutor(max_workers=limit) as pool:
        while True:
            # Submit no more than the free workers can start now. A longer
            # queue inside the pool would ignore later, more urgent tasks.
            while ready and running < limit and not (stop_on_failure and errors):
                name = heapq.heappop(ready)[2]
                inputs = {p: results[p] for p in graph.prerequisites[name]}
                pool.submit(work, name, inputs)
                running += 1
            if running == 0:
                break
            name, value, error = finished.get()
            running -= 1
            if error is not None:
                errors[name] = error  # its dependents can never become ready
                continue
            results[name] = value
            for dependent in graph.dependents[name]:
                waiting[dependent] -= 1
                if waiting[dependent] == 0:
                    make_ready(dependent)
    return results, errors, graph.names


def run_tasks(
    tasks: Mapping[str, Action],
    dependencies: Mapping[str, Iterable[str]],
    max_workers: int = 4,
    priorities: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """Run every task once and return {task: result} in the order of ``tasks``.

    ``dependencies`` maps a task to its prerequisites. A task starts only after
    all of its prerequisites have succeeded, and its action receives their
    results. At most ``max_workers`` actions run at once, and a worker never
    stays idle while a task is ready. Among ready tasks, a larger priority
    starts first (the default is 0), and the order of ``tasks`` breaks ties.

    Raise ValueError for malformed input and CycleError for a cycle, both before
    any action runs. After a failure, start nothing new, let the running actions
    end, and raise TaskFailedError for the first failure.
    """
    results, errors, names = _execute(
        tasks, dependencies, max_workers, priorities, 1, True
    )
    completed = {name: results[name] for name in names if name in results}
    if errors:
        task, error = next(iter(errors.items()))
        raise TaskFailedError(task, completed) from error
    return completed


def run_tasks_report(
    tasks: Mapping[str, Action],
    dependencies: Mapping[str, Iterable[str]],
    max_workers: int = 4,
    max_attempts: int = 1,
) -> RunReport:
    """Run all tasks that can run, even after failures, and return a RunReport.

    An action that raises an Exception is called again until it succeeds or has
    been called ``max_attempts`` times. Other BaseException types are not
    retried. A task is skipped when any direct or indirect prerequisite failed.
    Raise ValueError and CycleError as ``run_tasks`` does.
    """
    results, errors, names = _execute(
        tasks, dependencies, max_workers, None, max_attempts, False
    )
    return RunReport(
        {name: results[name] for name in names if name in results},
        {name: errors[name] for name in names if name in errors},
        tuple(n for n in names if n not in results and n not in errors),
    )


def parallel_waves(
    names: Iterable[str], dependencies: Mapping[str, Iterable[str]]
) -> list[list[str]]:
    """Group the tasks into the smallest number of waves.

    All prerequisites of a task are in earlier waves, and each task is in the
    earliest wave that allows this. Names keep their input order within a wave.
    Raise ValueError or CycleError for bad input.
    """
    graph = _build_graph(names, dependencies)
    wave: dict[str, int] = {}
    for name in graph.order:
        wave[name] = 1 + max((wave[p] for p in graph.prerequisites[name]), default=-1)
    waves: list[list[str]] = [[] for _ in range(1 + max(wave.values(), default=-1))]
    for name in graph.names:
        waves[wave[name]].append(name)
    return waves


def remaining_work(
    durations: Mapping[str, float], dependencies: Mapping[str, Iterable[str]]
) -> dict[str, float]:
    """Return, per task, the largest total duration of a chain that starts there.

    A chain moves from a task to a task that depends on it, and the total
    includes the first task. Keys keep the order of ``durations``. Raise
    ValueError for a duration that is negative or not a finite number, and
    CycleError for a cycle.
    """
    graph = _build_graph(durations, dependencies)
    for name, duration in durations.items():
        if not _is_finite_number(duration) or duration < 0:
            raise ValueError(f"duration of {name!r} must be finite and >= 0")
    longest: dict[str, float] = {}
    for name in reversed(graph.order):
        longest[name] = durations[name] + max(
            (longest[d] for d in graph.dependents[name]), default=0
        )
    return {name: longest[name] for name in graph.names}
