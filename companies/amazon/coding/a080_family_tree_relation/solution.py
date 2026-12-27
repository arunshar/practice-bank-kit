"""a080: Family tree, decide whether two people are related."""

from __future__ import annotations

import json
import reprlib
from collections import deque
from collections.abc import Sequence

Pair = Sequence[int]


def _check_label(n: int, label: object) -> int:
    """Return a valid label. A negative label would index from the list end."""
    if type(label) is not int or not 0 <= label < n:
        raise ValueError(f"label must be an integer from 0 to {n - 1}: {reprlib.repr(label)}")
    return label


def _check_pair(n: int, pair: object) -> tuple[int, int]:
    """Return a valid pair of labels."""
    if not isinstance(pair, (list, tuple)) or len(pair) != 2:
        raise ValueError(f"expected a pair of labels: {reprlib.repr(pair)}")
    return _check_label(n, pair[0]), _check_label(n, pair[1])


def _read_family(
    n: int, relations: Sequence[Pair]
) -> tuple[list[list[int]], list[list[int]], list[int]]:
    """Return parent lists, child lists, and an order with parents first."""
    if type(n) is not int or n < 1:
        raise ValueError(f"n must be a positive integer: {reprlib.repr(n)}")
    parents: list[list[int]] = [[] for _ in range(n)]
    children: list[list[int]] = [[] for _ in range(n)]
    for relation in relations:
        parent, child = _check_pair(n, relation)
        parents[child].append(parent)
        children[parent].append(child)

    # Kahn's algorithm: a person is placed after all of their parents.
    waiting = [len(own_parents) for own_parents in parents]
    order = [person for person in range(n) if waiting[person] == 0]
    for person in order:  # the list grows while the loop reads it
        for child in children[person]:
            waiting[child] -= 1
            if waiting[child] == 0:
                order.append(child)
    if len(order) != n:
        raise ValueError("the records make a person their own ancestor")
    return parents, children, order


def _steps_from(start: int, neighbors: list[list[int]]) -> dict[int, int]:
    """BFS: map each reachable person to the smallest number of steps."""
    steps = {start: 0}
    queue = deque([start])
    while queue:
        person = queue.popleft()
        for neighbor in neighbors[person]:
            if neighbor not in steps:
                steps[neighbor] = steps[person] + 1
                queue.append(neighbor)
    return steps


def _share_ancestor(parents: list[list[int]], a: int, b: int) -> bool:
    """Collect the ancestors of a, then climb from b until one is met."""
    ancestors_of_a = _steps_from(a, parents)
    if b in ancestors_of_a:
        return True
    seen = {b}
    queue = deque([b])
    while queue:
        for parent in parents[queue.popleft()]:
            if parent in ancestors_of_a:
                return True
            if parent not in seen:
                seen.add(parent)
                queue.append(parent)
    return False


def related_pairs(
    n: int, relations: Sequence[Pair], queries: Sequence[Pair]
) -> list[bool]:
    """Return, for each query [a, b], whether a and b share an ancestor.

    Each relation is [parent, child], and a person is their own ancestor.
    Invalid labels, pairs or records raise ValueError.
    """
    parents, _, _ = _read_family(n, relations)
    pairs = [_check_pair(n, query) for query in queries]
    return [_share_ancestor(parents, a, b) for a, b in pairs]


def related_pairs_json(text: str) -> str:
    """Return the answers of related_pairs as a JSON array without spaces.

    The text is a JSON object with the keys n, relations and queries.
    Text in any other form raises ValueError.
    """
    try:
        data = json.loads(text)  # JSONDecodeError is a kind of ValueError.
    except RecursionError:
        raise ValueError("the JSON text is nested too deeply") from None
    if not isinstance(data, dict):
        raise ValueError("the input must be a JSON object")
    for key in ("n", "relations", "queries"):
        if key not in data:
            raise ValueError(f"missing key: {key}")
    for key in ("relations", "queries"):
        if not isinstance(data[key], list):
            raise ValueError(f"{key} must be a JSON array")
    answers = related_pairs(data["n"], data["relations"], data["queries"])
    return json.dumps(answers, separators=(",", ":"))


def same_family_pairs(
    n: int, relations: Sequence[Pair], queries: Sequence[Pair]
) -> list[bool]:
    """Return, for each query [a, b], whether any chain of records joins them.

    A chain may use records in both directions, and a person is joined to
    themselves. Invalid labels, pairs or records raise ValueError.
    """
    parents, children, _ = _read_family(n, relations)
    links = [parents[person] + children[person] for person in range(n)]
    family = [-1] * n
    for person in range(n):
        if family[person] == -1:
            for member in _steps_from(person, links):
                family[member] = person
    pairs = [_check_pair(n, query) for query in queries]
    return [family[a] == family[b] for a, b in pairs]


def closest_shared_ancestor(
    n: int, relations: Sequence[Pair], a: int, b: int
) -> tuple[int, int, int] | None:
    """Return (ancestor, generations_from_a, generations_from_b), or None.

    The ancestor has the smallest sum of the two generation counts, and the
    smallest label wins a tie. None means that a and b share no ancestor.
    Invalid labels, pairs or records raise ValueError.
    """
    parents, _, _ = _read_family(n, relations)
    up_a = _steps_from(_check_label(n, a), parents)
    up_b = _steps_from(_check_label(n, b), parents)
    shared = [person for person in up_a if person in up_b]
    if not shared:
        return None
    best = min(shared, key=lambda person: (up_a[person] + up_b[person], person))
    return best, up_a[best], up_b[best]


def related_pairs_large_batch(
    n: int, relations: Sequence[Pair], queries: Sequence[Pair]
) -> list[bool]:
    """Return the same answers as related_pairs, for a very long query list.

    Invalid labels, pairs or records raise ValueError.
    """
    parents, _, order = _read_family(n, relations)
    # A founder has no recorded parents. Bit k of a mask stands for founder k.
    # Two people share an ancestor exactly when they share a founder.
    founders_above = [0] * n
    founder_count = 0
    for person in order:
        if parents[person]:
            mask = 0
            for parent in parents[person]:
                mask |= founders_above[parent]
            founders_above[person] = mask
        else:
            founders_above[person] = 1 << founder_count
            founder_count += 1
    pairs = [_check_pair(n, query) for query in queries]
    return [founders_above[a] & founders_above[b] != 0 for a, b in pairs]


def all_relatives(n: int, relations: Sequence[Pair], person: int) -> list[int]:
    """Return every label that shares an ancestor with person, in order.

    The list is increasing and includes the person themselves.
    Invalid labels, pairs or records raise ValueError.
    """
    parents, children, _ = _read_family(n, relations)
    # Climb to every ancestor first. Then go down from all of them at once.
    found = set(_steps_from(_check_label(n, person), parents))
    stack = list(found)
    while stack:
        for child in children[stack.pop()]:
            if child not in found:
                found.add(child)
                stack.append(child)
    return sorted(found)
