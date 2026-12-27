"""c014: Order tasks so that prerequisites come first."""

from collections import deque
from collections.abc import Mapping
from typing import Optional

TaskMap = Mapping[str, list[str]]


class UnfinishableTasksError(ValueError):
    """Raised when no order of the tasks can satisfy every prerequisite."""


def solution(tasks: TaskMap) -> list[str]:
    """Return an order of all tasks with each prerequisite before its dependent.

    ``tasks`` maps a task name to the names it depends on. The result holds
    every distinct name from the keys and from the lists exactly once. Any
    valid order is accepted. The input is left unchanged.

    Raises UnfinishableTasksError when no valid order exists.
    Raises ValueError when ``tasks`` is not a mapping, when a value is not a
    list or tuple, or when a name is not a string.
    """
    order, remaining = _peel(tasks)
    if len(order) < len(remaining):
        raise UnfinishableTasksError("some tasks wait for each other in a loop")
    return order


def can_complete_all(tasks: TaskMap) -> bool:
    """Return True when some order satisfies every prerequisite, else False.

    Invalid input raises ValueError, as in ``solution``.
    """
    order, remaining = _peel(tasks)
    return len(order) == len(remaining)


def solution_second_method(tasks: TaskMap) -> list[str]:
    """Follow the same contract as ``solution`` with a different method.

    The returned order may differ from the one that ``solution`` returns.
    """
    names = _validated_names(tasks)
    # A missing name is unvisited, False is on the current path, True is done.
    done: dict[str, bool] = {}
    order: list[str] = []
    for root in names:
        if root in done:
            continue
        done[root] = False
        # An explicit stack avoids Python's recursion limit on long chains.
        stack = [(root, iter(tasks.get(root, ())))]
        while stack:
            task, unread = stack[-1]
            for prerequisite in unread:
                if prerequisite not in done:
                    done[prerequisite] = False
                    stack.append(
                        (prerequisite, iter(tasks.get(prerequisite, ())))
                    )
                    break
                if not done[prerequisite]:
                    raise UnfinishableTasksError(
                        "some tasks wait for each other in a loop"
                    )
            else:
                # Every prerequisite is already in the order.
                done[task] = True
                order.append(task)
                stack.pop()
    return order


def find_blocking_loop(tasks: TaskMap) -> Optional[list[str]]:
    """Return one loop of tasks that wait for each other, or None.

    Each task in the returned list depends directly on the next one, and the
    last task depends directly on the first. No name repeats. A task that
    depends on itself gives a list with one name. Any loop is accepted.

    Invalid input raises ValueError, as in ``solution``.
    """
    order, remaining = _peel(tasks)
    if len(order) == len(remaining):
        return None
    # A stuck task has at least one stuck prerequisite, so this walk can only
    # stop by reaching a task that it has already visited.
    task = next(name for name, count in remaining.items() if count > 0)
    position: dict[str, int] = {}
    path: list[str] = []
    while task not in position:
        position[task] = len(path)
        path.append(task)
        task = next(p for p in tasks[task] if remaining[p] > 0)
    return path[position[task]:]


def _validated_names(tasks: TaskMap) -> list[str]:
    """Check the input and return its distinct names in first-seen order."""
    if not isinstance(tasks, Mapping):
        raise ValueError("tasks must be a mapping")
    names: dict[str, None] = {}
    for task, prerequisites in tasks.items():
        # A bare string would otherwise be read as a list of characters.
        if not isinstance(prerequisites, (list, tuple)):
            raise ValueError(f"prerequisites of {task!r} must be a list")
        for name in (task, *prerequisites):
            if not isinstance(name, str):
                raise ValueError(f"task name {name!r} must be a string")
            names[name] = None
    return list(names)


def _peel(tasks: TaskMap) -> tuple[list[str], dict[str, int]]:
    """Emit ready tasks until none is left (Kahn's algorithm).

    Return the emitted order and the number of unmet prerequisite entries per
    task. A task was emitted exactly when its number is 0.
    """
    names = _validated_names(tasks)
    remaining = {name: 0 for name in names}
    dependents: dict[str, list[str]] = {name: [] for name in names}
    for task, prerequisites in tasks.items():
        # A repeated entry is counted twice here and removed twice below.
        remaining[task] = len(prerequisites)
        for prerequisite in prerequisites:
            dependents[prerequisite].append(task)

    ready = deque(name for name in names if remaining[name] == 0)
    order: list[str] = []
    while ready:
        task = ready.popleft()
        order.append(task)
        for dependent in dependents[task]:
            remaining[dependent] -= 1
            if remaining[dependent] == 0:
                ready.append(dependent)
    return order, remaining
