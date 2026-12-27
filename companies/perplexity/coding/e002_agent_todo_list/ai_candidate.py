"""Dependency-aware ToDo list for AI agents.

Links are stored in both directions, and each task keeps a count of its
unfinished parents, so a status change only touches the tasks it affects.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from enum import Enum


class TaskStatus(Enum):
    """The five states of a task."""

    READY = "READY"
    IN_PROGRESS = "IN_PROGRESS"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"


STRICT_TRANSITIONS: dict[TaskStatus, frozenset[TaskStatus]] = {
    TaskStatus.READY: frozenset({TaskStatus.IN_PROGRESS, TaskStatus.FAILED}),
    TaskStatus.IN_PROGRESS: frozenset({TaskStatus.SUCCEEDED, TaskStatus.FAILED}),
    TaskStatus.BLOCKED: frozenset({TaskStatus.READY, TaskStatus.FAILED}),
    TaskStatus.SUCCEEDED: frozenset(),
    TaskStatus.FAILED: frozenset(),
}

RELAXED_TRANSITIONS: dict[TaskStatus, frozenset[TaskStatus]] = {
    **STRICT_TRANSITIONS,
    TaskStatus.READY: STRICT_TRANSITIONS[TaskStatus.READY]
    | {TaskStatus.SUCCEEDED},
}


@dataclass
class Task:
    """One job. Callers read it, and change its status through ToDoList."""

    task_id: str
    description: str
    status: TaskStatus = TaskStatus.READY
    dependencies: set[str] = field(default_factory=set)
    tags: set[str] = field(default_factory=set)
    priority: int = 0

    def __repr__(self) -> str:
        return f"Task({self.task_id}, {self.status.value})"


class ToDoList:
    """A shared task list whose statuses react to the statuses of parents.

    `transitions` optionally restricts what update_status may do. With
    `inherit_failure`, a task that gets a FAILED parent starts FAILED.
    """

    def __init__(
        self,
        transitions: Mapping[TaskStatus, Iterable[TaskStatus]] | None = None,
        inherit_failure: bool = False,
    ) -> None:
        self._transitions = (
            None
            if transitions is None
            else {old: frozenset(new) for old, new in transitions.items()}
        )
        self._inherit_failure = inherit_failure
        self._tasks: dict[str, Task] = {}
        self._children: dict[str, list[str]] = {}
        self._unfinished: dict[str, int] = {}

    def add_task(
        self,
        task_id: str,
        description: str,
        dependencies: Iterable[str] | None = None,
        tags: Iterable[str] | None = None,
        priority: int = 0,
    ) -> Task:
        """Create a task, link it to its parents and return it."""
        if not isinstance(task_id, str) or not task_id:
            raise ValueError("task_id must be a non-empty string")
        if task_id in self._tasks:
            raise ValueError(f"Task {task_id!r} already exists")
        parent_ids = _to_string_set(dependencies, "dependencies")
        for parent_id in parent_ids:
            if parent_id not in self._tasks:
                raise ValueError(f"Dependency {parent_id!r} does not exist")
        tag_set = _to_string_set(tags, "tags")
        if isinstance(priority, bool) or not isinstance(priority, int):
            raise ValueError("priority must be an int")

        task = Task(
            task_id,
            description,
            dependencies=parent_ids,
            tags=tag_set,
            priority=priority,
        )
        self._tasks[task_id] = task
        self._children[task_id] = []
        self._unfinished[task_id] = 0
        for parent_id in parent_ids:
            self._link(parent_id, task_id)
        task.status = self._initial_status(task)
        return task

    def get_task(self, task_id: str) -> Task:
        """Return the task with this ID, or raise ValueError."""
        if task_id not in self._tasks:
            raise ValueError(f"Task {task_id!r} does not exist")
        return self._tasks[task_id]

    def update_status(self, task_id: str, new_status: TaskStatus) -> None:
        """Set a task's status and propagate the effect to other tasks."""
        task = self.get_task(task_id)
        if not isinstance(new_status, TaskStatus):
            raise ValueError("new_status must be a TaskStatus")
        if self._transitions is not None:
            allowed = self._transitions.get(task.status, frozenset())
            if new_status not in allowed:
                raise ValueError(
                    f"Invalid transition from {task.status.value} "
                    f"to {new_status.value}"
                )
        self._change_status(task, new_status)
        if new_status is TaskStatus.SUCCEEDED:
            self._unblock_children(task_id)
        elif new_status is TaskStatus.FAILED:
            self._cascade_failure(task_id)

    def get_tasks_by_status(self, status: TaskStatus) -> list[Task]:
        """Return the tasks in one state."""
        return [task for task in self._tasks.values() if task.status is status]

    def get_ready_tasks(self) -> list[Task]:
        """Return the READY tasks."""
        return self.get_tasks_by_status(TaskStatus.READY)

    def get_blocked_tasks(self) -> list[Task]:
        """Return the BLOCKED tasks."""
        return self.get_tasks_by_status(TaskStatus.BLOCKED)

    def get_task_dependencies_info(self, task_id: str) -> dict[str, object]:
        """Return a debug view of one task and its direct neighbours."""
        task = self.get_task(task_id)
        parent_ids = sorted(task.dependencies)
        return {
            "task_id": task_id,
            "status": task.status,
            "dependencies": parent_ids,
            "dependency_statuses": {
                parent_id: self._tasks[parent_id].status.value
                for parent_id in parent_ids
            },
            "dependents": sorted(self._children[task_id]),
        }

    def get_tasks_by_tag(self, tag: str) -> list[Task]:
        """Return the tasks that carry this tag."""
        return [task for task in self._tasks.values() if tag in task.tags]

    def get_ready_tasks_sorted_by_priority(self) -> list[Task]:
        """Return the READY tasks, most important first."""
        return sorted(
            self.get_ready_tasks(),
            key=lambda task: (-task.priority, task.task_id),
        )

    def get_topological_order(self) -> list[str]:
        """Return all task IDs, with each parent before its children."""
        return execution_order(
            {task_id: task.dependencies for task_id, task in self._tasks.items()}
        )

    def add_dependency(self, task_id: str, parent_id: str) -> None:
        """Add a parent to a task that has not started yet."""
        task = self.get_task(task_id)
        self.get_task(parent_id)
        if parent_id in task.dependencies:
            return
        if task.status not in (TaskStatus.READY, TaskStatus.BLOCKED):
            raise ValueError(f"Task {task_id!r} has already started or ended")
        if self._is_ancestor_or_self(task_id, parent_id):
            raise ValueError("Circular dependency detected")
        task.dependencies.add(parent_id)
        self._link(parent_id, task_id)
        task.status = self._initial_status(task)
        if task.status is TaskStatus.FAILED:
            self._cascade_failure(task_id)

    def _link(self, parent_id: str, child_id: str) -> None:
        self._children[parent_id].append(child_id)
        if self._tasks[parent_id].status is not TaskStatus.SUCCEEDED:
            self._unfinished[child_id] += 1

    def _initial_status(self, task: Task) -> TaskStatus:
        """Return the status of a task that has not started, from its parents."""
        if self._unfinished[task.task_id] == 0:
            return TaskStatus.READY
        if self._inherit_failure and any(
            self._tasks[parent_id].status is TaskStatus.FAILED
            for parent_id in task.dependencies
        ):
            return TaskStatus.FAILED
        return TaskStatus.BLOCKED

    def _change_status(self, task: Task, new_status: TaskStatus) -> None:
        """Write a status and update the counters of the children."""
        old_status = task.status
        task.status = new_status
        if new_status is TaskStatus.SUCCEEDED:
            for child_id in self._children[task.task_id]:
                self._unfinished[child_id] -= 1
        elif old_status is TaskStatus.SUCCEEDED:
            for child_id in self._children[task.task_id]:
                self._unfinished[child_id] += 1

    def _unblock_children(self, task_id: str) -> None:
        for child_id in self._children[task_id]:
            child = self._tasks[child_id]
            if child.status is TaskStatus.BLOCKED and self._unfinished[child_id] == 0:
                child.status = TaskStatus.READY

    def _cascade_failure(self, task_id: str) -> None:
        """Mark everything below a task as FAILED, without recursion."""
        stack = [task_id]
        while stack:
            for child_id in self._children[stack.pop()]:
                child = self._tasks[child_id]
                if child.status is not TaskStatus.FAILED:
                    self._change_status(child, TaskStatus.FAILED)
                    stack.append(child_id)

    def _is_ancestor_or_self(self, candidate_id: str, task_id: str) -> bool:
        """Return whether candidate_id is task_id or lies above it."""
        seen = {task_id}
        stack = [task_id]
        while stack:
            current = stack.pop()
            if current == candidate_id:
                return True
            for parent_id in self._tasks[current].dependencies:
                if parent_id not in seen:
                    seen.add(parent_id)
                    stack.append(parent_id)
        return False


def execution_order(dependencies: Mapping[str, Iterable[str]]) -> list[str]:
    """Order a mapping from task ID to parent IDs with Kahn's algorithm."""
    in_degree: dict[str, int] = {}
    children: dict[str, list[str]] = {task_id: [] for task_id in dependencies}
    for task_id, parents in dependencies.items():
        parent_ids = _to_string_set(parents, "dependencies")
        in_degree[task_id] = len(parent_ids)
        for parent_id in parent_ids:
            if parent_id not in children:
                raise ValueError(f"Dependency {parent_id!r} does not exist")
            children[parent_id].append(task_id)

    queue = deque(task_id for task_id, degree in in_degree.items() if degree == 0)
    order: list[str] = []
    while queue:
        current = queue.popleft()
        order.append(current)
        for child_id in children[current]:
            in_degree[child_id] -= 1
            if in_degree[child_id] == 0:
                queue.append(child_id)

    if len(order) != len(in_degree):
        raise ValueError("Circular dependency detected")
    return order


def _to_string_set(values: Iterable[str] | None, name: str) -> set[str]:
    """Copy an optional collection of strings into a new set."""
    if values is None:
        return set()
    if isinstance(values, (str, bytes)):
        raise ValueError(f"{name} must be a collection of strings")
    try:
        items = list(values)
    except TypeError:
        raise ValueError(f"{name} must be a collection of strings") from None
    if not all(isinstance(value, str) for value in items):
        raise ValueError(f"{name} must contain only strings")
    return set(items)
