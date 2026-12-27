"""In-memory task manager with priorities, user quotas and assignments that expire."""

from __future__ import annotations

import heapq
import json
import re
import shlex
from bisect import bisect_left, insort
from typing import Iterable, NamedTuple, Union

UserId = Union[str, int]


class Task(NamedTuple):
    """The stored fields of one task."""

    name: str
    priority: int


class _Assignment(NamedTuple):
    """One uncompleted assignment. The records of a user are kept sorted by this field order."""

    end: int  # the first moment at which the assignment is expired
    start: int
    sequence: int  # the number of the assign call, which is unique
    task_id: int


class _User:
    __slots__ = ("quota", "assignments")

    def __init__(self, quota: int) -> None:
        self.quota = quota
        self.assignments: list[_Assignment] = []  # uncompleted only, sorted


def _check_int(value: object, name: str, minimum: int | None = None) -> None:
    """Reject everything but an int of at least `minimum`. A bool is not a number here."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if minimum is not None and value < minimum:
        raise ValueError(f"{name} must be at least {minimum}, got {value}")


def _check_str(value: object, name: str) -> None:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string, got {value!r}")


def _check_user_id(value: object) -> None:
    if not isinstance(value, str):
        _check_int(value, "user_id")


def _start_order(record: _Assignment) -> tuple[int, int]:
    """The one order for listings and for completion: earliest start, then earliest call."""
    return record.start, record.sequence


class TaskManager:
    """An in-memory task manager.

    An uncompleted assignment is active at time t when t < start_time + ttl, and it is
    expired from start_time + ttl on. With require_started=True, it is active only when
    start_time <= t also holds. Times may come in any order from call to call.

    A method raises ValueError, and changes nothing, for an argument of the wrong type,
    a negative quota or a ttl below 1.
    """

    def __init__(self, require_started: bool = False) -> None:
        self._require_started = require_started
        self._tasks: dict[int, Task] = {}
        self._users: dict[UserId, _User] = {}
        self._assign_calls = 0

    # Level 1 ---------------------------------------------------------------

    def create_task(self, task_id: int, name: str, priority: int) -> bool:
        """Create a task. Return False, and change nothing, if the id is already in use."""
        self._check_task(task_id, name, priority)
        if task_id in self._tasks:
            return False
        self._store_task(task_id, Task(name, priority))
        return True

    def get_task(self, task_id: int) -> Task | None:
        """Return the task as Task(name, priority), or None if the id is unknown."""
        _check_int(task_id, "task_id")
        return self._tasks.get(task_id)

    def update_task(self, task_id: int, name: str, priority: int) -> bool:
        """Replace the name and the priority. Return False if the id is unknown."""
        self._check_task(task_id, name, priority)
        if task_id not in self._tasks:
            return False
        self._store_task(task_id, Task(name, priority))
        return True

    @staticmethod
    def _check_task(task_id: int, name: str, priority: int) -> None:
        _check_int(task_id, "task_id")
        _check_str(name, "name")
        _check_int(priority, "priority")

    def _store_task(self, task_id: int, task: Task) -> None:
        """The only place that writes a task, so a subclass can keep extra data in step."""
        self._tasks[task_id] = task

    # Level 2 ---------------------------------------------------------------

    def list_top_n_tasks_by_priority(self, n: int) -> list[int]:
        """Return up to n task ids, highest priority first and smaller id first on a tie.

        Return an empty list when n is zero or negative.
        """
        # Every name contains the empty string, so this is the same query without a filter.
        return self._list_top(n, "")

    def list_top_n_tasks_by_priority_with_substring(self, n: int, substring: str) -> list[int]:
        """Do the same for the tasks whose name contains substring, with case respected."""
        return self._list_top(n, substring)

    def _list_top(self, n: int, substring: str) -> list[int]:
        """The one place that answers both listings, so a subclass can replace it."""
        _check_int(n, "n")
        _check_str(substring, "substring")
        if n <= 0:
            return []
        keys = (
            (-task.priority, task_id)
            for task_id, task in self._tasks.items()
            if substring in task.name
        )
        return [task_id for _, task_id in heapq.nsmallest(n, keys)]

    # Level 3 ---------------------------------------------------------------

    def add_user(self, user_id: UserId, quota: int) -> bool:
        """Add a user who may hold quota active assignments. Return False for a used id."""
        _check_user_id(user_id)
        _check_int(quota, "quota", 0)
        if user_id in self._users:
            return False
        self._users[user_id] = _User(quota)
        return True

    def assign_task(self, user_id: UserId, task_id: int, start_time: int, ttl: int) -> bool:
        """Record a new assignment of the task to the user.

        Return False, and record nothing, if the user or the task is unknown, or if the
        user already has quota active assignments at start_time.
        """
        _check_user_id(user_id)
        _check_int(task_id, "task_id")
        _check_int(start_time, "start_time")
        _check_int(ttl, "ttl", 1)
        user = self._users.get(user_id)
        if user is None or task_id not in self._tasks:
            return False
        if len(self._active(user, start_time)) >= user.quota:
            return False
        self._assign_calls += 1
        record = _Assignment(start_time + ttl, start_time, self._assign_calls, task_id)
        insort(user.assignments, record)
        return True

    def list_active_tasks(self, user_id: UserId, time: int) -> list[int]:
        """Return the task id of every assignment of the user that is active at time.

        The order is start time, then the order of the assign calls. A task id appears
        once for each active assignment. Return an empty list for an unknown user.
        """
        user = self._find_user(user_id, time)
        return [] if user is None else self._ids(self._active(user, time))

    def _find_user(self, user_id: UserId, time: int) -> _User | None:
        _check_user_id(user_id)
        _check_int(time, "time")
        return self._users.get(user_id)

    @staticmethod
    def _first_unexpired(user: _User, time: int) -> int:
        """Return how many records have end <= time. They are the front of the list."""
        # The one-field tuple (time + 1,) sorts after every record with end <= time
        # and before every record with end == time + 1.
        return bisect_left(user.assignments, (time + 1,))

    def _active(self, user: _User, time: int) -> list[_Assignment]:
        records = user.assignments[self._first_unexpired(user, time):]
        if self._require_started:
            records = [record for record in records if record.start <= time]
        return records

    @staticmethod
    def _ids(records: Iterable[_Assignment]) -> list[int]:
        return [record.task_id for record in sorted(records, key=_start_order)]

    # Level 4 ---------------------------------------------------------------

    def complete_task(self, user_id: UserId, task_id: int, time: int) -> bool:
        """Complete one assignment of the task that the user has active at time.

        If several are active, complete the one with the earliest start time, and the
        earliest assign call on a tie. Return False if there is none.
        """
        _check_int(task_id, "task_id")
        user = self._find_user(user_id, time)
        if user is None:
            return False
        matches = (record for record in self._active(user, time) if record.task_id == task_id)
        record = min(matches, key=_start_order, default=None)
        if record is None:
            return False
        # Records are unique, so the search finds exactly this one.
        del user.assignments[bisect_left(user.assignments, record)]
        return True

    def list_expired_tasks(self, user_id: UserId, time: int) -> list[int]:
        """Return the task id of every uncompleted assignment that is expired at time.

        The order and the treatment of repeats and unknown users are the same as in
        list_active_tasks.
        """
        user = self._find_user(user_id, time)
        if user is None:
            return []
        return self._ids(user.assignments[: self._first_unexpired(user, time)])


class FrequentListingTaskManager(TaskManager):
    """The same behavior as TaskManager, for a workload with very many listing calls."""

    def __init__(self, require_started: bool = False) -> None:
        super().__init__(require_started)
        self._ranking: list[tuple[int, int]] = []  # (-priority, task id), kept sorted

    def _store_task(self, task_id: int, task: Task) -> None:
        old = self._tasks.get(task_id)
        if old is not None:
            del self._ranking[bisect_left(self._ranking, (-old.priority, task_id))]
        insort(self._ranking, (-task.priority, task_id))
        super()._store_task(task_id, task)

    def _list_top(self, n: int, substring: str) -> list[int]:
        """Return the same list as TaskManager does."""
        _check_int(n, "n")
        _check_str(substring, "substring")
        if n <= 0:
            return []
        if not substring:
            return [task_id for _, task_id in self._ranking[:n]]
        result = []
        for _, task_id in self._ranking:
            if substring in self._tasks[task_id].name:
                result.append(task_id)
                if len(result) == n:
                    break
        return result


# Command processor ---------------------------------------------------------

_INTEGER = re.compile(r"-?[0-9]+")  # the ten ASCII digits only

# Command name -> (method name, the type of each argument)
_COMMANDS = {
    "createTask": ("create_task", (int, str, int)),
    "getTask": ("get_task", (int,)),
    "updateTask": ("update_task", (int, str, int)),
    "listTopNTasksByPriority": ("list_top_n_tasks_by_priority", (int,)),
    "listTopNTasksByPriorityWithSubstring": (
        "list_top_n_tasks_by_priority_with_substring",
        (int, str),
    ),
    "addUser": ("add_user", (str, int)),
    "assignTask": ("assign_task", (str, int, int, int)),
    "listActiveTasks": ("list_active_tasks", (str, int)),
    "completeTask": ("complete_task", (str, int, int)),
    "listExpiredTasks": ("list_expired_tasks", (str, int)),
}


def _parse_argument(text: str, kind: type) -> UserId:
    if kind is str:
        return text
    if not _INTEGER.fullmatch(text):
        raise ValueError(f"{text!r} is not an integer")
    return int(text)


def run_commands(lines: Iterable[str], manager: TaskManager | None = None) -> list[str]:
    """Run one command per line and return one line of compact JSON for each command.

    A line holds a command name and its arguments, separated by spaces. Quotes hold a
    text argument with spaces together. A user id is text. Blank lines give no output.
    Raise ValueError, with the line number, for a line that is not a valid command.
    Without a manager, start from an empty TaskManager.
    """
    if manager is None:
        manager = TaskManager()
    output = []
    for number, line in enumerate(lines, start=1):
        try:
            words = shlex.split(line)
            if not words:
                continue
            command, *arguments = words
            if command not in _COMMANDS:
                raise ValueError(f"unknown command {command!r}")
            method, kinds = _COMMANDS[command]
            if len(arguments) != len(kinds):
                raise ValueError(f"{command} takes {len(kinds)} arguments")
            values = [_parse_argument(text, kind) for text, kind in zip(arguments, kinds)]
            result = getattr(manager, method)(*values)
        except ValueError as error:
            raise ValueError(f"line {number}: {error}") from error
        if isinstance(result, Task):
            result = result._asdict()
        output.append(json.dumps(result, separators=(",", ":"), ensure_ascii=False))
    return output


if __name__ == "__main__":
    import sys

    for answer in run_commands(sys.stdin):
        print(answer)
