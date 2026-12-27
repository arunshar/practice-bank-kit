"""Task manager with quotas, expiring assignments and overdue history.

TaskManager covers the four levels of the reported assessment.
TaskQuerySystem covers the variant from the senior assessment report.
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
# Base problem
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
    __slots__ = ("quota", "active", "overdue")

    def __init__(self, quota: int) -> None:
        self.quota = quota
        self.active: list[_Assignment] = []  # kept sorted
        self.overdue: list[_Assignment] = []  # sorted, because records only arrive in order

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
        del user.active[index]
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


# ---------------------------------------------------------------------------
# Variant: task query system from the senior assessment report
# ---------------------------------------------------------------------------


class _QueryTask:
    __slots__ = ("description", "priority", "created", "sequence", "expires_at", "assignees")

    def __init__(
        self, description: str, priority: int, created: int, sequence: int, expires_at: int | None
    ) -> None:
        self.description = description
        self.priority = priority
        self.created = created
        self.sequence = sequence
        self.expires_at = expires_at
        self.assignees: set[str] = set()


class _QueryUser:
    __slots__ = ("quota", "count", "log_times", "log_counts")

    def __init__(self, quota: int, now: int) -> None:
        self.quota = quota
        self.count = 0
        self.log_times = [now]  # never decreases
        self.log_counts = [0]  # log_counts[i] is the count from log_times[i] on

    def change(self, when: int, delta: int) -> None:
        self.count += delta
        self.log_times.append(when)
        self.log_counts.append(self.count)


class TaskQuerySystem:
    """A task store in which whole tasks expire and past assignment counts can be read.

    Every method takes the current timestamp first, with the same rules as TaskManager.
    A task with an expires_at time exists on [creation time, expires_at). After that,
    every method treats it as deleted.
    """

    def __init__(self) -> None:
        self._clock = _Clock()
        self._tasks: dict[str, _QueryTask] = {}
        self._users: dict[str, _QueryUser] = {}
        self._expirations: list[tuple[int, int, str]] = []  # heap of (expires_at, sequence, id)
        self._task_count = 0

    def _advance(self, timestamp: int) -> None:
        """Move the clock and remove every task that has expired by then."""
        self._clock.advance(timestamp)
        while self._expirations and self._expirations[0][0] <= timestamp:
            expires_at, sequence, task_id = heapq.heappop(self._expirations)
            task = self._tasks.get(task_id)
            # The id may have been deleted, or deleted and then used again.
            if task is not None and task.sequence == sequence:
                self._remove(task_id, expires_at)  # the slot was free from expires_at on

    def _remove(self, task_id: str, when: int) -> None:
        task = self._tasks.pop(task_id)
        for user_id in task.assignees:
            self._users[user_id].change(when, -1)

    def create_task(
        self,
        timestamp: int,
        task_id: str,
        description: str,
        priority: int = 0,
        expires_at: int | None = None,
    ) -> bool:
        """Create a task. Return False if the id exists or if expires_at <= timestamp."""
        _check_str(task_id, "task_id")
        _check_str(description, "description")
        _check_int(priority, "priority", 0)
        if expires_at is not None:
            _check_int(expires_at, "expires_at", 1)
        self._advance(timestamp)
        if task_id in self._tasks or (expires_at is not None and expires_at <= timestamp):
            return False
        self._task_count += 1
        self._tasks[task_id] = _QueryTask(
            description, priority, timestamp, self._task_count, expires_at
        )
        if expires_at is not None:
            heapq.heappush(self._expirations, (expires_at, self._task_count, task_id))
        return True

    def get_task(self, timestamp: int, task_id: str) -> str | None:
        """Return the description, or None if the task does not exist."""
        self._advance(timestamp)
        task = self._tasks.get(task_id)
        return None if task is None else task.description

    def update_task(self, timestamp: int, task_id: str, description: str) -> bool:
        """Replace the description. Return False if the task does not exist."""
        _check_str(description, "description")
        self._advance(timestamp)
        if task_id not in self._tasks:
            return False
        self._tasks[task_id].description = description
        return True

    def delete_task(self, timestamp: int, task_id: str) -> bool:
        """Delete the task and free the slot of each assignee. Return False if missing."""
        self._advance(timestamp)
        if task_id not in self._tasks:
            return False
        self._remove(task_id, timestamp)
        return True

    def set_priority(self, timestamp: int, task_id: str, priority: int) -> bool:
        """Set the priority. Return False if the task does not exist."""
        _check_int(priority, "priority", 0)
        self._advance(timestamp)
        if task_id not in self._tasks:
            return False
        self._tasks[task_id].priority = priority
        return True

    def list_tasks(self, timestamp: int) -> list[str]:
        """Return all task ids by priority descending, then by creation, earliest first."""
        self._advance(timestamp)
        return sorted(
            self._tasks, key=lambda i: (-self._tasks[i].priority, self._tasks[i].sequence)
        )

    def add_user(self, timestamp: int, user_id: str, quota: int) -> bool:
        """Create a user who may hold quota tasks at once. Return False for a duplicate."""
        _check_str(user_id, "user_id")
        _check_int(quota, "quota", 0)
        self._advance(timestamp)
        if user_id in self._users:
            return False
        self._users[user_id] = _QueryUser(quota, timestamp)
        return True

    def assign_task(self, timestamp: int, task_id: str, user_id: str) -> bool:
        """Assign the task to the user.

        Return False if either one is missing, if the user already has this task, or if
        the quota is full.
        """
        self._advance(timestamp)
        task = self._tasks.get(task_id)
        user = self._users.get(user_id)
        if task is None or user is None or user_id in task.assignees or user.count >= user.quota:
            return False
        task.assignees.add(user_id)
        user.change(timestamp, 1)
        return True

    def unassign_task(self, timestamp: int, task_id: str, user_id: str) -> bool:
        """Take the task away from the user. Return False if it was not assigned."""
        self._advance(timestamp)
        task = self._tasks.get(task_id)
        if task is None or user_id not in task.assignees:
            return False
        task.assignees.remove(user_id)
        self._users[user_id].change(timestamp, -1)
        return True

    def assigned_count_at(self, timestamp: int, user_id: str, past_time: int) -> int | None:
        """Return how many tasks the user held at past_time, after all changes at that time.

        Return 0 for a time before the user was added, and None for an unknown user.
        Raise ValueError if past_time is later than timestamp.
        """
        _check_int(past_time, "past_time", 1)
        _check_int(timestamp, "timestamp", 1)
        if past_time > timestamp:
            raise ValueError("past_time must not be later than timestamp")
        self._advance(timestamp)
        user = self._users.get(user_id)
        if user is None:
            return None
        index = bisect_right(user.log_times, past_time) - 1
        return 0 if index < 0 else user.log_counts[index]
