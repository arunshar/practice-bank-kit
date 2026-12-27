"""Timed task scheduler with cancellation (a078).

The base problem is run_commands. TaskScheduler is the same idea as a live
object, BackgroundScheduler runs real callables on a thread, and
run_commands_with_cooldown adds a minimum gap between tasks of one kind.
"""

from __future__ import annotations

import heapq
import json
import math
import threading
import time
from typing import Any, Callable, Optional, Sequence

MAX_TIME = 10**18
MAX_ID_LENGTH = 100


def _check_time(value: Any, name: str) -> int:
    """Return value if it is a whole number in [0, MAX_TIME], else raise."""
    # bool is a subclass of int, so True would pass as the time 1.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if not 0 <= value <= MAX_TIME:
        raise ValueError(f"{name} must be between 0 and {MAX_TIME}")
    return value


def _check_text(value: Any, name: str) -> str:
    """Return value if it is a string of an allowed length, else raise."""
    if not isinstance(value, str) or not 1 <= len(value) <= MAX_ID_LENGTH:
        raise ValueError(f"{name} must be a string of length 1 to {MAX_ID_LENGTH}")
    return value


def _parse_command(
    command: Sequence[Any], previous_time: int, schedule_length: int
) -> tuple[str, int, str]:
    """Check the shape and the time of a command and return its first parts."""
    if not isinstance(command, (list, tuple)) or len(command) < 3:
        raise ValueError("a command must be a list with at least three items")
    name = command[0]
    lengths = {"schedule": schedule_length, "cancel": 3}
    if not isinstance(name, str) or lengths.get(name) != len(command):
        raise ValueError("unknown command or wrong number of items")
    now = _check_time(command[1], "time")
    if now <= previous_time:
        raise ValueError("command times must strictly increase")
    return name, now, _check_text(command[2], "task_id")


def run_commands(commands: Sequence[Sequence[Any]]) -> list[tuple[int, str]]:
    """Return every (execution_time, task_id) in execution order.

    A command is ["schedule", time, task_id, run_at] or
    ["cancel", time, task_id]. Raise ValueError if a command is malformed, if
    the command times do not strictly increase, if run_at is before the
    command time, or if two schedule commands use the same id.
    """
    scheduler = TaskScheduler()
    seen_ids: set[str] = set()
    executed: list[tuple[int, str]] = []
    previous_time = -1
    for command in commands:
        name, now, task_id = _parse_command(command, previous_time, 4)
        previous_time = now
        # Tasks due before now have already run when this command arrives.
        executed += scheduler._execute(now, include_now=False)
        if name == "schedule":
            if task_id in seen_ids:
                raise ValueError("task ids must be unique")
            seen_ids.add(task_id)
            scheduler.schedule(task_id, command[3])
        else:
            scheduler.cancel(task_id)
        # Tasks due exactly now run after the command, so a cancel wins.
        executed += scheduler.execute_due_tasks(now)
    executed += scheduler.execute_due_tasks(MAX_TIME)
    return executed


def run_json(text: str) -> str:
    """Return the JSON array of [execution_time, task_id] pairs.

    text is a JSON object with a "commands" array, in the format that
    run_commands accepts. Raise ValueError if text is not such an object.
    """
    try:
        data = json.loads(text)  # JSONDecodeError is a kind of ValueError.
    except RecursionError:
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(data, dict) or not isinstance(data.get("commands"), list):
        raise ValueError('the input must be an object with a "commands" array')
    return json.dumps(run_commands(data["commands"]), separators=(",", ":"))


class _TimerQueue:
    """Pending ids ordered by (time, submission number).

    The heap may hold entries for removed ids. An entry is live only when
    _live maps its id to the same submission number. The number matters: an id
    that is removed and added again must not revive its old entry.
    """

    _SLACK = 64

    def __init__(self) -> None:
        self._heap: list[tuple[float, int, str]] = []
        self._live: dict[str, int] = {}
        self._next_number = 0

    def __len__(self) -> int:
        return len(self._live)

    def __contains__(self, task_id: str) -> bool:
        return task_id in self._live

    def add(self, task_id: str, when: float) -> None:
        self._live[task_id] = self._next_number
        heapq.heappush(self._heap, (when, self._next_number, task_id))
        self._next_number += 1

    def remove(self, task_id: str) -> bool:
        if self._live.pop(task_id, None) is None:
            return False
        self._shrink()
        return True

    def first(self) -> Optional[tuple[float, str]]:
        """Return the earliest live (time, id), dropping dead entries above it."""
        while self._heap:
            when, number, task_id = self._heap[0]
            if self._live.get(task_id) == number:
                return when, task_id
            heapq.heappop(self._heap)
        return None

    def pop_first(self) -> None:
        """Remove the entry that first() has just returned."""
        _, _, task_id = heapq.heappop(self._heap)
        del self._live[task_id]
        self._shrink()

    def _shrink(self) -> None:
        # More than half of the entries are dead here, so the O(size) rebuild
        # is paid for by the removals that made them dead.
        if len(self._heap) > 2 * len(self._live) + self._SLACK:
            self._heap = [e for e in self._heap if self._live.get(e[2]) == e[1]]
            heapq.heapify(self._heap)


class TaskScheduler:
    """A scheduler whose caller supplies the current time."""

    def __init__(self) -> None:
        self._queue = _TimerQueue()
        self._now = 0

    def schedule(self, task_id: str, run_at: int) -> None:
        """Accept a task that must run at the time run_at.

        Raise ValueError if the id or the time is not valid, if a pending task
        already has this id, or if run_at is before the latest time that
        execute_due_tasks received. An id may be used again after its task has
        run or was cancelled.
        """
        _check_text(task_id, "task_id")
        _check_time(run_at, "run_at")
        if run_at < self._now:
            raise ValueError("run_at is in the past")
        if task_id in self._queue:
            raise ValueError("a pending task already has this id")
        self._queue.add(task_id, run_at)

    def cancel(self, task_id: str) -> bool:
        """Cancel a pending task and return True.

        Return False and change nothing if no pending task has this id.
        """
        return self._queue.remove(task_id)

    def execute_due_tasks(self, now: int) -> list[tuple[int, str]]:
        """Run the pending tasks that are due and return them.

        A task is due if its run_at is at most now. Return (run_at, task_id)
        pairs ordered by run_at, with ties in submission order. Raise
        ValueError if now is not valid or is before the latest time that this
        method received.
        """
        return self._execute(now, include_now=True)

    def _execute(self, now: int, include_now: bool) -> list[tuple[int, str]]:
        """Run the tasks due before now, and those due at now if include_now."""
        _check_time(now, "now")
        if now < self._now:
            raise ValueError("time must not go backward")
        self._now = now
        executed: list[tuple[int, str]] = []
        while (head := self._queue.first()) is not None:
            run_at, task_id = head
            if run_at > now or (run_at == now and not include_now):
                break
            self._queue.pop_first()
            executed.append((int(run_at), task_id))
        return executed

    def pending_count(self) -> int:
        """Return the number of tasks that have not run and are not cancelled."""
        return len(self._queue)


class BackgroundScheduler:
    """A scheduler that runs callables by itself when their time comes.

    Actions run one at a time. Use it as a context manager, or call close().
    """

    def __init__(self) -> None:
        self._queue = _TimerQueue()
        self._actions: dict[str, Callable[[], object]] = {}
        self._failures: list[tuple[str, BaseException]] = []
        self._closed = False
        self._changed = threading.Condition()
        self._worker = threading.Thread(target=self._run, daemon=True)
        self._worker.start()

    def schedule(
        self, task_id: str, delay: float, action: Callable[[], object]
    ) -> None:
        """Accept an action that must start delay seconds from now.

        The action never starts early. Raise ValueError if the id is not valid,
        if the delay is negative or not finite, or if a pending task already
        has this id. Raise RuntimeError after close().
        """
        _check_text(task_id, "task_id")
        try:
            usable = math.isfinite(delay) and delay >= 0
        except OverflowError:  # an integer too large for a float
            usable = False
        if not usable:
            raise ValueError("delay must be finite and not negative")
        with self._changed:
            if self._closed:
                raise RuntimeError("the scheduler is closed")
            if task_id in self._queue:
                raise ValueError("a pending task already has this id")
            self._queue.add(task_id, time.monotonic() + delay)
            self._actions[task_id] = action
            self._changed.notify()  # this task may now be the earliest one

    def cancel(self, task_id: str) -> bool:
        """Return True if the task was pending, and it will then never start.

        Return False if the task is unknown, cancelled, running or finished.
        """
        with self._changed:
            if not self._queue.remove(task_id):
                return False
            del self._actions[task_id]
            return True

    def failures(self) -> list[tuple[str, BaseException]]:
        """Return (task_id, exception) for each action that raised, in order."""
        with self._changed:
            return list(self._failures)

    def close(self) -> None:
        """Drop the pending tasks and wait for a running action to finish.

        A call from inside an action returns at once. Extra calls do nothing.
        """
        with self._changed:
            self._closed = True
            self._changed.notify()
        if threading.current_thread() is not self._worker:
            self._worker.join()

    def __enter__(self) -> "BackgroundScheduler":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def _next_action(self) -> Optional[tuple[str, Callable[[], object]]]:
        """Block until a task is due and claim it, or return None on close."""
        with self._changed:
            while not self._closed:
                head = self._queue.first()
                if head is None:
                    self._changed.wait()
                    continue
                when, task_id = head
                remaining = when - time.monotonic()
                if remaining <= 0:
                    self._queue.pop_first()
                    return task_id, self._actions.pop(task_id)
                # The loop checks everything again after any kind of wake-up.
                self._changed.wait(min(remaining, threading.TIMEOUT_MAX))
            return None

    def _run(self) -> None:
        while (claimed := self._next_action()) is not None:
            task_id, action = claimed
            try:
                action()  # without the lock, so an action may call schedule
            # SystemExit is not an Exception, and it would end the worker silently.
            except (Exception, SystemExit) as error:
                with self._changed:
                    self._failures.append((task_id, error))


def run_commands_with_cooldown(
    commands: Sequence[Sequence[Any]], cooldown: int
) -> list[tuple[int, str]]:
    """Return every (start_time, task_id) in execution order.

    A command is ["schedule", time, task_id, run_at, kind] or
    ["cancel", time, task_id]. Two tasks of the same kind must start at least
    cooldown time units apart, so a task may start later than its run_at.
    Whenever a kind is free, its waiting task with the smallest run_at starts,
    with ties in submission order. Tasks that start at the same instant are
    listed by run_at and then by submission order. A cancel at time t stops
    any task that has not started before t. Raise ValueError for the same
    reasons as run_commands, or if the kind or the cooldown is not valid.
    """
    _check_time(cooldown, "cooldown")
    Key = tuple[int, int, int, str]  # start, run_at, submission number, kind
    waiting: dict[str, list[tuple[int, int, str]]] = {}  # one heap per kind
    free_at: dict[str, int] = {}
    announced: dict[str, Key] = {}  # the one valid agenda entry of each kind
    agenda: list[Key] = []
    active: set[str] = set()
    seen_ids: set[str] = set()
    executed: list[tuple[int, str]] = []

    def announce(kind: str) -> None:
        """Put the next start of this kind on the agenda, if it has a task."""
        heap = waiting[kind]
        while heap and heap[0][2] not in active:
            heapq.heappop(heap)
        if not heap:
            announced.pop(kind, None)
            return
        run_at, number, _ = heap[0]
        key = (max(run_at, free_at.get(kind, 0)), run_at, number, kind)
        if announced.get(kind) != key:
            announced[kind] = key
            heapq.heappush(agenda, key)

    def run_until(limit: Optional[int]) -> None:
        """Start every task whose start time is at most limit."""
        while agenda and (limit is None or agenda[0][0] <= limit):
            key = heapq.heappop(agenda)
            start, _, _, kind = key
            if announced.get(kind) != key:
                continue  # a newer entry replaced this one
            task_id = waiting[kind][0][2]
            if task_id in active:
                heapq.heappop(waiting[kind])
                active.remove(task_id)
                executed.append((start, task_id))
                free_at[kind] = start + cooldown
            del announced[kind]
            announce(kind)

    previous_time = -1
    for number, command in enumerate(commands):
        name, now, task_id = _parse_command(command, previous_time, 5)
        previous_time = now
        run_until(now - 1)  # times are integers
        if name == "schedule":
            run_at = _check_time(command[3], "run_at")
            kind = _check_text(command[4], "kind")
            if run_at < now:
                raise ValueError("run_at is in the past")
            if task_id in seen_ids:
                raise ValueError("task ids must be unique")
            seen_ids.add(task_id)
            active.add(task_id)
            heapq.heappush(waiting.setdefault(kind, []), (run_at, number, task_id))
            announce(kind)
        else:
            active.discard(task_id)
        run_until(now)
    run_until(None)
    return executed
