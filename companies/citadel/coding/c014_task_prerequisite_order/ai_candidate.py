"""Order tasks so that every prerequisite comes before the tasks that need it.

``solution`` uses Kahn's algorithm and ``solution_second_method`` uses
depth-first search. Both take O(V + E) time and space, where V is the number of
distinct names and E is the number of prerequisite entries.
"""

from collections import deque
from collections.abc import Mapping
from typing import Optional

TaskMap = Mapping[str, list[str]]


class UnfinishableTasksError(ValueError):
    """Raised when no order of the tasks can satisfy every prerequisite."""


def solution(tasks: TaskMap) -> list[str]:
    """Return every task once, with each prerequisite before its dependents.

    Names that appear only inside a prerequisite list are tasks too. The input
    is not modified.

    Raises UnfinishableTasksError when no valid order exists, and ValueError
    when the input is malformed.
    """
    order, unmet = _run_kahn(tasks)
    if len(order) != len(unmet):
        raise UnfinishableTasksError("the tasks contain a circular dependency")
    return order


def can_complete_all(tasks: TaskMap) -> bool:
    """Return True when every task can be completed in some order."""
    order, unmet = _run_kahn(tasks)
    return len(order) == len(unmet)


def solution_second_method(tasks: TaskMap) -> list[str]:
    """Solve the same problem as ``solution`` with a depth-first search.

    A task is appended to the order after all of its prerequisites, so the
    post-order of the search is already a valid answer.
    """
    names = _collect_names(tasks)
    in_progress: set[str] = set()
    finished: set[str] = set()
    order: list[str] = []

    def visit(task: str) -> None:
        if task in finished:
            return
        if task in in_progress:
            raise UnfinishableTasksError("the tasks contain a circular dependency")
        in_progress.add(task)
        for prerequisite in tasks.get(task, ()):
            visit(prerequisite)
        in_progress.remove(task)
        finished.add(task)
        order.append(task)

    for name in names:
        visit(name)
    return order


def find_blocking_loop(tasks: TaskMap) -> Optional[list[str]]:
    """Return one group of tasks that wait for each other, or None.

    Each task in the result depends directly on the next one, and the last task
    depends directly on the first.
    """
    _, unmet = _run_kahn(tasks)
    current = next((name for name, count in unmet.items() if count > 0), None)
    if not current:
        return None

    # Every blocked task has a blocked prerequisite, so following them must
    # eventually return to a task that is already on the path.
    seen_at: dict[str, int] = {}
    path: list[str] = []
    while current not in seen_at:
        seen_at[current] = len(path)
        path.append(current)
        current = next(p for p in tasks[current] if unmet[p] > 0)
    return path[seen_at[current]:]


def _collect_names(tasks: TaskMap) -> list[str]:
    """Validate the input and return the distinct names in first-seen order."""
    if not isinstance(tasks, Mapping):
        raise ValueError("tasks must be a mapping")
    names: dict[str, None] = {}
    for task, prerequisites in tasks.items():
        if not isinstance(prerequisites, (list, tuple)):
            raise ValueError(f"prerequisites of {task!r} must be a list or tuple")
        for name in (task, *prerequisites):
            if not isinstance(name, str):
                raise ValueError(f"task name {name!r} must be a string")
            names[name] = None
    return list(names)


def _run_kahn(tasks: TaskMap) -> tuple[list[str], dict[str, int]]:
    """Release tasks as their prerequisites finish.

    Return the release order and the number of unmet prerequisites per task.
    """
    names = _collect_names(tasks)
    unmet = {name: 0 for name in names}
    dependents: dict[str, list[str]] = {name: [] for name in names}
    for task, prerequisites in tasks.items():
        unmet[task] = len(set(prerequisites))
        for prerequisite in prerequisites:
            dependents[prerequisite].append(task)

    ready = deque(name for name in names if unmet[name] == 0)
    order: list[str] = []
    while ready:
        task = ready.popleft()
        order.append(task)
        for dependent in dependents[task]:
            unmet[dependent] -= 1
            if unmet[dependent] == 0:
                ready.append(dependent)
    return order, unmet
