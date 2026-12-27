"""Task manager: deduplicate, filter, sort and print tasks, with parents and children."""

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


# ----- checks shared by both forms -------------------------------------------


def _is_int(value: object) -> bool:
    """bool is a subclass of int, so it has to be excluded by hand."""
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
        raise ValueError(f"{name} must be an integer of 1 or more")


def _check_flag(name: str, value: object) -> None:
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be True or False")


def _check_assignee(value: object) -> None:
    if not isinstance(value, str) or (value and not value.strip()):
        raise ValueError('assignee must be "" or a non-blank string')


def _check_date(value: object) -> None:
    """fromisoformat also reads forms such as 20260601, so compare the text back."""
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError("due_date must be a YYYY-MM-DD date")


# ----- list form: normalize, dedupe, filter, sort, format --------------------


def _normalize(tasks: Iterable[Task]) -> tuple[list[Task], dict[int, Task], list[int]]:
    """Check everything once. Return the clean tasks, an id index and the ids, parents first."""
    clean: list[Task] = []
    by_id: dict[int, Task] = {}
    for task in tasks:
        _check_positive("task_id", task.task_id)
        _check_positive("created_at", task.created_at)
        _check_flag("is_done", task.is_done)
        _check_flag("is_high_priority", task.is_high_priority)
        _check_assignee(task.assignee)
        if task.due_date is not None:
            _check_date(task.due_date)
        if task.task_id in by_id:
            raise ValueError(f"task id {task.task_id} is used twice")
        task = replace(task, description=_clean_description(task.description))
        by_id[task.task_id] = task
        clean.append(task)

    children: dict[int, list[int]] = {}
    for task in clean:
        if not _is_int(task.parent_id) or (
            task.parent_id != NO_PARENT and task.parent_id not in by_id
        ):
            raise ValueError(f"task {task.task_id} has unknown parent {task.parent_id!r}")
        children.setdefault(task.parent_id, []).append(task.task_id)

    # Appending while iterating walks the forest level by level, parents before children.
    parents_first = list(children.get(NO_PARENT, []))
    for task_id in parents_first:
        parents_first.extend(children.get(task_id, []))
    if len(parents_first) != len(clean):  # a cycle is never reached from a root
        raise ValueError("the parent ids form a cycle")
    return clean, by_id, parents_first


def _is_open(task: Task) -> bool:
    return not task.is_done and not task.assignee


def _dedupe(tasks: Iterable[Task]) -> list[Task]:
    """Keep the first task for each (description, due date), in input order."""
    seen: set[tuple[str, Optional[str]]] = set()
    kept: list[Task] = []
    for task in tasks:
        identity = (task.description, task.due_date)
        if identity not in seen:
            seen.add(identity)
            kept.append(task)
    return kept


def _due_key(task: Task) -> tuple[bool, str]:
    """Undated tasks last. YYYY-MM-DD text sorts in calendar order."""
    return (task.due_date is None, task.due_date or "")


def _task_key(task: Task) -> tuple:
    """The one comparator, used for the flat list and for every group of siblings."""
    return (*_due_key(task), not task.is_high_priority, task.created_at)


def _line(task: Task, by_id: dict[int, Task]) -> str:
    text = f"Task ID: {task.task_id}, Description: {task.description}"
    if task.parent_id != NO_PARENT:
        text += f", parent: {by_id[task.parent_id].description}"
    return text


def select_tasks(tasks: Iterable[Task], dedupe_first: bool = True) -> list[Task]:
    """Part 1.

    Return the open, unassigned tasks without duplicates, most urgent first. With dedupe_first
    every task counts when duplicates are dropped. Without it only open, unassigned tasks do.
    Raise ValueError for bad input.
    """
    clean, _, _ = _normalize(tasks)
    return _select(clean, dedupe_first)


def _select(clean: list[Task], dedupe_first: bool) -> list[Task]:
    if dedupe_first:
        kept = [task for task in _dedupe(clean) if _is_open(task)]
    else:
        kept = _dedupe(task for task in clean if _is_open(task))
    return sorted(kept, key=_task_key)  # a stable sort, so full ties keep input order


def task_lines(tasks: Iterable[Task], dedupe_first: bool = True) -> list[str]:
    """Part 1.

    Return one formatted line for each task of select_tasks, in that order.
    """
    clean, by_id, _ = _normalize(tasks)
    return [_line(task, by_id) for task in _select(clean, dedupe_first)]


def print_tasks(tasks: Iterable[Task]) -> None:
    """Part 1. Print the lines of task_lines."""
    for line in task_lines(tasks):
        print(line)


# ----- list form, part 2: execution order ------------------------------------


def _with_live_ancestors(
    kept: set[int], by_id: dict[int, Task], parents_first: list[int]
) -> set[int]:
    """Keep an id only if its parent was kept too. Parents first makes this cover all levels."""
    live: set[int] = set()
    for task_id in parents_first:
        parent = by_id[task_id].parent_id
        if task_id in kept and (parent == NO_PARENT or parent in live):
            live.add(task_id)
    return live


def _preorder(clean: list[Task], parent_of: dict[int, int]) -> list[Task]:
    """Walk the forest given by parent_of. Each task comes directly before its own group."""
    ranked = sorted((t for t in clean if t.task_id in parent_of), key=_task_key)
    children: dict[int, list[Task]] = {}
    # One sort leaves every sibling list sorted. The lists are built in reverse because the
    # stack returns the last item first. A stack of our own has no recursion limit.
    for task in reversed(ranked):
        children.setdefault(parent_of[task.task_id], []).append(task)
    stack = children.get(NO_PARENT, [])
    order: list[Task] = []
    while stack:
        task = stack.pop()
        order.append(task)
        stack.extend(children.get(task.task_id, []))
    return order


def _execution(
    clean: list[Task], by_id: dict[int, Task], parents_first: list[int], dedupe_first: bool
) -> list[Task]:
    if dedupe_first:
        kept = {task.task_id for task in _dedupe(clean) if _is_open(task)}
    else:
        open_ids = {task.task_id for task in clean if _is_open(task)}
        live = _with_live_ancestors(open_ids, by_id, parents_first)
        kept = {task.task_id for task in _dedupe(t for t in clean if t.task_id in live)}
    live = _with_live_ancestors(kept, by_id, parents_first)
    return _preorder(clean, {task_id: by_id[task_id].parent_id for task_id in live})


def execution_order(tasks: Iterable[Task], dedupe_first: bool = True) -> list[Task]:
    """Part 2.

    Return the tasks that run, with each one directly before its own descendants. A task runs
    only if it and all of its ancestors survive part 1. Siblings follow the order of part 1.
    Raise ValueError for bad input.
    """
    return _execution(*_normalize(tasks), dedupe_first)


def execution_lines(tasks: Iterable[Task], dedupe_first: bool = True) -> list[str]:
    """Part 2.

    Return one formatted line for each task of execution_order, in that order.
    """
    clean, by_id, parents_first = _normalize(tasks)
    return [_line(t, by_id) for t in _execution(clean, by_id, parents_first, dedupe_first)]


def print_execution_order(tasks: Iterable[Task]) -> None:
    """Part 2. Print the lines of execution_lines."""
    for line in execution_lines(tasks):
        print(line)


def scheduler_order(tasks: Iterable[Task]) -> list[Task]:
    """Variant 2.

    Return the tasks that run under the scheduler rules. A child of a done parent runs only if
    it is not due after that parent, and it then has no parent to wait for. A task that is due
    before some of its ancestors moves up until the ancestor above it is not due later.
    Raise ValueError for bad input.
    """
    clean, by_id, parents_first = _normalize(tasks)
    unique = {task.task_id for task in _dedupe(clean)}
    due = {task_id: _due_key(task) for task_id, task in by_id.items()}
    above: dict[int, int] = {}  # running task -> the task that it now runs under
    # Going up through above, due dates never get later. So if a far ancestor is still due
    # later than the task, everything on the way is too, and the climb may leap to it.
    leap: dict[int, int] = {NO_PARENT: NO_PARENT}
    depth: dict[int, int] = {NO_PARENT: 0}
    for task_id in parents_first:
        task = by_id[task_id]
        if task_id not in unique or not _is_open(task):
            continue
        parent = task.parent_id
        if parent != NO_PARENT:
            if parent in unique and by_id[parent].is_done:
                if due[task_id] > due[parent]:
                    continue
                parent = NO_PARENT  # the parent has finished, so nothing blocks this task
            elif parent not in above:
                continue  # the parent is assigned or dropped, or something above it is
        while parent != NO_PARENT and due[parent] > due[task_id]:
            far = leap[parent]
            parent = far if far != NO_PARENT and due[far] > due[task_id] else above[parent]
        above[task_id] = parent
        depth[task_id] = depth[parent] + 1
        # Two equal leaps in a row join into one, so any climb takes O(log h) steps.
        far = leap[parent]
        joined = depth[parent] - depth[far] == depth[far] - depth[leap[far]]
        leap[task_id] = leap[far] if joined and parent != NO_PARENT else parent
    return _preorder(clean, above)


# ----- JSON form: display order ----------------------------------------------


def _read_payload(payload: str) -> tuple[dict[str, int], list[dict]]:
    """Parse and check the JSON input. A syntax error is a ValueError already."""
    try:
        data = json.loads(payload)
    except RecursionError:  # very deep nesting is bad input too
        raise ValueError("the input is nested too deeply") from None
    if not isinstance(data, dict):
        raise ValueError("the input must be a JSON object")
    rank, tasks = data.get("priority_rank"), data.get("tasks")
    if not isinstance(rank, dict) or not all(_is_int(value) for value in rank.values()):
        raise ValueError("priority_rank must map each label to an integer")
    if not isinstance(tasks, list):
        raise ValueError("tasks must be a list")
    fields = ("id", "description", "due_date", "priority", "completed", "parent_id")
    used: set[str] = set()
    for task in tasks:
        if not isinstance(task, dict) or any(field not in task for field in fields):
            raise ValueError("each task must be an object with all six fields")
        if not isinstance(task["id"], str) or not task["id"] or task["id"] in used:
            raise ValueError(f"id must be a new, non-empty string, not {task['id']!r}")
        used.add(task["id"])
        if not isinstance(task["description"], str):
            raise ValueError("description must be a string")
        _check_date(task["due_date"])
        # The type test comes first, because a list cannot be looked up in a dictionary.
        if not isinstance(task["priority"], str) or task["priority"] not in rank:
            raise ValueError(f"priority {task['priority']!r} has no rank")
        _check_flag("completed", task["completed"])
        if task["parent_id"] is not None and not isinstance(task["parent_id"], str):
            raise ValueError("parent_id must be a string or null")
    return rank, tasks


def display_order(payload: str) -> str:
    """Variant 3.

    Return the ids of the shown tasks as the text of a JSON array. payload is the text of a JSON
    object with priority_rank and tasks. Each task comes directly before its own descendants.
    Raise ValueError for bad input.
    """
    rank, tasks = _read_payload(payload)
    # One copy per (description, due date): the smallest id, compared as text.
    smallest: dict[tuple[str, str], dict] = {}
    for task in tasks:
        identity = (task["description"], task["due_date"])
        if identity not in smallest or task["id"] < smallest[identity]["id"]:
            smallest[identity] = task
    kept = {t["id"]: t for t in smallest.values() if not t["completed"]}

    ranked = sorted(
        kept.values(),
        key=lambda t: (rank[t["priority"]], t["description"], t["due_date"], t["id"]),
    )
    children: dict[Optional[str], list[str]] = {}
    for task in reversed(ranked):  # reversed, because the stack returns the last item first
        parent = task["parent_id"] if task["parent_id"] in kept else None  # else it is a root
        children.setdefault(parent, []).append(task["id"])

    stack = children.get(None, [])
    order: list[str] = []
    while stack:
        task_id = stack.pop()
        order.append(task_id)
        stack.extend(children.get(task_id, []))
    if len(order) != len(kept):  # a cycle is never reached from a root
        raise ValueError("the parent ids of the remaining tasks form a cycle")
    return json.dumps(order, separators=(",", ":"))


# ----- record form: add and print, with cheap reads --------------------------


class TaskBoard:
    """The record form with add_task and print_tasks."""

    def __init__(self, drop_duplicates: bool = False) -> None:
        """With drop_duplicates, a repeated description and due date is not stored."""
        self._drop_duplicates = drop_duplicates
        self._tasks: dict[int, TaskRecord] = {}
        self._sequence: dict[int, int] = {}  # order of adding, which breaks full ties
        self._seen: set[tuple[str, int]] = set()
        self._child_ids: dict[int, list[int]] = {}
        # Sorted keys of the open tasks. Each key ends with the task id.
        self._open: list[tuple] = []
        self._open_children: dict[int, list[tuple]] = {NO_PARENT: []}

    def add_task(self, task: TaskRecord) -> bool:
        """Return True if the task was stored, or False if it was dropped as a duplicate.

        Raise ValueError and change nothing for bad input.
        """
        task = self._validated(task)
        identity = (task.description, task.due_date)
        # Assumption: the no-AI prompt does not mention duplicates, so this is an option.
        if self._drop_duplicates and identity in self._seen:
            return False
        self._seen.add(identity)
        self._sequence[task.task_id] = len(self._tasks)
        self._tasks[task.task_id] = task
        self._child_ids[task.task_id] = []
        self._open_children[task.task_id] = []
        if task.parent_task_id != NO_PARENT:
            self._child_ids[task.parent_task_id].append(task.task_id)
        if self._is_open(task):
            self._insert(task)
        return True

    def complete_task(self, task_id: int) -> None:
        """Mark a task as done. Raise ValueError for an unknown id."""
        self._store(replace(self._require(task_id), is_done=True))

    def assign_task(self, task_id: int, assignee: str) -> None:
        """Set the assignee, or clear it with "". Raise ValueError for bad input."""
        task = self._require(task_id)
        _check_assignee(assignee)
        self._store(replace(task, assignee=assignee))

    def child_task_ids(self, task_id: int) -> list[int]:
        """Return the ids of the direct children in the order of adding, open or not.

        Raise ValueError for an unknown id.
        """
        self._require(task_id)
        return list(self._child_ids[task_id])

    def task_lines(self) -> list[str]:
        """Part 1.

        Return one formatted line for each open, unassigned task, most urgent first.
        """
        return [self._line(key[-1]) for key in self._open]

    def print_tasks(self) -> None:
        """Part 1. Print the lines of task_lines."""
        for line in self.task_lines():
            print(line)

    def nested_task_lines(self) -> list[str]:
        """Part 2.

        Return the lines with each task directly before its own open descendants. The first level
        holds the tasks without a parent, and a hidden task hides everything below it. Every level
        follows the order of part 1.
        """
        lines: list[str] = []
        stack = self._open_children[NO_PARENT][::-1]
        while stack:
            task_id = stack.pop()[-1]
            lines.append(self._line(task_id))
            stack.extend(reversed(self._open_children[task_id]))
        return lines

    def print_nested_tasks(self) -> None:
        """Part 2. Print the lines of nested_task_lines."""
        for line in self.nested_task_lines():
            print(line)

    # ----- helpers -----

    def _validated(self, task: TaskRecord) -> TaskRecord:
        _check_positive("task_id", task.task_id)
        if task.task_id in self._tasks:
            raise ValueError(f"task id {task.task_id} is used twice")
        if not _is_int(task.due_date) or task.due_date < NO_DUE_DATE:
            raise ValueError("due_date must be -1 or an integer of 0 or more")
        _check_positive("created_date", task.created_date)
        _check_flag("is_priority_task", task.is_priority_task)
        _check_flag("is_done", task.is_done)
        _check_assignee(task.assignee)
        # The parent must be stored already, so a cycle cannot be built.
        if not _is_int(task.parent_task_id) or (
            task.parent_task_id != NO_PARENT and task.parent_task_id not in self._tasks
        ):
            raise ValueError(f"unknown parent {task.parent_task_id!r}")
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
            task.due_date == NO_DUE_DATE,  # False sorts first, so undated tasks go last
            task.due_date,
            not task.is_priority_task,
            task.created_date,
            self._sequence[task.task_id],
            task.task_id,
        )

    def _insert(self, task: TaskRecord) -> None:
        insort(self._open, self._key(task))
        insort(self._open_children[task.parent_task_id], self._key(task))

    def _remove(self, task: TaskRecord) -> None:
        key = self._key(task)
        for keys in (self._open, self._open_children[task.parent_task_id]):
            del keys[bisect_left(keys, key)]  # keys are unique, so this is the exact entry

    def _store(self, new: TaskRecord) -> None:
        """Replace a task. Only the done flag or the assignee differs, so its key is the same."""
        old = self._tasks[new.task_id]
        self._tasks[new.task_id] = new
        if self._is_open(old) and not self._is_open(new):
            self._remove(new)
        elif not self._is_open(old) and self._is_open(new):
            self._insert(new)

    def _line(self, task_id: int) -> str:
        task = self._tasks[task_id]
        text = f"{task_id}: {task.description}"
        if task.parent_task_id != NO_PARENT:
            parent = self._tasks[task.parent_task_id]
            text += f": {parent.task_id}: {parent.description}"
        return text
