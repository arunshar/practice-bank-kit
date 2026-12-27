"""State logic of a small kanban board, plus the row range that a scrolled column must show."""
from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace

STATUSES: tuple[str, ...] = ("todo", "in_progress", "done")
LEFT = "left"
RIGHT = "right"


@dataclass(frozen=True)
class Task:
    """One task on the board. Its fields cannot be changed after creation."""

    id: str
    title: str
    status: str


def _checked_statuses(statuses: Sequence[str]) -> tuple[str, ...]:
    """Return the statuses as a tuple, or raise ValueError if they are empty or repeated."""
    result = tuple(statuses)
    if not result or len(set(result)) != len(result):
        raise ValueError("statuses must be non-empty and distinct")
    return result


def _checked_tasks(tasks: Iterable[Task], statuses: tuple[str, ...]) -> tuple[Task, ...]:
    """Return the tasks as a tuple, or raise ValueError for a bad id, a repeated id or a bad status."""
    result = tuple(tasks)
    seen: set[str] = set()
    for task in result:
        if not isinstance(task.id, str) or not task.id or task.id in seen:
            raise ValueError(f"task id must be a new non-empty string: {task.id!r}")
        if task.status not in statuses:
            raise ValueError(f"unknown status: {task.status!r}")
        seen.add(task.id)
    return result


def _neighbor(statuses: tuple[str, ...], status: str, direction: str) -> str | None:
    """Return the adjacent status in that direction, or None at the edge of the board."""
    if direction not in (LEFT, RIGHT):
        raise ValueError(f"unknown direction: {direction!r}")
    # Compare with both ends, because index -1 would silently mean the last status.
    target = statuses.index(status) + (1 if direction == RIGHT else -1)
    return statuses[target] if 0 <= target < len(statuses) else None


def _controls(statuses: tuple[str, ...], status: str) -> tuple[str, ...]:
    """Return the directions that have an adjacent status, left before right."""
    return tuple(d for d in (LEFT, RIGHT) if _neighbor(statuses, status, d) is not None)


class Board:
    """The base board. A column lists its tasks in the order of the `tasks` argument."""

    def __init__(self, tasks: Iterable[Task], statuses: Sequence[str] = STATUSES) -> None:
        """Create a board. Raise ValueError for bad or repeated ids, unknown statuses,
        or a status list that is empty or has repeats."""
        self.statuses = _checked_statuses(statuses)
        self._tasks = _checked_tasks(tasks, self.statuses)

    def tasks_in(self, status: str) -> tuple[Task, ...]:
        """Return the tasks of one column from top to bottom. Raise ValueError for an unknown status."""
        if status not in self.statuses:
            raise ValueError(f"unknown status: {status!r}")
        return tuple(task for task in self._tasks if task.status == status)

    def controls(self, task_id: str) -> tuple[str, ...]:
        """Return the controls to show on a task: a tuple with LEFT, RIGHT, both (LEFT first) or neither.
        Raise ValueError for an unknown id."""
        return _controls(self.statuses, self._find(task_id).status)

    def move(self, task_id: str, direction: str) -> Board:
        """Return the board after one click. This board stays as it was.
        Return this same object when the task has no adjacent status in that direction.
        Raise ValueError for an unknown id or direction."""
        task = self._find(task_id)
        target = _neighbor(self.statuses, task.status, direction)
        if target is None:
            return self
        moved = replace(task, status=target)
        return Board((moved if t is task else t for t in self._tasks), self.statuses)

    def _find(self, task_id: str) -> Task:
        for task in self._tasks:
            if task.id == task_id:
                return task
        raise ValueError(f"unknown task id: {task_id!r}")


class BottomBoard:
    """The follow-up board. A task whose status changes goes to the bottom of its new column."""

    def __init__(self, tasks: Iterable[Task], statuses: Sequence[str] = STATUSES) -> None:
        """Create a board whose columns start in the order of the `tasks` argument.
        Raise ValueError in the same cases as Board."""
        self.statuses = _checked_statuses(statuses)
        checked = _checked_tasks(tasks, self.statuses)
        columns: dict[str, list[str]] = {status: [] for status in self.statuses}
        for task in checked:
            columns[task.status].append(task.id)
        self._task_by_id: dict[str, Task] = {task.id: task for task in checked}
        self._ids_by_status = {status: tuple(ids) for status, ids in columns.items()}

    def ids_in(self, status: str) -> tuple[str, ...]:
        """Return the task ids of one column from top to bottom. Raise ValueError for an unknown status.
        A column that a move does not touch keeps returning the very same tuple object."""
        if status not in self.statuses:
            raise ValueError(f"unknown status: {status!r}")
        return self._ids_by_status[status]

    def tasks_in(self, status: str) -> tuple[Task, ...]:
        """Return the tasks of one column from top to bottom. Raise ValueError for an unknown status.
        A task that did not move is the very same Task object as before."""
        return tuple(self._task_by_id[task_id] for task_id in self.ids_in(status))

    def controls(self, task_id: str) -> tuple[str, ...]:
        """Return the same answer as Board.controls."""
        return _controls(self.statuses, self._find(task_id).status)

    def move(self, task_id: str, direction: str) -> BottomBoard:
        """Return the board after one click, with the moved task last in its new column.
        This board stays as it was. Return this same object when the task has no adjacent
        status in that direction. Raise ValueError for an unknown id or direction."""
        task = self._find(task_id)
        target = _neighbor(self.statuses, task.status, direction)
        if target is None:
            return self
        # Only two columns and one task record change. Everything else is shared with this board.
        after = object.__new__(BottomBoard)
        after.statuses = self.statuses
        after._task_by_id = {**self._task_by_id, task_id: replace(task, status=target)}
        after._ids_by_status = {
            **self._ids_by_status,
            task.status: tuple(i for i in self._ids_by_status[task.status] if i != task_id),
            target: self._ids_by_status[target] + (task_id,),
        }
        return after

    def _find(self, task_id: str) -> Task:
        try:
            return self._task_by_id[task_id]
        except (KeyError, TypeError):
            raise ValueError(f"unknown task id: {task_id!r}") from None


def visible_rows(scroll_top: int, viewport_height: int, row_height: int, total: int,
                 overscan: int = 0) -> tuple[int, int]:
    """Return (first, stop) for the rows that a scrolled column must draw, with stop excluded.

    All sizes are whole pixels. Row i covers pixels i * row_height up to, but not including,
    (i + 1) * row_height. A row is needed when it shares at least one pixel with the viewport.
    A scroll_top outside the scrollable range counts as the nearest end of that range.
    `overscan` adds up to that many extra rows on each side, within the column.
    Return (0, 0) when the column has no rows or the viewport has no height.
    Raise ValueError for a value that is not an int, a row_height below 1, or a negative
    viewport_height, total or overscan.
    """
    values = (scroll_top, viewport_height, row_height, total, overscan)
    if any(isinstance(v, bool) or not isinstance(v, int) for v in values):
        raise ValueError("all sizes must be integers")
    if row_height < 1 or viewport_height < 0 or total < 0 or overscan < 0:
        raise ValueError("size out of range")
    if total == 0 or viewport_height == 0:
        return (0, 0)
    top = min(max(scroll_top, 0), max(total * row_height - viewport_height, 0))
    first = top // row_height
    stop = -(-(top + viewport_height) // row_height)  # round up, so a partly shown row counts
    return (max(first - overscan, 0), min(stop + overscan, total))
