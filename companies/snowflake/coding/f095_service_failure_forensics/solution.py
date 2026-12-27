"""Trace a service outage from log lines and a record of service calls.

``calls[s]`` lists the services that ``s`` calls. A failure travels the other
way, from a called service to each service that calls it.
"""

from __future__ import annotations

from collections import deque


def first_error_index(logs: list[str]) -> int:
    """Return the index of the first line starting with "[Error]", or -1.

    Every line after the first such line also starts with "[Error]".
    """
    low, high = 0, len(logs)  # the answer lies in [low, high]
    while low < high:
        mid = (low + high) // 2
        if logs[mid].startswith("[Error]"):
            high = mid
        else:
            low = mid + 1
    return low if low < len(logs) else -1


def _callers(calls: dict[str, list[str]]) -> dict[str, list[str]]:
    """Reverse the call record, so that it maps a callee to its callers."""
    callers: dict[str, list[str]] = {}
    for caller, callees in calls.items():
        for callee in callees:
            callers.setdefault(callee, []).append(caller)
    return callers


def impacted_services(
    calls: dict[str, list[str]], first_error_service: str
) -> set[str]:
    """Return every service that fails, including ``first_error_service``."""
    callers = _callers(calls)
    failed = {first_error_service}
    queue = deque([first_error_service])
    while queue:
        for caller in callers.get(queue.popleft(), []):
            if caller not in failed:
                failed.add(caller)
                queue.append(caller)
    return failed


def longest_error_chain(
    calls: dict[str, list[str]], first_error_service: str
) -> list[str]:
    """Return a longest chain of failures from ``first_error_service``.

    Each next service calls the one before it. Among equally long chains, the
    smallest list is returned. ValueError is raised if a failure starting at
    ``first_error_service`` can travel around a cycle.
    """
    callers = _callers(calls)
    length: dict[str, int] = {}  # services on the best chain from a finished node
    following: dict[str, str] = {}  # second service on that chain
    open_nodes = {first_error_service}  # services on the current search path
    stack = [(first_error_service, iter(callers.get(first_error_service, [])))]

    while stack:
        service, pending = stack[-1]
        child = next(pending, None)
        if child is not None:
            if child in open_nodes:
                raise ValueError(f"cycle through service {child!r}")
            if child not in length:
                open_nodes.add(child)
                stack.append((child, iter(callers.get(child, []))))
            continue
        # All callers are finished, so this service can be decided.
        stack.pop()
        open_nodes.remove(service)
        options = callers.get(service, [])
        if options:
            best = min(options, key=lambda name: (-length[name], name))
            following[service] = best
            length[service] = length[best] + 1
        else:
            length[service] = 1

    chain = [first_error_service]
    while chain[-1] in following:
        chain.append(following[chain[-1]])
    return chain


def _groups(callers: dict[str, list[str]], start: str) -> list[list[str]]:
    """Return the mutually dependent groups reachable from ``start``.

    This is Tarjan's algorithm with an explicit stack. A group is emitted only
    after every group that it can reach, which is the order the caller needs.
    """
    index = {start: 0}  # discovery number
    low = {start: 0}  # oldest discovery number reachable while still unassigned
    unassigned = [start]
    waiting = {start}
    groups: list[list[str]] = []
    stack = [(start, iter(callers.get(start, [])))]

    while stack:
        service, pending = stack[-1]
        child = next(pending, None)
        if child is not None:
            if child not in index:
                index[child] = low[child] = len(index)
                unassigned.append(child)
                waiting.add(child)
                stack.append((child, iter(callers.get(child, []))))
            elif child in waiting:
                low[service] = min(low[service], index[child])
            continue
        stack.pop()
        if stack:
            parent = stack[-1][0]
            low[parent] = min(low[parent], low[service])
        if low[service] == index[service]:
            group = []
            while True:
                member = unassigned.pop()
                waiting.remove(member)
                group.append(member)
                if member == service:
                    break
            groups.append(sorted(group))
    return groups


def longest_group_chain(
    calls: dict[str, list[str]], first_error_service: str
) -> list[list[str]]:
    """Return a longest chain of groups, starting with the start's group.

    A group holds services that depend on each other, as a sorted list. Each
    next group has a service that calls a service in the group before it.
    Length is the number of groups. Among equally long chains, the smallest
    list is returned.
    """
    callers = _callers(calls)
    groups = _groups(callers, first_error_service)
    group_of = {name: g for g, members in enumerate(groups) for name in members}
    length = [1] * len(groups)
    following: list[int | None] = [None] * len(groups)

    # Every successor of a group has a smaller number than the group itself.
    for g, members in enumerate(groups):
        successors = {
            group_of[caller]
            for name in members
            for caller in callers.get(name, [])
            if group_of[caller] != g
        }
        if successors:
            best = min(successors, key=lambda s: (-length[s], groups[s]))
            following[g] = best
            length[g] = length[best] + 1

    chain = []
    current: int | None = group_of[first_error_service]
    while current is not None:
        chain.append(groups[current])
        current = following[current]
    return chain


def unextendable_chain(
    calls: dict[str, list[str]], first_error_service: str
) -> list[str]:
    """Return a chain of failures that cannot be made longer at its end.

    The chain starts at ``first_error_service``, repeats no service, and each
    next service calls the one before it. It need not be the longest chain.
    """
    callers = _callers(calls)
    chain = [first_error_service]
    used = {first_error_service}
    while True:
        # Each call list is scanned once, because the chain repeats no service.
        step = next((c for c in callers.get(chain[-1], []) if c not in used), None)
        if step is None:
            return chain
        chain.append(step)
        used.add(step)
