"""Build orders for services with dependencies.

A pair (a, b) says that service a depends on service b. One iterative depth-first
search gives the order for a target, and a queue-based version returns an empty list
when it meets a cycle.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Sequence

Pair = tuple[int, int]


class CycleError(ValueError):
    """Raised for a circular dependency.

    `cycle` lists the services around the cycle. Each one depends on the next one, and
    the first one is repeated at the end.
    """

    def __init__(self, cycle: list[int]) -> None:
        super().__init__("circular dependency: " + " -> ".join(map(str, cycle)))
        self.cycle = cycle


def _validate_service(service: object, n: int) -> None:
    """Raise ValueError unless service is an integer from 0 to n - 1."""
    if isinstance(service, bool) or not isinstance(service, int):
        raise ValueError(f"a service must be an integer, got {service!r}")
    if service < 0 or service >= n:
        raise ValueError(f"service {service} is outside 0 to {n - 1}")


def _adjacency(n: int, pairs: Sequence[Pair]) -> list[list[int]]:
    """Validate the input and return the direct needs of every service."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError(f"n must be a non-negative integer, got {n!r}")
    needs: list[list[int]] = [[] for _ in range(n)]
    for pair in pairs:
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise ValueError(f"not a pair of services: {pair!r}")
        for service in pair:
            _validate_service(service, n)
        needs[pair[0]].append(pair[1])
    return needs


def _depth_first(needs: list[list[int]], root: int, done: set[int]) -> list[int]:
    """Return root and its unfinished needs in a valid order, and add them to done."""
    if root in done:
        return []
    order: list[int] = []
    active = {root}
    stack = [(root, iter(needs[root]))]
    while stack:
        service, remaining = stack[-1]
        for need in remaining:
            if need in active:
                raise CycleError([entry[0] for entry in stack] + [need])
            if need not in done:
                active.add(need)
                stack.append((need, iter(needs[need])))
                break
        else:
            stack.pop()
            active.remove(service)
            done.add(service)
            order.append(service)
    return order


class BuildPlanner:
    """Answers many targets over one fixed list of pairs."""

    def __init__(self, n: int, pairs: Sequence[Pair]) -> None:
        self._needs = _adjacency(n, pairs)
        self._done: set[int] = set()

    def build_order(self, target: int) -> list[int]:
        """Return target and every service it needs, once each, with every need first."""
        _validate_service(target, len(self._needs))
        return _depth_first(self._needs, target, self._done)


def build_order(n: int, pairs: Sequence[Pair], target: int) -> list[int]:
    """Return target and every service it needs, once each, with every need first."""
    return BuildPlanner(n, pairs).build_order(target)


def build_order_or_empty(n: int, pairs: Sequence[Pair], target: int) -> list[int]:
    """Return a valid order for target, or [] when target can reach a cycle."""
    needs = _adjacency(n, pairs)
    _validate_service(target, n)

    relevant = {target}
    queue = deque([target])
    while queue:
        for need in needs[queue.popleft()]:
            if need not in relevant:
                relevant.add(need)
                queue.append(need)

    waiting = {service: len(set(needs[service])) for service in relevant}
    users: dict[int, list[int]] = {service: [] for service in relevant}
    for service in relevant:
        for need in needs[service]:
            users[need].append(service)

    ready = deque(service for service in relevant if waiting[service] == 0)
    order: list[int] = []
    while ready:
        service = ready.popleft()
        order.append(service)
        for user in users[service]:
            waiting[user] -= 1
            if waiting[user] == 0:
                ready.append(user)
    return order if len(order) == len(relevant) else []


def full_build_order(n: int, pairs: Sequence[Pair]) -> list[int]:
    """Return all n services once each, with every need first."""
    needs = _adjacency(n, pairs)
    done: set[int] = set()
    order: list[int] = []
    for service in range(n):
        order.extend(_depth_first(needs, service, done))
    return order


def build_rounds(n: int, pairs: Sequence[Pair], target: int) -> list[list[int]]:
    """Return the rounds of a build that runs any number of services at once."""
    needs = _adjacency(n, pairs)
    _validate_service(target, n)
    round_of: dict[int, int] = {}
    rounds: list[list[int]] = []
    for service in _depth_first(needs, target, set()):
        number = 1 + max((round_of[need] for need in needs[service]), default=-1)
        round_of[service] = number
        if number == len(rounds):
            rounds.append([])
        rounds[number].append(service)
    return rounds
