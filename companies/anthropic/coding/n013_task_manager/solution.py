"""Four-level task manager, in the two shapes that the reports describe.

TaskListStore is the shape with a time to live and a look-back.
TaskManager is the shape with priorities, quotas and overdue reporting. Its method
get_user_tasks_at is the look-back that one mixed run had as its last level.
"""

from __future__ import annotations

import heapq
import json
from bisect import bisect_left, bisect_right, insort
from typing import Iterable, NamedTuple


def _check_int(value: object, name: str, minimum: int) -> None:
    """Reject anything that is not an int of at least `minimum`. A bool is not a number here."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}, got {value!r}")


def _check_str(value: object, name: str) -> None:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string, got {value!r}")


class _Clock:
    """Remembers the latest timestamp and refuses to go back."""

    def __init__(self) -> None:
        self.now = 0

    def advance(self, timestamp: int) -> None:
        _check_int(timestamp, "timestamp", 1)
        if timestamp < self.now:
            raise ValueError(f"timestamp {timestamp} is earlier than {self.now}")
        self.now = timestamp


# ---------------------------------------------------------------------------
# Shape A: per-user task lists with a time to live and a look-back
# ---------------------------------------------------------------------------


class _TaskLife:
    """One life of a task id: it exists on [start, end), and end is None while it is open."""

    __slots__ = ("task_id", "start", "end", "edit_times", "edit_texts")

    def __init__(self, task_id: str, start: int, end: int | None, text: str) -> None:
        self.task_id = task_id
        self.start = start
        self.end = end
        self.edit_times = [start]  # never decreases
        self.edit_texts = [text]  # edit_texts[i] holds from edit_times[i] on

    def exists_at(self, when: int) -> bool:
        return self.start <= when and (self.end is None or when < self.end)

    def text_at(self, when: int) -> str:
        """The last text written at or before `when`. Only valid when start <= when."""
        return self.edit_texts[bisect_right(self.edit_times, when) - 1]


class TaskListStore:
    """Task lists for many users, readable as of any moment.

    Timestamps are positive integers. The timestamps of add_task, update_task and
    complete_task must not decrease from one of these calls to the next. A method raises
    ValueError for a bad timestamp, a ttl below 1, or a user, task id or description that
    is not a string. Such a call changes nothing.
    """

    def __init__(self) -> None:
        self._clock = _Clock()
        self._lives: dict[str, list[_TaskLife]] = {}  # per user, in creation order
        self._latest: dict[tuple[str, str], _TaskLife] = {}  # newest life of each task id

    def _open_life(self, user: str, task_id: str) -> _TaskLife | None:
        life = self._latest.get((user, task_id))
        return life if life is not None and life.exists_at(self._clock.now) else None

    def add_task(
        self, user: str, task_id: str, description: str, timestamp: int, ttl: int | None = None
    ) -> bool:
        """Add a task to the list of the user.

        With a ttl, the task exists on [timestamp, timestamp + ttl). Return False, and
        change nothing, if the user already has an existing task with this id.
        """
        _check_str(user, "user")
        _check_str(task_id, "task_id")
        _check_str(description, "description")
        if ttl is not None:
            _check_int(ttl, "ttl", 1)
        self._clock.advance(timestamp)
        if self._open_life(user, task_id) is not None:
            return False
        end = None if ttl is None else timestamp + ttl
        life = _TaskLife(task_id, timestamp, end, description)
        self._lives.setdefault(user, []).append(life)
        self._latest[(user, task_id)] = life
        return True

    def update_task(self, user: str, task_id: str, description: str, timestamp: int) -> bool:
        """Replace the description. The ttl still counts from the creation of the task.

        Return False if the user has no existing task with this id.
        """
        _check_str(user, "user")
        _check_str(task_id, "task_id")
        _check_str(description, "description")
        self._clock.advance(timestamp)
        life = self._open_life(user, task_id)
        if life is None:
            return False
        life.edit_times.append(timestamp)
        life.edit_texts.append(description)
        return True

    def complete_task(self, user: str, task_id: str, timestamp: int) -> bool:
        """Complete a task, which takes it off the list from this timestamp on.

        Return False if the user has no existing task with this id.
        """
        _check_str(user, "user")
        _check_str(task_id, "task_id")
        self._clock.advance(timestamp)
        life = self._open_life(user, task_id)
        if life is None:
            return False
        life.end = timestamp
        return True

    def get_task_list(self, user: str, at_timestamp: int | None = None) -> list[tuple[str, str]]:
        """Return the (task_id, description) pairs of the user as they were at at_timestamp.

        The order is creation order. Changes made at at_timestamp itself are included.
        Without at_timestamp, use the timestamp of the latest change by any user. A later
        at_timestamp than that is allowed, and only a ttl can alter the list by then.
        Return [] for an unknown user. This method never affects later calls.
        """
        _check_str(user, "user")
        if at_timestamp is None:
            at_timestamp = self._clock.now
        else:
            _check_int(at_timestamp, "at_timestamp", 1)
        result = []
        for life in self._lives.get(user, ()):
            if life.start > at_timestamp:
                break  # the lives are in start order
            if life.exists_at(at_timestamp):
                result.append((life.task_id, life.text_at(at_timestamp)))
        return result


# ---------------------------------------------------------------------------
# Shape B: priorities, quotas and overdue reporting
# ---------------------------------------------------------------------------


class _Task:
    __slots__ = ("task_id", "sequence", "name", "priority")

    def __init__(self, task_id: str, sequence: int, name: str, priority: int) -> None:
        self.task_id = task_id
        self.sequence = sequence  # numeric, so 2 sorts before 10
        self.name = name
        self.priority = priority


class _Assignment(NamedTuple):
    """The field order is the required output order: finish, then start, then call order."""

    finish: int
    start: int
    sequence: int
    task_id: str


class _User:
    __slots__ = ("quota", "active", "overdue", "completed")

    def __init__(self, quota: int) -> None:
        self.quota = quota
        self.active: list[_Assignment] = []  # kept sorted
        self.overdue: list[_Assignment] = []  # sorted, because records only arrive in order
        self.completed: list[tuple[_Assignment, int]] = []  # with the completion time

    def expire(self, now: int) -> None:
        """Move every assignment with finish <= now from active to overdue."""
        # The one-field tuple (now + 1,) sorts after every record with finish <= now
        # and before every record with finish == now + 1.
        cut = bisect_left(self.active, (now + 1,))
        if cut:
            self.overdue.extend(self.active[:cut])
            del self.active[:cut]


class TaskManager:
    """An in-memory task manager.

    Every method takes the current timestamp first. Timestamps are positive integers
    and must not decrease from one call to the next. A method raises ValueError for a
    bad timestamp, a negative priority or quota, a finish_time below 1, or a name that is
    not a string. Such a call changes nothing.
    """

    def __init__(self) -> None:
        self._clock = _Clock()
        self._tasks: dict[str, _Task] = {}
        self._users: dict[str, _User] = {}
        self._assignment_count = 0

    # Level 1 ---------------------------------------------------------------

    def add_task(self, timestamp: int, name: str, priority: int) -> str:
        """Create a task and return its id: "task_id_1", then "task_id_2", and so on."""
        _check_str(name, "name")
        _check_int(priority, "priority", 0)
        self._clock.advance(timestamp)
        sequence = len(self._tasks) + 1  # tasks are never deleted
        task_id = f"task_id_{sequence}"
        self._tasks[task_id] = _Task(task_id, sequence, name, priority)
        return task_id

    def update_task(self, timestamp: int, task_id: str, name: str, priority: int) -> bool:
        """Replace the name and the priority. Return False if the task does not exist."""
        _check_str(name, "name")
        _check_int(priority, "priority", 0)
        self._clock.advance(timestamp)
        task = self._tasks.get(task_id)
        if task is None:
            return False
        task.name = name
        task.priority = priority
        return True

    def get_task(self, timestamp: int, task_id: str) -> str | None:
        """Return compact JSON such as {"name":"A b","priority":4}, or None if unknown."""
        self._clock.advance(timestamp)
        task = self._tasks.get(task_id)
        if task is None:
            return None
        return json.dumps(
            {"name": task.name, "priority": task.priority},
            separators=(",", ":"),
            ensure_ascii=False,
        )

    # Level 2 ---------------------------------------------------------------

    @staticmethod
    def _top_ids(tasks: Iterable[_Task], limit: int) -> list[str]:
        """The one ordering rule that search and listing share."""
        if limit <= 0:
            return []
        best = heapq.nsmallest(limit, tasks, key=lambda t: (-t.priority, t.sequence))
        return [task.task_id for task in best]

    def search_tasks(self, timestamp: int, name_filter: str, max_results: int) -> list[str]:
        """Return at most max_results ids of tasks whose name contains name_filter.

        The match is case-sensitive. The order is priority descending, then creation
        order. Return an empty list when max_results is zero or negative.
        """
        _check_str(name_filter, "name_filter")
        self._clock.advance(timestamp)
        matches = (task for task in self._tasks.values() if name_filter in task.name)
        return self._top_ids(matches, max_results)

    def list_tasks_sorted(self, timestamp: int, limit: int) -> list[str]:
        """Return at most limit ids over all tasks, in the same order as search_tasks."""
        self._clock.advance(timestamp)
        return self._top_ids(self._tasks.values(), limit)

    # Level 3 ---------------------------------------------------------------

    def _current_user(self, user_id: str) -> _User | None:
        """Look a user up and bring that user's lists up to date."""
        user = self._users.get(user_id)
        if user is not None:
            user.expire(self._clock.now)
        return user

    def add_user(self, timestamp: int, user_id: str, quota: int) -> bool:
        """Create a user who may hold quota active assignments. Return False for a duplicate."""
        _check_str(user_id, "user_id")
        _check_int(quota, "quota", 0)
        self._clock.advance(timestamp)
        if user_id in self._users:
            return False
        self._users[user_id] = _User(quota)
        return True

    def assign_task(self, timestamp: int, task_id: str, user_id: str, finish_time: int) -> bool:
        """Create an assignment that is active on [timestamp, finish_time).

        Return False, and record nothing, if the task or the user is missing, if the
        quota of the user is full, or if finish_time <= timestamp.
        """
        _check_int(finish_time, "finish_time", 1)
        self._clock.advance(timestamp)
        user = self._current_user(user_id)
        if user is None or task_id not in self._tasks:
            return False
        if finish_time <= timestamp:  # our choice, because the source leaves it open
            return False
        if len(user.active) >= user.quota:
            return False
        self._assignment_count += 1
        insort(user.active, _Assignment(finish_time, timestamp, self._assignment_count, task_id))
        return True

    def get_user_tasks(self, timestamp: int, user_id: str) -> list[str]:
        """Return the task ids of the active assignments, or [] for an unknown user.

        The order is finish time, then assignment start time, both ascending.
        """
        self._clock.advance(timestamp)
        user = self._current_user(user_id)
        return [] if user is None else [record.task_id for record in user.active]

    # Level 4 ---------------------------------------------------------------

    def complete_task(self, timestamp: int, task_id: str, user_id: str) -> bool:
        """Complete one active assignment of the task to the user and free its slot.

        If several match, complete the one that started first. Return False if the
        task, the user or a matching active assignment is missing.
        """
        self._clock.advance(timestamp)
        user = self._current_user(user_id)
        if user is None:
            return False
        matches = (i for i, record in enumerate(user.active) if record.task_id == task_id)
        # The assignment sequence grows with the start time, and it also breaks equal starts.
        index = min(matches, key=lambda i: user.active[i].sequence, default=None)
        if index is None:
            return False
        user.completed.append((user.active.pop(index), timestamp))
        return True

    def get_overdue_assignments(self, timestamp: int, user_id: str) -> list[str]:
        """Return the task id of every assignment that reached its finish time uncompleted.

        An assignment counts from finish_time <= timestamp on. A task id appears once
        for each such assignment. The order is finish time, then start time. Return []
        for an unknown user.
        """
        self._clock.advance(timestamp)
        user = self._current_user(user_id)
        return [] if user is None else [record.task_id for record in user.overdue]

    # Level 4 of the mixed run ------------------------------------------------

    def get_user_tasks_at(self, timestamp: int, user_id: str, at_timestamp: int) -> list[str]:
        """Return what get_user_tasks would have returned after the last call at at_timestamp.

        Return [] for an unknown user. Raise ValueError if at_timestamp is below 1 or
        later than timestamp.
        """
        _check_int(timestamp, "timestamp", 1)
        _check_int(at_timestamp, "at_timestamp", 1)
        if at_timestamp > timestamp:
            raise ValueError("at_timestamp must not be later than timestamp")
        self._clock.advance(timestamp)
        user = self._users.get(user_id)
        if user is None:
            return []
        # An assignment was active on [start, finish), or on [start, completion time).
        found = [r for r in user.active + user.overdue if r.start <= at_timestamp < r.finish]
        found += [r for r, end in user.completed if r.start <= at_timestamp < end]
        return [record.task_id for record in sorted(found)]
