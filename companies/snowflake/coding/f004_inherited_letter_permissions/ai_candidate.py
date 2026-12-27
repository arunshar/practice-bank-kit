"""Effective letter sets for the nodes of a DAG with inherited rules.

Letters are packed into integer bit masks, and the nodes are handled in
topological order, so each edge costs one or two bitwise operations.
"""

from collections import deque
from collections.abc import Collection, Iterable, Sequence

LetterSets = Sequence[Collection[str]]
Edges = Iterable[Sequence[int]]


def effective_letters(
    allow: LetterSets, disallow: LetterSets, edges: Edges
) -> list[list[str]]:
    """Return the sorted effective letters per node when both rule sets are inherited."""
    names, allowed, denied = _build_masks(allow, disallow)
    order, parents = _topological_order(len(allowed), edges)
    for node in order:
        for parent in parents[node]:
            allowed[node] |= allowed[parent]
            denied[node] |= denied[parent]
    return _to_letters([a & ~d for a, d in zip(allowed, denied)], names)


def inherited_privileges(privileges: LetterSets, grants: Edges) -> list[list[str]]:
    """Return the sorted privileges per role when nothing is disallowed."""
    return effective_letters(privileges, [()] * len(privileges), grants)


def effective_letters_local_disallow(
    allow: LetterSets, disallow: LetterSets, edges: Edges
) -> list[list[str]]:
    """Return the effective letters when a disallow rule affects only its own node."""
    names, allowed, denied = _build_masks(allow, disallow)
    order, parents = _topological_order(len(allowed), edges)
    for node in order:
        for parent in parents[node]:
            allowed[node] |= allowed[parent]
    return _to_letters([a & ~d for a, d in zip(allowed, denied)], names)


def effective_letters_final_state(
    allow: LetterSets, disallow: LetterSets, edges: Edges
) -> list[list[str]]:
    """Return the effective letters when a node passes on only its final letters."""
    names, allowed, denied = _build_masks(allow, disallow)
    order, parents = _topological_order(len(allowed), edges)
    final = [0] * len(allowed)
    for node in order:
        inherited = 0
        for parent in parents[node]:
            inherited |= final[parent]
        final[node] = (inherited & ~denied[node]) | allowed[node]
    return _to_letters(final, names)


def _build_masks(
    allow: LetterSets, disallow: LetterSets
) -> tuple[list[str], list[int], list[int]]:
    """Validate the rules and turn every letter set into a bit mask."""
    if len(allow) != len(disallow):
        raise ValueError("allow and disallow must have the same length")
    alphabet: set[str] = set()
    for letters in (*allow, *disallow):
        if isinstance(letters, str) or not isinstance(letters, Collection):
            raise ValueError("each letter set must be a collection of strings")
        for letter in letters:
            if not isinstance(letter, str) or not letter:
                raise ValueError(f"invalid letter: {letter!r}")
            alphabet.add(letter)
    names = sorted(alphabet)
    bit = {name: 1 << i for i, name in enumerate(names)}

    def to_mask(letters: Collection[str]) -> int:
        mask = 0
        for letter in letters:
            mask |= bit[letter]
        return mask

    return names, [to_mask(s) for s in allow], [to_mask(s) for s in disallow]


def _to_letters(masks: list[int], names: list[str]) -> list[list[str]]:
    """Decode one mask per node into a sorted list of letters."""
    decoded: dict[int, list[str]] = {}
    for mask in masks:
        if mask not in decoded:
            digits = reversed(f"{mask:b}")
            decoded[mask] = [name for name, digit in zip(names, digits) if digit == "1"]
    return [decoded[mask] for mask in masks]


def _topological_order(
    node_count: int, edges: Edges
) -> tuple[list[int], list[set[int]]]:
    """Return the nodes with parents first (Kahn's algorithm) and each node's parents."""
    parents: list[set[int]] = [set() for _ in range(node_count)]
    children: list[list[int]] = [[] for _ in range(node_count)]
    for edge in edges:
        try:
            parent, child = edge
        except (TypeError, ValueError):
            raise ValueError(f"an edge must be a [parent, child] pair: {edge!r}") from None
        for node in (parent, child):
            if type(node) is not int or not 0 <= node < node_count:
                raise ValueError(f"unknown node in edge {edge!r}")
        parents[child].add(parent)
        children[parent].append(child)

    pending = [len(group) for group in parents]
    queue = deque(node for node in range(node_count) if pending[node] == 0)
    order: list[int] = []
    while queue:
        node = queue.popleft()
        order.append(node)
        for child in children[node]:
            pending[child] -= 1
            if pending[child] == 0:
                queue.append(child)
    if len(order) != node_count:
        raise ValueError("the graph contains a cycle")
    return order, parents
