"""In-memory task manager with quotas, expiring assignments and overdue history.

TaskManager implements the four levels of the main problem.
TaskQuerySystem implements the variant with expiring tasks and past assignment counts.
Expired records are processed lazily, on the next call that needs them.
"""

from __future__ import annotations

import heapq
import json
from bisect import bisect_right, insort
from dataclasses import dataclass, field
from typing import Iterable


def _require_int(value: object, name: str, minimum: int) -> None:
    """Raise ValueError unless value is a real int that is at least minimum."""
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}, got {value!r}")


def _require_str(value: object, name: str) -> None:
    """Raise ValueError unless value is a string."""
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string, got {value!r}")


class _Clock:
    """Tracks the latest accepted timestamp."""

    def __init__(self) -> None:
        self.now = 0

    def advance(self, timestamp: int) -> None:
        _require_int(timestamp, "timestamp", 1)
        if timestamp < self.now:
            raise ValueError(f"timestamp {timestamp} is before the current time {self.now}")
        self.now = timestamp


@dataclass
class _Task:
    number: int
    name: str
    priority: int

    @property
    def task_id(self) -> str:
        return f"task_id_{self.number}"


@dataclass(frozen=True, order=True)
class _Assignment:
    """One assignment. Instances sort by finish time, then start time, then call order."""

    finish: int
    start: int
    sequence: int
    task_id: str


@dataclass
class _User:
    quota: int
    active: list[_Assignment] = field(default_factory=list)
    overdue: list[_Assignment] = field(default_factory=list)

    def expire(self, now: int) -> None:
        """Move assignments that have reached their finish time to the overdue list."""
        expired = 0
        while expired < len(self.active) and self.active[expired].finish <= now:
            expired += 1
        if expired:
            self.overdue.extend(self.active[:expired])
            del self.active[:expired]


class TaskManager:
    """An in-memory task manager.

    Every method takes the current timestamp first, and timestamps must not decrease.
    Invalid arguments raise ValueError, and such a call changes nothing.
    """

    def __init__(self) -> None:
        self._clock = _Clock()
        self._tasks: dict[str, _Task] = {}
        self._users: dict[str, _User] = {}
        self._next_sequence = 1

    def add_task(self, timestamp: int, name: str, priority: int) -> str:
        """Create a task and return its id."""
        _require_str(name, "name")
        _require_int(priority, "priority", 0)
        self._clock.advance(timestamp)
        task = _Task(len(self._tasks) + 1, name, priority)
        self._tasks[task.task_id] = task
        return task.task_id

    def update_task(self, timestamp: int, task_id: str, name: str, priority: int) -> bool:
        """Overwrite the name and priority. Return False for an unknown task."""
        _require_str(name, "name")
        _require_int(priority, "priority", 0)
        self._clock.advance(timestamp)
        task = self._tasks.get(task_id)
        if task is None:
            return False
        task.name = name
        task.priority = priority
        return True

    def get_task(self, timestamp: int, task_id: str) -> str | None:
        """Return the task as compact JSON, or None for an unknown task."""
        self._clock.advance(timestamp)
        task = self._tasks.get(task_id)
        if task is None:
            return None
        payload = {"name": task.name, "priority": task.priority}
        return json.dumps(payload, separators=(",", ":"), ensure_ascii=False)

    @staticmethod
    def _ranked(tasks: Iterable[_Task], limit: int) -> list[str]:
        """Return up to limit ids, highest priority first and oldest first among equals."""
        if limit <= 0:
            return []
        top = heapq.nsmallest(limit, tasks, key=lambda task: (-task.priority, task.number))
        return [task.task_id for task in top]

    def search_tasks(self, timestamp: int, name_filter: str, max_results: int) -> list[str]:
        """Return up to max_results ids of tasks whose name contains name_filter."""
        _require_str(name_filter, "name_filter")
        self._clock.advance(timestamp)
        matches = [task for task in self._tasks.values() if name_filter in task.name]
        return self._ranked(matches, max_results)

    def list_tasks_sorted(self, timestamp: int, limit: int) -> list[str]:
        """Return up to limit ids over all tasks, in ranking order."""
        self._clock.advance(timestamp)
        return self._ranked(self._tasks.values(), limit)

    def _refreshed_user(self, user_id: str) -> _User | None:
        """Return the user with expired assignments already moved, or None if unknown."""
        user = self._users.get(user_id)
        if user is not None:
            user.expire(self._clock.now)
        return user

    def add_user(self, timestamp: int, user_id: str, quota: int) -> bool:
        """Register a user. Return False if the user already exists."""
        _require_str(user_id, "user_id")
        _require_int(quota, "quota", 0)
        self._clock.advance(timestamp)
        if user_id in self._users:
            return False
        self._users[user_id] = _User(quota)
        return True

    def assign_task(self, timestamp: int, task_id: str, user_id: str, finish_time: int) -> bool:
        """Start an assignment that is active on [timestamp, finish_time).

        Return False if the task or user is unknown, the user has no free slot, or
        finish_time is not after timestamp.
        """
        _require_int(finish_time, "finish_time", 1)
        self._clock.advance(timestamp)
        user = self._refreshed_user(user_id)
        if user is None or task_id not in self._tasks or finish_time <= timestamp:
            return False
        if len(user.active) >= user.quota:
            return False
        insort(user.active, _Assignment(finish_time, timestamp, self._next_sequence, task_id))
        self._next_sequence += 1
        return True

    def get_user_tasks(self, timestamp: int, user_id: str) -> list[str]:
        """Return the task ids of active assignments by finish time, then start time."""
        self._clock.advance(timestamp)
        user = self._refreshed_user(user_id)
        if user is None:
            return []
        return [assignment.task_id for assignment in user.active]

    def complete_task(self, timestamp: int, task_id: str, user_id: str) -> bool:
        """Complete the user's first active assignment of the task and free its slot.

        Return False if there is no matching active assignment.
        """
        self._clock.advance(timestamp)
        user = self._refreshed_user(user_id)
        if user is None:
            return False
        for index, assignment in enumerate(user.active):
            if assignment.task_id == task_id:
                del user.active[index]
                return True
        return False

    def get_overdue_assignments(self, timestamp: int, user_id: str) -> list[str]:
        """Return the task ids of assignments that reached their finish time uncompleted."""
        self._clock.advance(timestamp)
        user = self._refreshed_user(user_id)
        if user is None:
            return []
        return [assignment.task_id for assignment in user.overdue]


@dataclass
class _QueryTask:
    description: str
    priority: int
    sequence: int
    assignees: set[str] = field(default_factory=set)


class _QueryUser:
    """A user with a quota and a log of every change to the number of tasks held."""

    def __init__(self, quota: int) -> None:
        self.quota = quota
        self.held = 0
        self._times: list[int] = []
        self._counts: list[int] = []

    def record(self, when: int, delta: int) -> None:
        """Apply a change to the held count and log the new value."""
        self.held += delta
        self._times.append(when)
        self._counts.append(self.held)

    def held_at(self, when: int) -> int:
        """Return the held count after all changes up to and including when."""
        index = bisect_right(self._times, when)
        return self._counts[index - 1] if index else 0


class TaskQuerySystem:
    """A task store with whole-task expiry and queries over past assignment counts.

    Timestamps and invalid arguments follow the same rules as in TaskManager. A task
    with an expires_at value exists on [creation time, expires_at).
    """

    def __init__(self) -> None:
        self._clock = _Clock()
        self._tasks: dict[str, _QueryTask] = {}
        self._users: dict[str, _QueryUser] = {}
        self._expiry_heap: list[tuple[int, int, str]] = []
        self._next_sequence = 1

    def _advance(self, timestamp: int) -> None:
        """Move the clock forward and remove the tasks that have expired."""
        self._clock.advance(timestamp)
        while self._expiry_heap and self._expiry_heap[0][0] <= timestamp:
            _, sequence, task_id = heapq.heappop(self._expiry_heap)
            task = self._tasks.get(task_id)
            if task is not None and task.sequence == sequence:
                self._remove(task_id, timestamp)

    def _remove(self, task_id: str, when: int) -> None:
        """Remove a task and free one slot for each assignee."""
        task = self._tasks.pop(task_id)
        for user_id in task.assignees:
            self._users[user_id].record(when, -1)

    def create_task(
        self,
        timestamp: int,
        task_id: str,
        description: str,
        priority: int = 0,
        expires_at: int | None = None,
    ) -> bool:
        """Create a task. Return False if the id is in use or expires_at is not in the future."""
        _require_str(task_id, "task_id")
        _require_str(description, "description")
        _require_int(priority, "priority", 0)
        if expires_at is not None:
            _require_int(expires_at, "expires_at", 1)
        self._advance(timestamp)
        if task_id in self._tasks:
            return False
        if expires_at is not None and expires_at <= timestamp:
            return False
        sequence = self._next_sequence
        self._next_sequence += 1
        self._tasks[task_id] = _QueryTask(description, priority, sequence)
        if expires_at is not None:
            heapq.heappush(self._expiry_heap, (expires_at, sequence, task_id))
        return True

    def get_task(self, timestamp: int, task_id: str) -> str | None:
        """Return the description, or None for an unknown task."""
        self._advance(timestamp)
        task = self._tasks.get(task_id)
        return task.description if task is not None else None

    def update_task(self, timestamp: int, task_id: str, description: str) -> bool:
        """Overwrite the description. Return False for an unknown task."""
        _require_str(description, "description")
        self._advance(timestamp)
        task = self._tasks.get(task_id)
        if task is None:
            return False
        task.description = description
        return True

    def delete_task(self, timestamp: int, task_id: str) -> bool:
        """Delete a task and free its slots. Return False for an unknown task."""
        self._advance(timestamp)
        if task_id not in self._tasks:
            return False
        self._remove(task_id, timestamp)
        return True

    def set_priority(self, timestamp: int, task_id: str, priority: int) -> bool:
        """Set the priority. Return False for an unknown task."""
        _require_int(priority, "priority", 0)
        self._advance(timestamp)
        task = self._tasks.get(task_id)
        if task is None:
            return False
        task.priority = priority
        return True

    def list_tasks(self, timestamp: int) -> list[str]:
        """Return all live ids, highest priority first and earliest created first among equals."""
        self._advance(timestamp)
        ranked = sorted(
            self._tasks.items(), key=lambda item: (-item[1].priority, item[1].sequence)
        )
        return [task_id for task_id, _ in ranked]

    def add_user(self, timestamp: int, user_id: str, quota: int) -> bool:
        """Register a user. Return False if the user already exists."""
        _require_str(user_id, "user_id")
        _require_int(quota, "quota", 0)
        self._advance(timestamp)
        if user_id in self._users:
            return False
        self._users[user_id] = _QueryUser(quota)
        return True

    def assign_task(self, timestamp: int, task_id: str, user_id: str) -> bool:
        """Assign a task to a user who has a free slot and does not hold it yet."""
        self._advance(timestamp)
        task = self._tasks.get(task_id)
        user = self._users.get(user_id)
        if task is None or user is None:
            return False
        if user_id in task.assignees or user.held >= user.quota:
            return False
        task.assignees.add(user_id)
        user.record(timestamp, 1)
        return True

    def unassign_task(self, timestamp: int, task_id: str, user_id: str) -> bool:
        """Take a task away from a user. Return False if the user does not hold it."""
        self._advance(timestamp)
        task = self._tasks.get(task_id)
        if task is None or user_id not in task.assignees:
            return False
        task.assignees.remove(user_id)
        self._users[user_id].record(timestamp, -1)
        return True

    def assigned_count_at(self, timestamp: int, user_id: str, past_time: int) -> int | None:
        """Return how many tasks the user held at past_time, or None for an unknown user.

        Raise ValueError if past_time is later than timestamp.
        """
        _require_int(past_time, "past_time", 1)
        self._advance(timestamp)
        if past_time > timestamp:
            raise ValueError("past_time must not be later than timestamp")
        user = self._users.get(user_id)
        return None if user is None else user.held_at(past_time)
