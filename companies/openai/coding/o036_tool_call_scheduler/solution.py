"""Schedule the dependent tool calls of several agents under one shared limit."""

from __future__ import annotations

import heapq
import threading
from collections import deque
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from typing import NamedTuple

# (duration, ids of the prerequisite tool calls of the same agent)
ToolCall = tuple[int, Sequence[int]]


class Request(NamedTuple):
    """One tool call: ``thread_id`` names the agent, ``task_id`` names its call."""

    thread_id: int
    task_id: int


class PrerequisiteFailedError(RuntimeError):
    """A call did not run because a call that it needs did not succeed.

    ``failed`` is the Request that raised an exception or was cancelled. It can
    be a direct or an indirect prerequisite.
    """

    def __init__(self, failed: Request) -> None:
        super().__init__(f"a prerequisite did not succeed: {failed}")
        self.failed = failed


def dummy_response(request: Request) -> str:
    """Return the text ``"thread <thread_id> task <task_id> done"``."""
    return f"thread {request.thread_id} task {request.task_id} done"


def _require_int(value: object, low: int, label: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise ValueError(f"{label} must be an integer of at least {low}")


def _add_agent(
    waiting: list[int],
    dependents: list[list[int]],
    prerequisites: Sequence[Iterable[int]],
) -> None:
    """Append one agent's calls. Local id i becomes node ``base + i``."""
    base = len(waiting)
    count = len(prerequisites)
    dependents.extend([] for _ in range(count))
    for tool, listed in enumerate(prerequisites):
        unique = set(listed)
        for needed in unique:
            # A negative id would silently index from the end of the list.
            _require_int(needed, 0, "prerequisite id")
            if needed >= count:
                raise ValueError(f"unknown prerequisite id {needed}")
            dependents[base + needed].append(base + tool)
        waiting.append(len(unique))


def _run_order(waiting: Sequence[int], dependents: Sequence[Sequence[int]]) -> list[int]:
    """Return the nodes with prerequisites first, or raise ValueError on a cycle."""
    left = list(waiting)
    order = deque(node for node, count in enumerate(left) if count == 0)
    done: list[int] = []
    while order:
        node = order.popleft()
        done.append(node)
        for dependent in dependents[node]:
            left[dependent] -= 1
            if left[dependent] == 0:
                order.append(dependent)
    if len(done) < len(left):
        raise ValueError("the prerequisites contain a cycle")
    return done


def earliest_starts(calls: Sequence[ToolCall]) -> list[int]:
    """Return the start time of each call of one agent when there is no limit.

    Entry i belongs to tool id i. A call starts at the moment when its last
    prerequisite ends, or at time 0 when it has none. Raise ValueError for a
    duration below 1, an unknown prerequisite id or a cycle.
    """
    for duration, _ in calls:
        _require_int(duration, 1, "duration")
    waiting: list[int] = []
    dependents: list[list[int]] = []
    _add_agent(waiting, dependents, [listed for _, listed in calls])
    starts = [0] * len(calls)
    for node in _run_order(waiting, dependents):
        end = starts[node] + calls[node][0]
        for dependent in dependents[node]:
            starts[dependent] = max(starts[dependent], end)
    return starts


def simulate(
    agents: Sequence[Sequence[ToolCall]], limit: int
) -> tuple[list[tuple[int, int, int]], int]:
    """Return ``(starts, makespan)`` for all agents under one shared limit.

    ``agents[a][i]`` is ``(duration, prerequisite ids)`` for tool i of agent a.
    ``starts`` holds one ``(start_time, agent_id, tool_id)`` per call in
    ascending order, and ``makespan`` is the time when the last call ends (0
    when there are no calls). At most ``limit`` calls run at once. At each time,
    all completions count before new calls start. A free slot never stays empty
    while a call is ready, and the smallest (agent_id, tool_id) starts first.

    Raise ValueError for a limit or duration below 1, an unknown prerequisite
    id or a cycle.
    """
    _require_int(limit, 1, "limit")
    # Nodes are numbered agent by agent, so node order is (agent, tool) order.
    label: list[tuple[int, int]] = []
    durations: list[int] = []
    waiting: list[int] = []
    dependents: list[list[int]] = []
    for agent, calls in enumerate(agents):
        for tool, (duration, _) in enumerate(calls):
            _require_int(duration, 1, "duration")
            label.append((agent, tool))
            durations.append(duration)
        _add_agent(waiting, dependents, [listed for _, listed in calls])

    # An ascending list is already a valid heap.
    ready = [node for node, count in enumerate(waiting) if count == 0]
    running: list[tuple[int, int]] = []  # (end time, node)
    starts: list[tuple[int, int, int]] = []
    now = 0
    while ready or running:
        while ready and len(running) < limit:
            node = heapq.heappop(ready)
            starts.append((now, *label[node]))
            heapq.heappush(running, (now + durations[node], node))
        # Nothing changes before the next completion, so jump straight to it.
        now = running[0][0]
        # Take every completion at this time before any new start.
        while running and running[0][0] == now:
            _, node = heapq.heappop(running)
            for dependent in dependents[node]:
                waiting[dependent] -= 1
                if waiting[dependent] == 0:
                    heapq.heappush(ready, dependent)
    if len(starts) < len(label):
        raise ValueError("the prerequisites contain a cycle")
    return starts, now


def solve(text: str) -> str:
    """Read the text input format and return the text output, lines joined by \\n.

    Raise ValueError when a value is missing, is not a plain non-negative
    integer, is left over at the end, or breaks a rule of ``simulate``.
    """
    numbers: list[int] = []
    for token in text.split():
        # str.isdigit alone also accepts digits of other scripts.
        if not (token.isascii() and token.isdigit()):
            raise ValueError(f"not a non-negative integer: {token!r}")
        numbers.append(int(token))
    position = 0

    def take(count: int) -> list[int]:
        nonlocal position
        if position + count > len(numbers):
            raise ValueError("the input ends too early")
        position += count
        return numbers[position - count : position]

    agent_count, limit = take(2)
    agents: list[list[ToolCall]] = []
    for _ in range(agent_count):
        calls: list[ToolCall] = []
        for _ in range(take(1)[0]):
            duration, needed_count = take(2)
            calls.append((duration, take(needed_count)))
        agents.append(calls)
    if position != len(numbers):
        raise ValueError("the input has extra values")

    starts, makespan = simulate(agents, limit)
    lines = [f"{start} {agent} {tool}" for start, agent, tool in starts]
    lines.append(f"makespan {makespan}")
    return "\n".join(lines)


class Dispatcher:
    """Run tool calls on threads, in dependency order, under one shared limit.

    ``plans[thread_id][task_id]`` lists the task ids that the call needs, all in
    the same thread_id. ``handler(request)`` does the work of one call and
    returns its response. At most ``limit`` handlers run at once over all
    agents. Raise ValueError for a limit below 1, ids that are not integers, an
    unknown prerequisite or a cycle.

    Use it in a ``with`` block, or call ``close`` at the end.
    """

    def __init__(
        self,
        plans: Mapping[int, Mapping[int, Iterable[int]]],
        limit: int,
        handler: Callable[[Request], str] = dummy_response,
    ) -> None:
        _require_int(limit, 1, "limit")
        self._limit = limit
        self._handler = handler
        for ids in (plans, *plans.values()):
            if any(isinstance(i, bool) or not isinstance(i, int) for i in ids):
                raise ValueError("thread ids and task ids must be integers")

        # Node numbers follow (thread_id, task_id) order, as in simulate.
        self._requests: list[Request] = []
        self._waiting: list[int] = []  # unfinished prerequisites per node
        self._dependents: list[list[int]] = []
        for thread_id in sorted(plans):
            plan = plans[thread_id]
            rank = {task_id: i for i, task_id in enumerate(sorted(plan))}
            local: list[list[int]] = []
            for task_id in rank:
                needed = list(plan[task_id])
                if any(n not in rank for n in needed):
                    raise ValueError(f"unknown prerequisite of task {task_id}")
                local.append([rank[n] for n in needed])
                self._requests.append(Request(thread_id, task_id))
            _add_agent(self._waiting, self._dependents, local)
        _run_order(self._waiting, self._dependents)  # rejects a cycle
        self._index = {request: i for i, request in enumerate(self._requests)}

        # One lock guards all the state below and self._waiting.
        self._idle = threading.Condition()
        self._futures: dict[int, Future[str]] = {}  # requested nodes
        self._settled: set[int] = set()  # nodes whose future needs no more work
        self._culprit: dict[int, Request] = {}  # node -> failed prerequisite
        self._ready: list[int] = []  # requested, unblocked, not started
        self._running = 0
        self._closed = False
        self._pool = ThreadPoolExecutor(max_workers=limit)

    def process_request(self, request: Request) -> Future[str]:
        """Accept one call and return its Future at once, without waiting.

        The call runs after all of its prerequisites were requested and
        succeeded. Among waiting calls that may run, the smallest
        (thread_id, task_id) starts first. A repeated request returns the same
        Future, and the call runs once.

        The Future holds the handler's response or its exception. It holds
        PrerequisiteFailedError when a prerequisite failed or was cancelled.
        Raise ValueError for an unknown request and RuntimeError after close.
        """
        with self._idle:
            node = self._index.get(request)
            if node is None:
                raise ValueError(f"unknown request {request!r}")
            if self._closed:
                raise RuntimeError("the dispatcher is closed")
            if node in self._futures:
                return self._futures[node]
            future: Future[str] = Future()
            self._futures[node] = future
            culprit = self._culprit.get(node)
            if culprit is None:
                if self._waiting[node] == 0:
                    heapq.heappush(self._ready, node)
                    self._start_ready()
                return future
            self._settled.add(node)
        self._reject(future, culprit)
        return future

    def close(self) -> None:
        """Refuse new requests, wait for every call that can still run, and stop.

        A call that still waits for a prerequisite that nobody requested can no
        longer run, so its Future is cancelled. A second close does nothing.
        Do not call this from a handler or from a Future callback.
        """
        with self._idle:
            self._closed = True
            self._idle.wait_for(lambda: self._running == 0)
            stuck = [n for n in self._futures if n not in self._settled]
            self._settled.update(stuck)
        for node in stuck:
            self._futures[node].cancel()
            self._futures[node].set_running_or_notify_cancel()
        self._pool.shutdown(wait=True)

    def __enter__(self) -> Dispatcher:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def _start_ready(self) -> None:
        """Hand calls to the pool while a slot is free. The lock must be held."""
        # The pool never gets more calls than slots. Its own queue is first in,
        # first out, and would ignore a smaller id that becomes ready later.
        while self._ready and self._running < self._limit:
            node = heapq.heappop(self._ready)
            self._running += 1
            self._pool.submit(self._run, node, self._futures[node])

    def _run(self, node: int, future: Future[str]) -> None:
        """Run one call on a pool thread. The lock is not held here."""
        succeeded = False
        try:
            if future.set_running_or_notify_cancel():
                try:
                    response = self._handler(self._requests[node])
                except BaseException as error:  # SystemExit must be reported too
                    future.set_exception(error)
                else:
                    succeeded = True
                    # Set the result first, so a dependent never starts while
                    # the future of its prerequisite still looks unfinished.
                    future.set_result(response)
        finally:
            self._settle(node, succeeded)

    def _settle(self, node: int, succeeded: bool) -> None:
        """Record the outcome, unlock or reject dependents, and refill the slot."""
        rejected: list[Future[str]] = []
        with self._idle:
            self._settled.add(node)
            if succeeded:
                for dependent in self._dependents[node]:
                    self._waiting[dependent] -= 1
                    if self._waiting[dependent] == 0 and dependent in self._futures:
                        heapq.heappush(self._ready, dependent)
            else:
                # No call below a failed one can have started.
                stack = [node]
                while stack:
                    for dependent in self._dependents[stack.pop()]:
                        if dependent in self._culprit:
                            continue
                        self._culprit[dependent] = self._requests[node]
                        stack.append(dependent)
                        if dependent in self._futures:
                            self._settled.add(dependent)
                            rejected.append(self._futures[dependent])
            self._running -= 1
            self._start_ready()
            if self._running == 0:
                self._idle.notify_all()
        # Future callbacks run user code, so resolve futures without the lock.
        for future in rejected:
            self._reject(future, self._requests[node])

    @staticmethod
    def _reject(future: Future[str], failed: Request) -> None:
        if future.set_running_or_notify_cancel():  # False when it was cancelled
            future.set_exception(PrerequisiteFailedError(failed))


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
