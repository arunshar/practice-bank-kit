"""u131: a build order for one target service."""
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


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_label(service: object, n: int) -> None:
    # A negative label would otherwise index from the end of a list without an error.
    if not _is_int(service) or not 0 <= service < n:
        raise ValueError(f"a service must be an integer from 0 to {n - 1}, got {service!r}")


def _direct_needs(n: int, pairs: Sequence[Pair]) -> list[list[int]]:
    """Return a list whose entry a holds every b with a pair (a, b)."""
    if not _is_int(n) or n < 0:
        raise ValueError(f"n must be an integer of at least 0, got {n!r}")
    needs: list[list[int]] = [[] for _ in range(n)]
    for pair in pairs:
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            raise ValueError(f"expected a pair of services, got {pair!r}")
        service, need = pair
        _check_label(service, n)
        _check_label(need, n)
        needs[service].append(need)
    return needs


def _visit(needs: list[list[int]], root: int, done: set[int], order: list[int]) -> None:
    """Append root and everything it needs to order, skipping services in done.

    This is a depth-first search with its own stack, so a long chain cannot reach
    Python's recursion limit. Raise CycleError when root can reach a cycle.
    """
    if root in done:
        return
    active = {root}  # The services on the current path.
    stack = [(root, iter(needs[root]))]
    while stack:
        service, remaining = stack[-1]
        for need in remaining:  # Resumes where this service stopped last time.
            if need in active:
                path = [entry[0] for entry in stack]
                raise CycleError(path[path.index(need):] + [need])
            if need not in done:
                active.add(need)
                stack.append((need, iter(needs[need])))
                break
        else:
            # Everything that this service needs is in the order already.
            stack.pop()
            active.remove(service)
            done.add(service)
            order.append(service)


class BuildPlanner:
    """Variant 4: answers many targets over one fixed list of pairs.

    A pair (a, b) says that service a depends on service b. Raise ValueError for an
    invalid n or an invalid pair.
    """

    def __init__(self, n: int, pairs: Sequence[Pair]) -> None:
        self._needs = _direct_needs(n, pairs)

    def build_order(self, target: int) -> list[int]:
        """Return target and every service it needs, once each, with every need first.

        Raise CycleError when target can reach a cycle, and ValueError for a bad label.
        """
        _check_label(target, len(self._needs))
        order: list[int] = []
        _visit(self._needs, target, set(), order)
        return order


def build_order(n: int, pairs: Sequence[Pair], target: int) -> list[int]:
    """Return target and every service it needs, once each, with every need first.

    The services are 0 to n - 1, and a pair (a, b) says that a depends on b.
    Raise CycleError when target can reach a cycle, and ValueError for a bad input.
    """
    return BuildPlanner(n, pairs).build_order(target)


def build_order_or_empty(n: int, pairs: Sequence[Pair], target: int) -> list[int]:
    """Variants 1 and 2: return a valid order for target, or [] when it can reach a cycle.

    Raise ValueError for a bad input.
    """
    needs = _direct_needs(n, pairs)
    _check_label(target, n)

    # Walk from the target along its dependencies to collect the part that matters.
    relevant = {target}
    queue = deque([target])
    while queue:
        for need in needs[queue.popleft()]:
            if need not in relevant:
                relevant.add(need)
                queue.append(need)

    # Kahn's algorithm on that part. A repeated pair is counted in both tables.
    unfinished = {service: len(needs[service]) for service in relevant}
    users: dict[int, list[int]] = {service: [] for service in relevant}
    for service in relevant:
        for need in needs[service]:
            users[need].append(service)
    ready = deque(service for service in relevant if unfinished[service] == 0)
    order: list[int] = []
    while ready:
        built = ready.popleft()
        order.append(built)
        for user in users[built]:
            unfinished[user] -= 1
            if unfinished[user] == 0:
                ready.append(user)
    return order if len(order) == len(relevant) else []


def full_build_order(n: int, pairs: Sequence[Pair]) -> list[int]:
    """Variant 3: return all n services once each, with every need first.

    Raise CycleError when there is any cycle, and ValueError for a bad input.
    """
    needs = _direct_needs(n, pairs)
    done: set[int] = set()
    order: list[int] = []
    for service in range(n):
        _visit(needs, service, done, order)
    return order


def build_rounds(n: int, pairs: Sequence[Pair], target: int) -> list[list[int]]:
    """Variant 5: return the rounds of a build that runs any number of services at once.

    Each service is in the earliest round that comes after the rounds of all its needs.
    Raise CycleError when target can reach a cycle, and ValueError for a bad input.
    """
    needs = _direct_needs(n, pairs)
    _check_label(target, n)
    order: list[int] = []
    _visit(needs, target, set(), order)
    round_of: dict[int, int] = {}
    rounds: list[list[int]] = []
    for service in order:  # Every need comes earlier in order, so its round is known.
        number = max((round_of[need] + 1 for need in needs[service]), default=0)
        round_of[service] = number
        if number == len(rounds):
            rounds.append([])
        rounds[number].append(service)
    return rounds
