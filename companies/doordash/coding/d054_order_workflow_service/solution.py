"""d054: order workflow service with timeout refunds."""

from __future__ import annotations

import sys
from collections.abc import Iterable
from dataclasses import dataclass, field

TASK = "task"
TIMEOUT_REFUND = "timeout_refund"
COMPLETE = "complete"

PENDING = "PENDING"
SUCCEEDED = "SUCCEEDED"

PROCESSING = "PROCESSING"
REFUNDED = "REFUNDED"
COMPLETED = "COMPLETED"

_DIGITS = frozenset("0123456789")


@dataclass
class _Order:
    ids: list[str]
    children: list[list[int]]
    missing: list[int]  # predecessors that have not succeeded yet
    ready: list[int]  # tasks that can run and have not run
    refund: int
    complete: int
    gate: int  # the one predecessor of the refund node
    timeout: int
    last_time: int
    node_status: list[str]
    status: str = PROCESSING
    finished_at: dict[int, int] = field(default_factory=dict)


def _reachable(children: list[list[int]], start: int) -> set[int]:
    """Return every node that depends on start, without recursion."""
    seen: set[int] = set()
    stack = [start]
    while stack:
        for child in children[stack.pop()]:
            if child not in seen:
                seen.add(child)
                stack.append(child)
    return seen


def _build(
    nodes: Iterable[tuple[str, str, int]],
    edges: Iterable[tuple[str, str]],
    start_time: int,
) -> _Order:
    ids: list[str] = []
    types: list[str] = []
    timeouts: list[int] = []
    index: dict[str, int] = {}
    for node_id, node_type, timeout in nodes:
        if node_id in index:
            raise ValueError(f"repeated node id: {node_id}")
        if node_type not in (TASK, TIMEOUT_REFUND, COMPLETE):
            raise ValueError(f"unknown node type: {node_type}")
        if timeout < 0:
            raise ValueError("timeout must not be negative")
        index[node_id] = len(ids)
        ids.append(node_id)
        types.append(node_type)
        timeouts.append(timeout)
    if types.count(TIMEOUT_REFUND) != 1 or types.count(COMPLETE) != 1:
        raise ValueError("need exactly one timeout_refund and one complete node")

    children: list[list[int]] = [[] for _ in ids]
    parents: list[list[int]] = [[] for _ in ids]
    seen_edges: set[tuple[int, int]] = set()
    for source, target in edges:
        if source not in index or target not in index:
            raise ValueError(f"edge names an unknown node: {source} {target}")
        edge = (index[source], index[target])
        if edge not in seen_edges:
            seen_edges.add(edge)
            children[edge[0]].append(edge[1])
            parents[edge[1]].append(edge[0])

    # Peel off nodes with no unvisited predecessor. A cycle is never peeled.
    degree = [len(p) for p in parents]
    queue = [i for i, d in enumerate(degree) if d == 0]
    for node in queue:  # the list grows while we walk it
        for child in children[node]:
            degree[child] -= 1
            if degree[child] == 0:
                queue.append(child)
    if len(queue) != len(ids):
        raise ValueError("workflow has a cycle")

    refund = types.index(TIMEOUT_REFUND)
    complete = types.index(COMPLETE)
    if len(parents[refund]) != 1 or types[parents[refund][0]] != TASK:
        raise ValueError("timeout_refund needs exactly one predecessor, a task")
    if complete in _reachable(children, refund) or refund in _reachable(children, complete):
        raise ValueError("complete and timeout_refund must be on separate branches")

    return _Order(
        ids=ids,
        children=children,
        missing=[len(p) for p in parents],
        ready=[i for i, p in enumerate(parents) if not p and types[i] == TASK],
        refund=refund,
        complete=complete,
        gate=parents[refund][0],
        timeout=timeouts[refund],
        last_time=start_time,
        node_status=[PENDING] * len(ids),
    )


def _succeed(order: _Order, node: int) -> None:
    order.node_status[node] = SUCCEEDED
    for child in order.children[node]:
        order.missing[child] -= 1
        if order.missing[child] == 0 and child not in (order.refund, order.complete):
            order.ready.append(child)


def _run_tasks(order: _Order, now: int) -> None:
    while order.ready:
        node = order.ready.pop()
        order.finished_at[node] = now
        _succeed(order, node)


class OrderService:
    """Hold orders and advance each one through its workflow."""

    def __init__(self, complete_waits_for_next_run: bool = True) -> None:
        """Create an empty service.

        When complete_waits_for_next_run is True, a complete node runs only in
        a run that started with all of its predecessors already succeeded.
        When it is False, it runs as soon as they have succeeded.
        """
        self._orders: dict[str, _Order] = {}
        self._complete_waits = complete_waits_for_next_run

    def create_order(
        self,
        order_id: str,
        nodes: Iterable[tuple[str, str, int]],
        edges: Iterable[tuple[str, str]],
        start_time: int,
    ) -> None:
        """Add an order.

        nodes holds (node_id, node_type, timeout_seconds) in definition order.
        edges holds (from_node_id, to_node_id). Raise ValueError for a repeated
        order id, a negative start time or a workflow that breaks the rules.
        """
        if order_id in self._orders:
            raise ValueError(f"repeated order id: {order_id}")
        if start_time < 0:
            raise ValueError("start_time must not be negative")
        self._orders[order_id] = _build(nodes, edges, start_time)

    def _order(self, order_id: str) -> _Order:
        if order_id not in self._orders:
            raise ValueError(f"unknown order id: {order_id}")
        return self._orders[order_id]

    def run(self, order_id: str, timestamp: int) -> None:
        """Execute every node that can run at timestamp.

        Raise ValueError for an unknown order, or when timestamp is earlier than
        the start time or the previous run of this order.
        """
        order = self._order(order_id)
        if timestamp < order.last_time:
            raise ValueError("time must not go backwards")
        order.last_time = timestamp
        ready_before = order.missing[order.complete] == 0

        _run_tasks(order, timestamp)
        if order.status != PROCESSING:
            return
        if (
            order.missing[order.refund] == 0
            and timestamp - order.finished_at[order.gate] > order.timeout
        ):
            order.status = REFUNDED
            _succeed(order, order.refund)
        elif order.missing[order.complete] == 0 and (
            ready_before or not self._complete_waits
        ):
            order.status = COMPLETED
            _succeed(order, order.complete)
        _run_tasks(order, timestamp)

    def order_status(self, order_id: str) -> str:
        """Return PROCESSING, COMPLETED or REFUNDED."""
        return self._order(order_id).status

    def node_statuses(self, order_id: str) -> list[tuple[str, str]]:
        """Return (node_id, status) for every node in definition order."""
        order = self._order(order_id)
        return list(zip(order.ids, order.node_status))

    def describe(self, order_id: str) -> str:
        """Return the two output lines of GET, joined by a newline."""
        pairs = " ".join(f"{i}:{s}" for i, s in self.node_statuses(order_id))
        return f"{order_id} {self.order_status(order_id)}\n{pairs}"


def _number(token: str) -> int:
    if not token or not set(token) <= _DIGITS:
        raise ValueError(f"not a non-negative whole number: {token!r}")
    return int(token)


def solve(text: str, complete_waits_for_next_run: bool = True) -> str:
    """Run the whole input text and return everything the GET operations print.

    Lines are joined by newlines with no trailing newline. Raise ValueError for
    malformed input.
    """
    tokens = iter(text.split())

    def take() -> str:
        token = next(tokens, None)
        if token is None:
            raise ValueError("input ended early")
        return token

    n, m = _number(take()), _number(take())
    nodes = [(take(), take(), _number(take())) for _ in range(n)]
    edges = [(take(), take()) for _ in range(m)]
    order_id, start_time = take(), _number(take())

    service = OrderService(complete_waits_for_next_run)
    service.create_order(order_id, nodes, edges, start_time)

    output: list[str] = []
    for _ in range(_number(take())):
        operation = take()
        if operation == "RUN":
            service.run(order_id, _number(take()))
        elif operation == "GET":
            output.append(service.describe(order_id))
        else:
            raise ValueError(f"unknown operation: {operation}")
    if next(tokens, None) is not None:
        raise ValueError("input has extra text")
    return "\n".join(output)


def main() -> None:
    result = solve(sys.stdin.read())
    if result:
        print(result)


if __name__ == "__main__":
    main()
