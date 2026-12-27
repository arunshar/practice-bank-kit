"""ToDo list for AI agents: tasks with statuses, parents, tags and priorities."""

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


# The reported strict table: current status -> statuses that a caller may set.
STRICT_TRANSITIONS: dict[TaskStatus, frozenset[TaskStatus]] = {
    TaskStatus.READY: frozenset({TaskStatus.IN_PROGRESS, TaskStatus.FAILED}),
    TaskStatus.IN_PROGRESS: frozenset({TaskStatus.SUCCEEDED, TaskStatus.FAILED}),
    TaskStatus.BLOCKED: frozenset({TaskStatus.READY, TaskStatus.FAILED}),
    TaskStatus.SUCCEEDED: frozenset(),
    TaskStatus.FAILED: frozenset(),
}

# The strict table plus READY -> SUCCEEDED, which the Part 2 example needs.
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
    """A set of tasks whose statuses react to the statuses of their parents.

    `transitions` maps a current status to the statuses that update_status
    may set. None allows every change. When `inherit_failure` is True, a task
    that gets a FAILED parent becomes FAILED at once. When it is False, that
    task is BLOCKED.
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
        # Reverse edges: parent ID -> child IDs. Every task has an entry, so
        # a task without children needs no special case.
        self._children: dict[str, list[str]] = {}
        # Number of parents of each task that are not SUCCEEDED right now.
        self._pending: dict[str, int] = {}

    # ---------------------------------------------------------------- Part 1

    def add_task(
        self,
        task_id: str,
        description: str,
        dependencies: Iterable[str] | None = None,
        tags: Iterable[str] | None = None,
        priority: int = 0,
    ) -> Task:
        """Create a task and return it.

        It starts READY when every parent has SUCCEEDED or there are no
        parents. Otherwise it starts BLOCKED (see `inherit_failure` for a
        FAILED parent). Raise ValueError for an empty or repeated ID, an
        unknown parent, a bare string in place of a collection, or a priority
        that is not an int. A failed call changes nothing.
        """
        # Validate everything first, so an error leaves no half-added task.
        if not isinstance(task_id, str) or not task_id:
            raise ValueError("task_id must be a non-empty string")
        if task_id in self._tasks:
            raise ValueError(f"Task {task_id!r} already exists")
        parent_ids = _id_set(dependencies, "dependencies")
        for parent_id in parent_ids:
            if parent_id not in self._tasks:
                raise ValueError(f"Dependency {parent_id!r} does not exist")
        tag_set = _id_set(tags, "tags")
        if isinstance(priority, bool) or not isinstance(priority, int):
            raise ValueError("priority must be an int")

        task = Task(
            task_id, description, dependencies=parent_ids, tags=tag_set,
            priority=priority,
        )
        self._tasks[task_id] = task
        self._children[task_id] = []
        self._pending[task_id] = 0
        for parent_id in parent_ids:
            self._link(parent_id, task_id)
        task.status = self._status_from_parents(task)
        return task

    def get_task(self, task_id: str) -> Task:
        """Return the task with this ID. Raise ValueError when it is unknown."""
        if task_id not in self._tasks:
            raise ValueError(f"Task {task_id!r} does not exist")
        return self._tasks[task_id]

    def update_status(self, task_id: str, new_status: TaskStatus) -> None:
        """Set the status of a task and apply the effect on other tasks.

        SUCCEEDED turns each BLOCKED child READY when all of that child's
        parents have now SUCCEEDED. FAILED makes every descendant FAILED.
        Raise ValueError for an unknown ID, a value that is not a TaskStatus,
        or a change that the transition table does not allow.
        """
        task = self.get_task(task_id)
        if not isinstance(new_status, TaskStatus):
            raise ValueError("new_status must be a TaskStatus")
        if self._transitions is not None and new_status not in (
            self._transitions.get(task.status, frozenset())
        ):
            raise ValueError(
                f"Invalid transition from {task.status.value} "
                f"to {new_status.value}"
            )
        self._set_status(task, new_status)
        if new_status is TaskStatus.SUCCEEDED:
            self._unblock_children(task_id)
        elif new_status is TaskStatus.FAILED:
            self._fail_descendants(task_id)

    # ---------------------------------------------------------------- Part 3

    def get_tasks_by_status(self, status: TaskStatus) -> list[Task]:
        """Return the tasks with this status, in the order they were added."""
        return [task for task in self._tasks.values() if task.status is status]

    def get_ready_tasks(self) -> list[Task]:
        """Return the READY tasks, in the order they were added."""
        return self.get_tasks_by_status(TaskStatus.READY)

    def get_blocked_tasks(self) -> list[Task]:
        """Return the BLOCKED tasks, in the order they were added."""
        return self.get_tasks_by_status(TaskStatus.BLOCKED)

    def get_task_dependencies_info(self, task_id: str) -> dict[str, object]:
        """Return a debug view of one task.

        The keys are "task_id", "status" (a TaskStatus), "dependencies"
        (sorted parent IDs), "dependency_statuses" (parent ID to status text)
        and "dependents" (sorted child IDs). Raise ValueError for an unknown
        ID.
        """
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

    # ---------------------------------------------------------------- Part 4

    def get_tasks_by_tag(self, tag: str) -> list[Task]:
        """Return the tasks that carry this tag, in the order they were added."""
        return [task for task in self._tasks.values() if tag in task.tags]

    def get_ready_tasks_sorted_by_priority(self) -> list[Task]:
        """Return the READY tasks, highest priority first.

        Tasks with equal priority keep the order in which they were added.
        """
        return sorted(self.get_ready_tasks(), key=lambda task: -task.priority)

    def get_topological_order(self) -> list[str]:
        """Return all task IDs, with each parent before its children."""
        return execution_order(
            {task_id: task.dependencies for task_id, task in self._tasks.items()}
        )

    # ----------------------------------------------- Follow-up: late parents

    def add_dependency(self, task_id: str, parent_id: str) -> None:
        """Make an existing task depend on one more existing task.

        The task's status is then set by the same rule as in add_task. A
        parent that is already present changes nothing. Raise ValueError when
        either ID is unknown, when the task is neither READY nor BLOCKED, or
        when the new link would close a cycle. A failed call changes nothing.
        """
        task = self.get_task(task_id)
        self.get_task(parent_id)
        if parent_id in task.dependencies:
            return
        if task.status not in (TaskStatus.READY, TaskStatus.BLOCKED):
            raise ValueError(f"Task {task_id!r} has already started or ended")
        # The link parent -> task closes a cycle exactly when the parent can
        # already be reached from the task.
        if parent_id == task_id or parent_id in self._descendants(task_id):
            raise ValueError("Circular dependency detected")
        task.dependencies.add(parent_id)
        self._link(parent_id, task_id)
        task.status = self._status_from_parents(task)
        if task.status is TaskStatus.FAILED:
            self._fail_descendants(task_id)

    # --------------------------------------------------------------- Helpers

    def _link(self, parent_id: str, child_id: str) -> None:
        """Record a new edge and count the parent if it has not succeeded."""
        self._children[parent_id].append(child_id)
        if self._tasks[parent_id].status is not TaskStatus.SUCCEEDED:
            self._pending[child_id] += 1

    def _status_from_parents(self, task: Task) -> TaskStatus:
        """Return the status of a task that has not started yet."""
        if self._pending[task.task_id] == 0:
            return TaskStatus.READY
        if self._inherit_failure and any(
            self._tasks[parent_id].status is TaskStatus.FAILED
            for parent_id in task.dependencies
        ):
            return TaskStatus.FAILED
        return TaskStatus.BLOCKED

    def _set_status(self, task: Task, new_status: TaskStatus) -> None:
        """Change one status and keep the children's pending counts exact."""
        was_done = task.status is TaskStatus.SUCCEEDED
        is_done = new_status is TaskStatus.SUCCEEDED
        task.status = new_status
        if was_done != is_done:
            change = -1 if is_done else 1
            for child_id in self._children[task.task_id]:
                self._pending[child_id] += change

    def _unblock_children(self, task_id: str) -> None:
        for child_id in self._children[task_id]:
            child = self._tasks[child_id]
            if child.status is TaskStatus.BLOCKED and self._pending[child_id] == 0:
                self._set_status(child, TaskStatus.READY)

    def _fail_descendants(self, task_id: str) -> None:
        for descendant_id in self._descendants(task_id):
            self._set_status(self._tasks[descendant_id], TaskStatus.FAILED)

    def _descendants(self, task_id: str) -> set[str]:
        """Return all tasks below this one. An explicit stack handles depth."""
        seen: set[str] = set()
        stack = [task_id]
        while stack:
            for child_id in self._children[stack.pop()]:
                if child_id not in seen:
                    seen.add(child_id)
                    stack.append(child_id)
        return seen


def execution_order(dependencies: Mapping[str, Iterable[str]]) -> list[str]:
    """Return every task ID once, with each parent before its children.

    `dependencies` maps each task ID to the IDs of its parents. Any valid
    order may be returned. Raise ValueError when a parent is not a key of the
    mapping, or when the parents form a cycle.
    """
    waiting: dict[str, int] = {}
    children: dict[str, list[str]] = {task_id: [] for task_id in dependencies}
    for task_id, parents in dependencies.items():
        unique_parents = _id_set(parents, "dependencies")
        waiting[task_id] = len(unique_parents)
        for parent_id in unique_parents:
            if parent_id not in children:
                raise ValueError(f"Dependency {parent_id!r} does not exist")
            children[parent_id].append(task_id)

    # Kahn's algorithm: emit a task once all of its parents have been emitted.
    queue = deque(task_id for task_id, count in waiting.items() if count == 0)
    order: list[str] = []
    while queue:
        current = queue.popleft()
        order.append(current)
        for child_id in children[current]:
            waiting[child_id] -= 1
            if waiting[child_id] == 0:
                queue.append(child_id)

    # A task on a cycle, or below one, never reaches a count of zero.
    if len(order) != len(waiting):
        raise ValueError("Circular dependency detected")
    return order


def _id_set(values: Iterable[str] | None, name: str) -> set[str]:
    """Copy names into a set. A bare string would split into characters."""
    if values is None:
        return set()
    if isinstance(values, (str, bytes)):
        raise ValueError(f"{name} must be a collection of strings")
    try:
        items = list(values)
    except TypeError:
        raise ValueError(f"{name} must be a collection of strings") from None
    # Check the types before hashing, because a nested list has no hash.
    if not all(isinstance(value, str) for value in items):
        raise ValueError(f"{name} must contain only strings")
    return set(items)
