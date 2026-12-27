"""c043: round-robin task scheduler, with four variants."""

from __future__ import annotations

from collections import OrderedDict, deque
from typing import Mapping, NamedTuple, Optional, Sequence


class Task(NamedTuple):
    """One task: its name, its arrival time and the processor time it needs."""

    name: str
    arrival: int
    burst: int


class Slice(NamedTuple):
    """One turn: the task that ran, and the start and end time of the turn."""

    name: str
    start: int
    end: int


class Metrics(NamedTuple):
    """Completion, turnaround, waiting and response time of one task."""

    completion: int
    turnaround: int
    waiting: int
    response: int


def _check_int(value: object, low: int, label: str) -> None:
    # bool is a subclass of int, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise ValueError(f"{label} must be an integer of at least {low}")


def _check_name(name: object) -> None:
    if not isinstance(name, str):
        raise ValueError("a task name must be a string")


def _check_tasks(tasks: Sequence[Task]) -> None:
    seen: set[str] = set()
    for name, arrival, burst in tasks:
        _check_name(name)
        if name in seen:
            raise ValueError(f"repeated task name: {name!r}")
        seen.add(name)
        _check_int(arrival, 0, "arrival")
        _check_int(burst, 1, "burst")


def _simulate(
    tasks: Sequence[Task],
    quantum: int,
    switch_cost: int = 0,
    weights: Optional[Mapping[str, int]] = None,
) -> list[Slice]:
    """Shared loop. The inputs are already validated."""
    # sorted() is stable, so tasks with equal arrival times keep input order.
    pending = sorted(tasks, key=lambda task: task[1])
    next_pending = 0
    ready: deque[tuple[str, int]] = deque()  # (name, time still needed)
    slices: list[Slice] = []
    now = 0
    last_name: Optional[str] = None

    while ready or next_pending < len(pending):
        if not ready:
            # Nothing can run, so jump over the idle gap in one step.
            now = max(now, pending[next_pending][1])
            while next_pending < len(pending) and pending[next_pending][1] <= now:
                name, _, burst = pending[next_pending]
                ready.append((name, burst))
                next_pending += 1

        name, remaining = ready.popleft()
        if last_name is not None and last_name != name:
            now += switch_cost
        limit = quantum if weights is None else quantum * weights[name]
        used = min(limit, remaining)
        slices.append(Slice(name, now, now + used))
        now += used
        remaining -= used
        last_name = name

        # Admit arrivals up to and including `now` BEFORE the unfinished task
        # goes back. This order is the tie rule.
        while next_pending < len(pending) and pending[next_pending][1] <= now:
            new_name, _, burst = pending[next_pending]
            ready.append((new_name, burst))
            next_pending += 1
        if remaining:
            ready.append((name, remaining))
    return slices


def round_robin(tasks: Sequence[Task], quantum: int) -> list[Slice]:
    """Return every turn in the order it ran.

    A task that arrives exactly when a turn ends goes ahead of the task whose
    turn ended. Raise ValueError on bad input.
    """
    _check_int(quantum, 1, "quantum")
    _check_tasks(tasks)
    return _simulate(tasks, quantum)


def task_metrics(tasks: Sequence[Task], quantum: int) -> dict[str, Metrics]:
    """Return the Metrics of each task, keyed by name, in input order.

    Raise ValueError on bad input.
    """
    first_start: dict[str, int] = {}
    completion: dict[str, int] = {}
    for name, start, end in round_robin(tasks, quantum):
        first_start.setdefault(name, start)
        completion[name] = end  # the last write is the final turn
    result: dict[str, Metrics] = {}
    for name, arrival, burst in tasks:
        turnaround = completion[name] - arrival
        result[name] = Metrics(
            completion[name],
            turnaround,
            turnaround - burst,
            first_start[name] - arrival,
        )
    return result


def round_robin_with_switch_cost(
    tasks: Sequence[Task], quantum: int, switch_cost: int
) -> list[Slice]:
    """Return the turns when a change to a different task takes switch_cost.

    The first turn is free. Raise ValueError on bad input.
    """
    _check_int(quantum, 1, "quantum")
    _check_int(switch_cost, 0, "switch_cost")
    _check_tasks(tasks)
    return _simulate(tasks, quantum, switch_cost=switch_cost)


def weighted_round_robin(
    tasks: Sequence[Task], quantum: int, weights: Mapping[str, int]
) -> list[Slice]:
    """Return the turns when a task may use weight * quantum in one turn.

    The names in weights must match the task names exactly. Raise ValueError
    on bad input.
    """
    _check_int(quantum, 1, "quantum")
    _check_tasks(tasks)
    if set(weights) != {task[0] for task in tasks}:
        raise ValueError("weights must name every task and nothing else")
    for weight in weights.values():
        _check_int(weight, 1, "weight")
    return _simulate(tasks, quantum, weights=weights)


class RoundRobinScheduler:
    """A scheduler that accepts and cancels tasks between turns.

    It is meant for one thread. Raise ValueError if quantum is not an integer
    of at least 1.
    """

    def __init__(self, quantum: int) -> None:
        _check_int(quantum, 1, "quantum")
        self._quantum = quantum
        self._now = 0
        # Key order is the waiting order. Removal by name takes O(1).
        self._ready: OrderedDict[str, int] = OrderedDict()

    @property
    def now(self) -> int:
        """Return the current time, which is the total time run so far."""
        return self._now

    def __len__(self) -> int:
        """Return the number of unfinished tasks."""
        return len(self._ready)

    def submit(self, name: str, burst: int) -> None:
        """Add a task behind every waiting task.

        Raise ValueError if the name is already waiting or the input is bad.
        """
        _check_name(name)
        _check_int(burst, 1, "burst")
        if name in self._ready:
            raise ValueError(f"task is already waiting: {name!r}")
        self._ready[name] = burst

    def cancel(self, name: str) -> bool:
        """Remove a waiting task. Return False if the name is not waiting.

        Raise ValueError if the name is not a string.
        """
        _check_name(name)
        return self._ready.pop(name, None) is not None

    def run_slice(self) -> Optional[Slice]:
        """Run one turn and return it, or return None if nothing waits."""
        if not self._ready:
            return None
        name, remaining = self._ready.popitem(last=False)
        used = min(self._quantum, remaining)
        start = self._now
        self._now += used
        if remaining > used:
            self._ready[name] = remaining - used  # a new key goes to the back
        return Slice(name, start, self._now)


def completion_times(bursts: Sequence[int], quantum: int) -> list[int]:
    """Return the completion time of each task, in input order.

    Every task arrives at time 0, and the line starts in input order. Raise
    ValueError on bad input.
    """
    _check_int(quantum, 1, "quantum")
    for burst in bursts:
        _check_int(burst, 1, "burst")

    n = len(bursts)
    turns = [(burst + quantum - 1) // quantum for burst in bursts]

    # Fenwick tree over positions. It counts the tasks that still need a turn
    # after the round being processed. Every position starts with count 1.
    tree = [0] + [i & -i for i in range(1, n + 1)]

    def remove(position: int) -> None:
        i = position + 1
        while i <= n:
            tree[i] -= 1
            i += i & -i

    def count_before(position: int) -> int:
        i, total = position, 0
        while i:
            total += tree[i]
            i &= i - 1
        return total

    result = [0] * n
    finished_work = 0  # total burst of the tasks that ended in earlier rounds
    alive = n  # tasks that take part in the current round
    order = sorted(range(n), key=turns.__getitem__)  # stable: ties by position
    low = 0
    while low < n:
        round_number = turns[order[low]]
        high = low
        while high < n and turns[order[high]] == round_number:
            remove(order[high])
            high += 1
        # Work done before this round starts.
        full_turns = (round_number - 1) * quantum
        round_start = finished_work + alive * full_turns
        last_turns = 0  # short last turns of this round, up to this position
        for i in order[low:high]:
            last_turns += bursts[i] - full_turns
            result[i] = round_start + count_before(i) * quantum + last_turns
            finished_work += bursts[i]
        alive -= high - low
        low = high
    return result
