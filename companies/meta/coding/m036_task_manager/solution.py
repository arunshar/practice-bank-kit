"""Task manager: list the open, unassigned tasks in priority order, flat or with parents and children."""

from __future__ import annotations

import heapq
from dataclasses import dataclass, replace
from datetime import date, datetime
from typing import Iterable, Optional

_DIGITS = frozenset("0123456789")
_MAX_LINES = 10**5


@dataclass(frozen=True)
class Task:
    """One task. An assignee of None means unassigned, and a due date of None means undated."""

    task_id: int
    description: str
    created_at: int
    due_date: Optional[date] = None
    high_priority: bool = False
    completed: bool = False
    assignee: Optional[str] = None
    parent_id: Optional[int] = None


def _is_int(value: object) -> bool:
    """bool is a subclass of int, so it has to be excluded by hand."""
    return isinstance(value, int) and not isinstance(value, bool)


class TaskManager:
    """Stores tasks and lists the ones that somebody can still pick up."""

    def __init__(self, tasks: Iterable[Task] = ()) -> None:
        """Raise ValueError when the given tasks are not valid together.

        A parent may stand anywhere in the list, before or after its child. Every parent id
        must belong to some task of the list, and no task may be its own ancestor.
        """
        # A dict keeps insertion order, and replacing a value keeps its position.
        self._tasks: dict[int, Task] = {}
        self._sequence: dict[int, int] = {}  # task_id -> 0, 1, 2, ... in input order
        for task in tasks:
            self._check_fields(task)
            self._store(task)
        # Parents are checked only now, because a child may come before its parent.
        for task in self._tasks.values():
            if task.parent_id is not None and task.parent_id not in self._tasks:
                raise ValueError(f"unknown parent {task.parent_id!r}")
        self._parents_first()  # raises on a cycle

    # ----- changes ---------------------------------------------------------

    def add_task(self, task: Task) -> None:
        """Add a task.

        Raise ValueError and change nothing when the id is not an integer of 0 or more, the id
        is already used, the parent id is not in the manager, the description is blank or has a
        line break, a flag is not True or False, the creation time is not an integer, the due date
        is not a plain date, or the assignee is not None and not a non-empty string.
        """
        self._check_fields(task)
        # The parent must already be here, so a new task cannot close a cycle.
        if task.parent_id is not None and task.parent_id not in self._tasks:
            raise ValueError(f"unknown parent {task.parent_id!r}")
        self._store(task)

    def complete_task(self, task_id: int) -> None:
        """Mark a task as completed. Raise ValueError for an unknown id."""
        self._tasks[task_id] = replace(self._require(task_id), completed=True)

    def assign_task(self, task_id: int, assignee: Optional[str]) -> None:
        """Set the assignee, or clear it with None.

        Raise ValueError for an unknown id or an empty assignee.
        """
        task = self._require(task_id)
        if assignee is not None:
            self._check_assignee(assignee)
        self._tasks[task_id] = replace(task, assignee=assignee)

    # ----- part 1: one flat list -------------------------------------------

    def prioritized_tasks(self) -> list[Task]:
        """Return the incomplete, unassigned tasks without later duplicates, most urgent first."""
        return sorted(self._kept_tasks(), key=self._priority_key)

    def print_prioritized_tasks(self) -> None:
        """Print one line per task of prioritized_tasks(), in that order.

        A line is "Task ID: <id>, Description: <description>". A task with a parent also gets
        ", parent: <parent description>". Nothing is printed when no task qualifies.
        """
        for line in self._report_lines(self.prioritized_tasks()):
            print(line)

    def top_prioritized_tasks(self, count: int) -> list[Task]:
        """Return the first count tasks of prioritized_tasks(), or all of them if there are fewer.

        Raise ValueError when count is not an integer of 0 or more.
        """
        if not _is_int(count) or count < 0:
            raise ValueError("count must be an integer of 0 or more")
        return heapq.nsmallest(count, self._kept_tasks(), key=self._priority_key)

    # ----- part 2: parents and children ------------------------------------

    def hierarchical_tasks(self) -> list[Task]:
        """Return the tasks of prioritized_tasks() in the order that part 2 prints them.

        A listed child belongs to its parent when that parent is listed too. Otherwise the
        child stands at the top level. Everything below a child stays together with it. The
        group of a child comes before the parent when the child has a due date and the parent
        has none or a later one, and it comes after the parent in every other case. Siblings
        and top-level tasks follow the order of prioritized_tasks().
        """
        flat = self.prioritized_tasks()
        listed = {task.task_id for task in flat}
        # Going through the sorted list leaves every list of siblings sorted as well.
        children: dict[Optional[int], list[Task]] = {}
        for task in flat:
            parent = task.parent_id if task.parent_id in listed else None
            children.setdefault(parent, []).append(task)
        # An entry (task, True) prints the task, and (task, False) opens its whole group.
        # The last entry of the list is handled first, so each group is pushed in reverse.
        stack = [(task, False) for task in reversed(children.get(None, []))]
        result: list[Task] = []
        while stack:
            task, ready = stack.pop()
            if ready:
                result.append(task)
                continue
            below = children.get(task.task_id, [])
            early = [child for child in below if self._is_due_earlier(child, task)]
            late = [child for child in below if not self._is_due_earlier(child, task)]
            stack.extend((child, False) for child in reversed(late))
            stack.append((task, True))
            stack.extend((child, False) for child in reversed(early))
        return result

    def print_hierarchical_tasks(self) -> None:
        """Print one line per task of hierarchical_tasks(), in that order.

        The lines have the format of print_prioritized_tasks().
        """
        for line in self._report_lines(self.hierarchical_tasks()):
            print(line)

    # ----- extra variants: other readings of several levels ----------------

    def task_tree(self) -> list[tuple[int, Task]]:
        """Return (depth, task) pairs with each task directly before everything below it.

        The tasks are those of prioritized_tasks(). A task sits below its nearest listed
        ancestor, or at depth 0 when it has none. Siblings follow the order of
        prioritized_tasks().
        """
        kept = self._kept_tasks()
        keys = {task.task_id: self._priority_key(task) for task in kept}
        return self._walk(kept, self._listed_parents(kept), keys)

    def task_tree_by_urgency(self) -> list[tuple[int, Task]]:
        """Return the pairs of task_tree() with another order of siblings.

        Siblings are ordered by the most urgent task in each one's group, where a group is the
        task itself and everything listed below it.
        """
        kept = self._kept_tasks()
        above = self._listed_parents(kept)
        best = {task.task_id: self._priority_key(task) for task in kept}
        # Going from children to parents finishes a task's whole group before the task passes
        # its best key up.
        for task_id in reversed(self._parents_first()):
            parent = above.get(task_id)  # None for unlisted tasks and for roots
            if parent is not None:
                best[parent] = min(best[parent], best[task_id])
        return self._walk(kept, above, best)

    def print_task_tree(self) -> None:
        """Print the descriptions of task_tree(), one per line, with two spaces per depth level."""
        for depth, task in self.task_tree():
            print("  " * depth + task.description)

    def ancestor_path(self, task_id: int) -> list[str]:
        """Return the descriptions from the topmost ancestor down to the task itself.

        Every ancestor appears, listed or not. Raise ValueError for an unknown id.
        """
        task = self._require(task_id)
        path = [task.description]
        while task.parent_id is not None:
            task = self._tasks[task.parent_id]
            path.append(task.description)
        path.reverse()
        return path

    # ----- helpers ---------------------------------------------------------

    def _check_fields(self, task: Task) -> None:
        """Every rule about one task, apart from whether its parent exists."""
        if not _is_int(task.task_id) or task.task_id < 0:
            raise ValueError("task_id must be an integer of 0 or more")
        if task.task_id in self._tasks:
            raise ValueError(f"task {task.task_id} already exists")
        if not isinstance(task.description, str) or not task.description.strip():
            raise ValueError("description must be a non-blank string")
        if task.description.splitlines() != [task.description]:
            raise ValueError("description must be a single line")
        # A text such as "0" is truthy, so anything but a real boolean is rejected.
        if not isinstance(task.completed, bool) or not isinstance(task.high_priority, bool):
            raise ValueError("completed and high_priority must be True or False")
        if not _is_int(task.created_at):
            raise ValueError("created_at must be an integer")
        # datetime is a subclass of date, and Python cannot order one against the other.
        if task.due_date is not None and (
            not isinstance(task.due_date, date) or isinstance(task.due_date, datetime)
        ):
            raise ValueError("due_date must be a date or None")
        if task.assignee is not None:
            self._check_assignee(task.assignee)
        if task.parent_id is not None and not _is_int(task.parent_id):
            raise ValueError("parent_id must be an integer or None")

    def _store(self, task: Task) -> None:
        self._sequence[task.task_id] = len(self._tasks)
        self._tasks[task.task_id] = task

    def _parents_first(self) -> list[int]:
        """All ids with every parent before its children. Raise ValueError on a cycle.

        The loop climbs from each task to the first ancestor that is already placed, so every
        task is handled once and no recursion is needed.
        """
        order: list[int] = []
        placed: set[int] = set()
        for start in self._tasks:
            chain: list[int] = []
            on_chain: set[int] = set()
            current: Optional[int] = start
            while current is not None and current not in placed:
                if current in on_chain:
                    raise ValueError(f"task {current} is its own ancestor")
                chain.append(current)
                on_chain.add(current)
                current = self._tasks[current].parent_id
            order.extend(reversed(chain))
            placed.update(chain)
        return order

    def _report_lines(self, tasks: list[Task]) -> list[str]:
        lines = []
        for task in tasks:
            line = f"Task ID: {task.task_id}, Description: {task.description}"
            if task.parent_id is not None:  # 0 is a valid id, so do not test truthiness
                line += f", parent: {self._tasks[task.parent_id].description}"
            lines.append(line)
        return lines

    @staticmethod
    def _check_assignee(assignee: object) -> None:
        if not isinstance(assignee, str) or not assignee:
            raise ValueError("assignee must be None or a non-empty string")

    def _require(self, task_id: int) -> Task:
        if not _is_int(task_id) or task_id not in self._tasks:
            raise ValueError(f"unknown task {task_id!r}")
        return self._tasks[task_id]

    def _kept_tasks(self) -> list[Task]:
        """Filter first and then dedupe, in the order of adding."""
        seen: set[tuple[str, Optional[date]]] = set()
        kept: list[Task] = []
        for task in self._tasks.values():
            if task.completed or task.assignee is not None:
                continue
            identity = (task.description, task.due_date)
            if identity not in seen:
                seen.add(identity)
                kept.append(task)
        return kept

    @staticmethod
    def _is_due_earlier(child: Task, parent: Task) -> bool:
        """An undated child is never earlier, and equal dates are not earlier either."""
        if child.due_date is None:
            return False
        return parent.due_date is None or child.due_date < parent.due_date

    def _priority_key(self, task: Task) -> tuple:
        """Smaller is more urgent. False sorts before True, and the sequence makes keys unique."""
        return (
            task.due_date is None,
            task.due_date or date.max,  # never compares None with a date
            not task.high_priority,
            task.created_at,
            self._sequence[task.task_id],
        )

    def _listed_parents(self, kept: list[Task]) -> dict[int, Optional[int]]:
        """Map each kept id to its nearest kept ancestor, or None."""
        kept_ids = {task.task_id for task in kept}
        nearest: dict[int, Optional[int]] = {}  # nearest kept task at or above each task
        above: dict[int, Optional[int]] = {}
        for task_id in self._parents_first():
            task = self._tasks[task_id]
            up = None if task.parent_id is None else nearest[task.parent_id]
            if task_id in kept_ids:
                above[task_id] = up
                nearest[task_id] = task_id
            else:
                nearest[task_id] = up
        return above

    @staticmethod
    def _walk(
        kept: list[Task], above: dict[int, Optional[int]], keys: dict[int, tuple]
    ) -> list[tuple[int, Task]]:
        """Preorder walk with an explicit stack, so a deep chain cannot hit the recursion limit."""
        children: dict[Optional[int], list[Task]] = {}
        # One global sort leaves every list of siblings sorted. Descending order suits the stack,
        # because the last item pushed is the first one popped.
        for task in sorted(kept, key=lambda t: keys[t.task_id], reverse=True):
            children.setdefault(above[task.task_id], []).append(task)
        stack = [(0, task) for task in children.get(None, [])]
        result: list[tuple[int, Task]] = []
        while stack:
            depth, task = stack.pop()
            result.append((depth, task))
            stack.extend((depth + 1, child) for child in children.get(task.task_id, []))
        return result


# ----- text input ------------------------------------------------------------

def _number(token: str) -> int:
    # str.isdigit and int() both accept non-ASCII digits, so compare against the ten ASCII ones.
    if not token or not _DIGITS.issuperset(token):
        raise ValueError(f"not a number: {token!r}")
    return int(token)


def _flag(token: str) -> bool:
    if token not in ("0", "1"):
        raise ValueError(f"a flag must be 0 or 1, not {token!r}")
    return token == "1"


def _day(token: str) -> date:
    # date.fromisoformat also accepts forms such as 20240510, so check the shape first.
    parts = token.split("-")
    if [len(part) for part in parts] != [4, 2, 2]:
        raise ValueError(f"a date must be YYYY-MM-DD, not {token!r}")
    return date(*(_number(part) for part in parts))  # rejects dates that do not exist


def _parse_line(line: str) -> Task:
    fields = line.split("|")
    if len(fields) != 8:
        raise ValueError(f"a task line needs 8 fields: {line!r}")
    task_id, description, completed, due, parent, assignee, high, created = fields
    sign = -1 if created.startswith("-") else 1
    return Task(
        task_id=_number(task_id),
        description=description,
        created_at=sign * _number(created.removeprefix("-")),
        due_date=None if due == "-" else _day(due),
        high_priority=_flag(high),
        completed=_flag(completed),
        assignee=None if assignee == "-" else assignee,
        parent_id=None if parent == "-" else _number(parent),
    )


def parse_tasks(text: str) -> list[Task]:
    """Return the tasks of the text input, in input order.

    The first line is n, from 1 to 100000, and exactly n task lines follow. Each task line is
    id|description|completed|due date|parent id|assignee|high priority|created timestamp.
    Raise ValueError for any other shape.
    """
    lines = [line.removesuffix("\r") for line in text.split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    if not lines:
        raise ValueError("the input is empty")
    count = _number(lines[0])
    if not 1 <= count <= _MAX_LINES or count != len(lines) - 1:
        raise ValueError("the first line must give the number of task lines, from 1 to 100000")
    return [_parse_line(line) for line in lines[1:]]


def report_from_text(text: str) -> str:
    """Return what print_prioritized_tasks() prints for the text input.

    Every line ends with a newline, and the result is empty when no task qualifies.
    """
    manager = TaskManager(parse_tasks(text))
    return "".join(f"{line}\n" for line in manager._report_lines(manager.prioritized_tasks()))
