"""Task manager.

Covers the list form (selection, execution order, scheduler) and the record form (TaskBoard).
Every operation validates its input and raises ValueError when something is wrong.
"""

from __future__ import annotations

import json
from bisect import bisect_left, insort
from dataclasses import dataclass, replace
from datetime import date
from typing import Iterable, Optional

NO_PARENT = -1    # parent id of a task that has no parent
NO_DUE_DATE = -1  # due date of a TaskRecord that has no due date


@dataclass(frozen=True)
class Task:
    """One task of the list form. The fields follow the argument order of the source example."""

    task_id: int
    description: str
    is_done: bool
    due_date: Optional[str]  # "YYYY-MM-DD", or None for no due date
    parent_id: int           # NO_PARENT when there is no parent
    assignee: str            # "" when nobody is assigned
    is_high_priority: bool
    created_at: int


@dataclass(frozen=True)
class TaskRecord:
    """One task of the record form, where dates are plain integers."""

    task_id: int
    description: str
    due_date: int            # NO_DUE_DATE when there is no due date
    is_priority_task: bool
    created_date: int
    assignee: str = ""       # "" when nobody is assigned
    is_done: bool = False
    parent_task_id: int = NO_PARENT


# ----- validation ------------------------------------------------------------


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _clean_description(text: object) -> str:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("description must be a non-blank string")
    text = text.strip()
    if len(text.splitlines()) != 1:
        raise ValueError("description must be a single line")
    return text


def _check_positive(name: str, value: object) -> None:
    if not _is_int(value) or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def _check_flag(name: str, value: object) -> None:
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be a boolean")


def _check_assignee(value: object) -> None:
    if not isinstance(value, str) or (value and not value.strip()):
        raise ValueError("assignee must be empty or a non-blank string")


def _check_due_date(value: object) -> None:
    if value is None:
        return
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError("due_date must be None or a YYYY-MM-DD date")


# ----- list form -------------------------------------------------------------


@dataclass(frozen=True)
class _TaskSet:
    """Validated tasks with the lookups that the list functions share."""

    tasks: list[Task]          # input order
    by_id: dict[int, Task]
    parents_first: list[Task]  # level by level from the roots


def _load(tasks: Iterable[Task]) -> _TaskSet:
    """Validate the tasks and build the shared lookups."""
    clean: list[Task] = []
    by_id: dict[int, Task] = {}
    for task in tasks:
        _check_positive("task_id", task.task_id)
        _check_positive("created_at", task.created_at)
        _check_flag("is_done", task.is_done)
        _check_flag("is_high_priority", task.is_high_priority)
        _check_assignee(task.assignee)
        _check_due_date(task.due_date)
        if task.task_id in by_id:
            raise ValueError(f"duplicate task id {task.task_id}")
        task = replace(task, description=_clean_description(task.description))
        by_id[task.task_id] = task
        clean.append(task)

    children: dict[int, list[Task]] = {}
    for task in clean:
        known = _is_int(task.parent_id) and (
            task.parent_id == NO_PARENT or task.parent_id in by_id
        )
        if not known:
            raise ValueError(f"task {task.task_id} has unknown parent {task.parent_id!r}")
        children.setdefault(task.parent_id, []).append(task)

    level = children.get(NO_PARENT, [])
    parents_first: list[Task] = []
    while level:
        parents_first.extend(level)
        level = [child for task in level for child in children.get(task.task_id, [])]
    if len(parents_first) != len(clean):
        raise ValueError("the parent ids form a cycle")
    return _TaskSet(clean, by_id, parents_first)


def _is_open(task: Task) -> bool:
    return not task.is_done and not task.assignee


def _dedupe(tasks: Iterable[Task]) -> list[Task]:
    """Keep the first task for each (description, due date) pair."""
    first: dict[tuple[str, Optional[str]], Task] = {}
    for task in tasks:
        first.setdefault((task.description, task.due_date), task)
    return list(first.values())


def _due_key(task: Task) -> tuple[bool, str]:
    """Sort dated tasks by date and put undated tasks last."""
    return (task.due_date is None, task.due_date or "")


def _sort_key(task: Task) -> tuple:
    """Due date, then high priority, then the oldest creation time."""
    return (*_due_key(task), not task.is_high_priority, task.created_at)


def _format(task: Task, by_id: dict[int, Task]) -> str:
    line = f"Task ID: {task.task_id}, Description: {task.description}"
    if task.parent_id != NO_PARENT:
        line += f", parent: {by_id[task.parent_id].description}"
    return line


def _select(task_set: _TaskSet, dedupe_first: bool) -> list[Task]:
    if dedupe_first:
        kept = [task for task in _dedupe(task_set.tasks) if _is_open(task)]
    else:
        kept = _dedupe(task for task in task_set.tasks if _is_open(task))
    return sorted(kept, key=_sort_key)


def select_tasks(tasks: Iterable[Task], dedupe_first: bool = True) -> list[Task]:
    """Return the open, unassigned tasks without duplicates, most urgent first."""
    return _select(_load(tasks), dedupe_first)


def task_lines(tasks: Iterable[Task], dedupe_first: bool = True) -> list[str]:
    """Return one formatted line for each selected task."""
    task_set = _load(tasks)
    return [_format(task, task_set.by_id) for task in _select(task_set, dedupe_first)]


def print_tasks(tasks: Iterable[Task]) -> None:
    """Print the selected tasks."""
    for line in task_lines(tasks):
        print(line)


def _drop_orphans(kept: set[int], task_set: _TaskSet) -> set[int]:
    """Remove every id whose chain of ancestors is not fully kept."""
    live: set[int] = set()
    for task in task_set.tasks:
        if task.task_id in kept and (task.parent_id == NO_PARENT or task.parent_id in live):
            live.add(task.task_id)
    return live


def _depth_first(tasks: Iterable[Task], parent_of: dict[int, int]) -> list[Task]:
    """Walk the forest described by parent_of, with siblings in sorted order."""
    ranked = sorted((t for t in tasks if t.task_id in parent_of), key=_sort_key)
    children: dict[int, list[Task]] = {}
    for task in ranked:
        children.setdefault(parent_of[task.task_id], []).append(task)
    order: list[Task] = []
    stack = children.get(NO_PARENT, [])[::-1]
    while stack:
        task = stack.pop()
        order.append(task)
        stack.extend(reversed(children.get(task.task_id, [])))
    return order


def _execution(task_set: _TaskSet, dedupe_first: bool) -> list[Task]:
    if dedupe_first:
        candidates = _dedupe(task_set.tasks)
    else:
        open_ids = {task.task_id for task in task_set.tasks if _is_open(task)}
        reachable = _drop_orphans(open_ids, task_set)
        candidates = _dedupe(t for t in task_set.tasks if t.task_id in reachable)
    kept = {task.task_id for task in candidates if _is_open(task)}
    live = _drop_orphans(kept, task_set)
    return _depth_first(
        task_set.tasks, {task_id: task_set.by_id[task_id].parent_id for task_id in live}
    )


def execution_order(tasks: Iterable[Task], dedupe_first: bool = True) -> list[Task]:
    """Return the runnable tasks, each followed directly by its descendants."""
    return _execution(_load(tasks), dedupe_first)


def execution_lines(tasks: Iterable[Task], dedupe_first: bool = True) -> list[str]:
    """Return one formatted line for each task of the execution order."""
    task_set = _load(tasks)
    return [_format(task, task_set.by_id) for task in _execution(task_set, dedupe_first)]


def print_execution_order(tasks: Iterable[Task]) -> None:
    """Print the tasks in execution order."""
    for line in execution_lines(tasks):
        print(line)


def scheduler_order(tasks: Iterable[Task]) -> list[Task]:
    """Return the running order under the scheduler rules.

    Children of a done parent run as roots or are skipped, depending on the two due dates.
    A child that is more urgent than its ancestors moves up. Skip pointers keep each climb
    logarithmic in the depth of the chain.
    """
    task_set = _load(tasks)
    by_id = task_set.by_id
    unique = {task.task_id for task in _dedupe(task_set.tasks)}
    due = {task.task_id: _due_key(task) for task in task_set.tasks}
    new_parent: dict[int, int] = {}
    skip: dict[int, int] = {NO_PARENT: NO_PARENT}
    depth: dict[int, int] = {NO_PARENT: 0}

    for task in task_set.parents_first:
        task_id, parent = task.task_id, task.parent_id
        if task_id not in unique or not _is_open(task):
            continue
        if parent != NO_PARENT:
            if parent in unique and by_id[parent].is_done:
                if due[task_id] >= due[parent]:
                    continue
                parent = NO_PARENT
            elif parent not in new_parent:
                continue

        while parent != NO_PARENT and due[parent] > due[task_id]:
            far = skip[parent]
            if far != NO_PARENT and due[far] > due[task_id]:
                parent = far
            else:
                parent = new_parent[parent]

        new_parent[task_id] = parent
        depth[task_id] = depth[parent] + 1
        far = skip[parent]
        if parent != NO_PARENT and depth[parent] - depth[far] == depth[far] - depth[skip[far]]:
            skip[task_id] = skip[far]
        else:
            skip[task_id] = parent
    return _depth_first(task_set.tasks, new_parent)


# ----- record form -----------------------------------------------------------


class TaskBoard:
    """Stores task records and keeps the open ones sorted, so reads never sort."""

    def __init__(self, drop_duplicates: bool = False) -> None:
        self._drop_duplicates = drop_duplicates
        self._tasks: dict[int, TaskRecord] = {}
        self._sequence: dict[int, int] = {}
        self._seen: set[tuple[str, int]] = set()
        self._child_ids: dict[int, list[int]] = {}
        self._open: list[tuple] = []
        self._open_children: dict[int, list[tuple]] = {NO_PARENT: []}

    def add_task(self, task: TaskRecord) -> bool:
        """Store a task. Return False if it was dropped as a duplicate."""
        task = self._validated(task)
        if self._drop_duplicates:
            identity = (task.description, task.due_date)
            if identity in self._seen:
                return False
            self._seen.add(identity)

        parent_id = task.parent_task_id
        if parent_id != NO_PARENT:
            self._require(parent_id)
            self._child_ids[parent_id].append(task.task_id)

        self._sequence[task.task_id] = len(self._tasks)
        self._tasks[task.task_id] = task
        self._child_ids[task.task_id] = []
        self._open_children[task.task_id] = []
        if self._is_open(task):
            self._insert(task)
        return True

    def complete_task(self, task_id: int) -> None:
        """Mark a task as done."""
        self._update(replace(self._require(task_id), is_done=True))

    def assign_task(self, task_id: int, assignee: str) -> None:
        """Set the assignee. An empty string clears it."""
        task = self._require(task_id)
        _check_assignee(assignee)
        self._update(replace(task, assignee=assignee))

    def child_task_ids(self, task_id: int) -> list[int]:
        """Return the ids of the direct children in the order of adding."""
        self._require(task_id)
        return list(self._child_ids[task_id])

    def task_lines(self) -> list[str]:
        """Return one line for each open, unassigned task, most urgent first."""
        return [self._format(key[-1]) for key in self._open]

    def print_tasks(self) -> None:
        """Print the open, unassigned tasks."""
        for line in self.task_lines():
            print(line)

    def nested_task_lines(self) -> list[str]:
        """Return the open tasks with each one followed by its open descendants."""
        lines: list[str] = []
        stack = self._open_children[NO_PARENT][::-1]
        while stack:
            task_id = stack.pop()[-1]
            lines.append(self._format(task_id))
            stack.extend(reversed(self._open_children[task_id]))
        return lines

    def print_nested_tasks(self) -> None:
        """Print the nested view."""
        for line in self.nested_task_lines():
            print(line)

    def _validated(self, task: TaskRecord) -> TaskRecord:
        _check_positive("task_id", task.task_id)
        if task.task_id in self._tasks:
            raise ValueError(f"duplicate task id {task.task_id}")
        if not _is_int(task.due_date) or task.due_date < NO_DUE_DATE:
            raise ValueError("due_date must be -1 or a non-negative integer")
        _check_positive("created_date", task.created_date)
        _check_flag("is_priority_task", task.is_priority_task)
        _check_flag("is_done", task.is_done)
        _check_assignee(task.assignee)
        if not _is_int(task.parent_task_id):
            raise ValueError("parent_task_id must be an integer")
        return replace(task, description=_clean_description(task.description))

    def _require(self, task_id: int) -> TaskRecord:
        if not _is_int(task_id) or task_id not in self._tasks:
            raise ValueError(f"unknown task {task_id!r}")
        return self._tasks[task_id]

    @staticmethod
    def _is_open(task: TaskRecord) -> bool:
        return not task.is_done and not task.assignee

    def _key(self, task: TaskRecord) -> tuple:
        return (
            task.due_date == NO_DUE_DATE,
            task.due_date,
            not task.is_priority_task,
            task.created_date,
            self._sequence[task.task_id],
            task.task_id,
        )

    def _insert(self, task: TaskRecord) -> None:
        key = self._key(task)
        insort(self._open, key)
        insort(self._open_children[task.parent_task_id], key)

    def _remove(self, task: TaskRecord) -> None:
        key = self._key(task)
        for keys in (self._open, self._open_children[task.parent_task_id]):
            del keys[bisect_left(keys, key)]

    def _update(self, task: TaskRecord) -> None:
        was_open = self._is_open(self._tasks[task.task_id])
        self._tasks[task.task_id] = task
        if was_open and not self._is_open(task):
            self._remove(task)
        elif not was_open and self._is_open(task):
            self._insert(task)

    def _format(self, task_id: int) -> str:
        task = self._tasks[task_id]
        line = f"{task_id}: {task.description}"
        if task.parent_task_id != NO_PARENT:
            parent = self._tasks[task.parent_task_id]
            line += f": {parent.task_id}: {parent.description}"
        return line


# ----- JSON form -------------------------------------------------------------


def _parse_request(payload: str) -> tuple[dict[str, int], list[dict]]:
    """Parse and validate the JSON request."""
    try:
        data = json.loads(payload)
    except RecursionError:  # very deep nesting is bad input too
        raise ValueError("the input is nested too deeply") from None
    if not isinstance(data, dict):
        raise ValueError("the request must be an object")
    rank, tasks = data.get("priority_rank"), data.get("tasks")
    if not isinstance(rank, dict) or not isinstance(tasks, list):
        raise ValueError("priority_rank and tasks are required")
    if not all(_is_int(value) for value in rank.values()):
        raise ValueError("ranks must be integers")
    seen: set[str] = set()
    required = {"id", "description", "due_date", "priority", "completed", "parent_id"}
    for task in tasks:
        if not isinstance(task, dict) or not required <= task.keys():
            raise ValueError("a task is missing a field")
        task_id, parent_id = task["id"], task["parent_id"]
        if not isinstance(task_id, str) or not task_id or task_id in seen:
            raise ValueError(f"bad task id {task_id!r}")
        seen.add(task_id)
        if not isinstance(task["description"], str) or task["due_date"] is None:
            raise ValueError("description and due_date are required")
        _check_due_date(task["due_date"])
        if not isinstance(task["priority"], str) or task["priority"] not in rank:
            raise ValueError("unknown priority")
        _check_flag("completed", task["completed"])
        if not (parent_id is None or isinstance(parent_id, str)):
            raise ValueError("bad parent_id")
    return rank, tasks


def display_order(payload: str) -> str:
    """Return the display order of a JSON request as a JSON array of ids."""
    rank, tasks = _parse_request(payload)
    first: dict[tuple[str, str], dict] = {}
    for task in sorted(tasks, key=lambda t: t["id"]):
        first.setdefault((task["description"], task["due_date"]), task)
    live = {task["id"]: task for task in first.values() if not task["completed"]}

    def key(task_id: str) -> tuple:
        task = live[task_id]
        return (rank[task["priority"]], task["description"], task["due_date"], task_id)

    children: dict[Optional[str], list[str]] = {}
    for task_id in sorted(live, key=key):
        parent_id = live[task_id]["parent_id"]
        children.setdefault(parent_id if parent_id in live else None, []).append(task_id)

    order: list[str] = []
    stack = children.get(None, [])[::-1]
    while stack:
        task_id = stack.pop()
        order.append(task_id)
        stack.extend(reversed(children.get(task_id, [])))
    if len(order) != len(live):
        raise ValueError("the parent ids form a cycle")
    return json.dumps(order, separators=(",", ":"))
