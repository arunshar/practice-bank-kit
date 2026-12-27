"""f004: letter permissions that flow from each node of a DAG to its descendants."""

from collections import deque
from collections.abc import Collection, Iterable, Sequence

LetterSets = Sequence[Collection[str]]
Edges = Iterable[Sequence[int]]


def effective_letters(
    allow: LetterSets, disallow: LetterSets, edges: Edges
) -> list[list[str]]:
    """Return the effective letters of every node when both rule sets are inherited.

    Entry v of the result is the sorted list of letters that node v or one of its
    ancestors allows, without the letters that node v or one of its ancestors
    disallows. Each edge is [parent, child].

    Raise ValueError for lists of different lengths, a bad letter or letter set,
    a bad edge, or a cycle.
    """
    names, (allow_masks, disallow_masks) = _encode(allow, disallow)
    order, parents = _parents_first(len(allow_masks), edges)
    # From here on, each mask holds the union over the node and its ancestors.
    for node in order:
        for parent in parents[node]:
            allow_masks[node] |= allow_masks[parent]
            disallow_masks[node] |= disallow_masks[parent]
    return [
        _decode(allowed & ~denied, names)
        for allowed, denied in zip(allow_masks, disallow_masks)
    ]


def inherited_privileges(privileges: LetterSets, grants: Edges) -> list[list[str]]:
    """Return the sorted privileges of every role when nothing is disallowed.

    Role v holds its own privileges and those of all its ancestors. Each grant is
    [parent, child]. Raise ValueError for the same bad input as effective_letters.
    """
    nothing: list[list[str]] = [[] for _ in privileges]
    return effective_letters(privileges, nothing, grants)


def effective_letters_local_disallow(
    allow: LetterSets, disallow: LetterSets, edges: Edges
) -> list[list[str]]:
    """Return the effective letters when a disallow rule affects only its own node.

    Entry v is the sorted list of letters that node v or one of its ancestors
    allows, without the letters that node v itself disallows. Raise ValueError for
    the same bad input as effective_letters.
    """
    names, (allow_masks, disallow_masks) = _encode(allow, disallow)
    order, parents = _parents_first(len(allow_masks), edges)
    for node in order:
        for parent in parents[node]:
            allow_masks[node] |= allow_masks[parent]  # The raw union flows down.
    return [
        _decode(allowed & ~denied, names)
        for allowed, denied in zip(allow_masks, disallow_masks)
    ]


def effective_letters_final_state(
    allow: LetterSets, disallow: LetterSets, edges: Edges
) -> list[list[str]]:
    """Return the effective letters when a node passes on only its final letters.

    Node v collects the final letters of all its parents, adds the letters that it
    allows itself, and then removes the letters that it disallows itself. Entry v
    is that result, sorted. Raise ValueError for the same bad input as
    effective_letters.
    """
    names, (allow_masks, disallow_masks) = _encode(allow, disallow)
    order, parents = _parents_first(len(allow_masks), edges)
    final = [0] * len(allow_masks)
    for node in order:
        state = allow_masks[node]
        for parent in parents[node]:
            state |= final[parent]
        final[node] = state & ~disallow_masks[node]
    return [_decode(state, names) for state in final]


def _encode(
    allow: LetterSets, disallow: LetterSets
) -> tuple[list[str], tuple[list[int], list[int]]]:
    """Give each distinct letter one bit, in sorted order, and build both mask lists."""
    if len(allow) != len(disallow):
        raise ValueError("allow and disallow must have one entry per node")
    distinct: set[str] = set()
    for letters in (*allow, *disallow):
        # A one-shot iterator would be empty on the second read, so it is rejected too.
        if isinstance(letters, str) or not isinstance(letters, Collection):
            raise ValueError("a letter set must be a collection of strings")
        for letter in letters:
            if not isinstance(letter, str) or not letter:
                raise ValueError(f"not a valid letter: {letter!r}")
            distinct.add(letter)
    names = sorted(distinct)
    bit = {name: 1 << i for i, name in enumerate(names)}

    def mask(letters: Collection[str]) -> int:
        result = 0
        for letter in letters:
            result |= bit[letter]
        return result

    return names, ([mask(s) for s in allow], [mask(s) for s in disallow])


def _decode(mask: int, names: list[str]) -> list[str]:
    """List the names of the set bits. The lowest bit is the smallest name."""
    return [name for name, digit in zip(names, reversed(f"{mask:b}")) if digit == "1"]


def _parents_first(node_count: int, edges: Edges) -> tuple[list[int], list[list[int]]]:
    """Return a topological order (Kahn's algorithm) and the parent lists."""
    parents: list[list[int]] = [[] for _ in range(node_count)]
    children: list[list[int]] = [[] for _ in range(node_count)]
    for edge in edges:
        try:
            parent, child = edge
        except (TypeError, ValueError):
            raise ValueError(f"an edge needs a parent and a child: {edge!r}") from None
        for node in (parent, child):
            # A negative index would silently read from the end of a list.
            if type(node) is not int or not 0 <= node < node_count:
                raise ValueError(f"unknown node in edge {edge!r}")
        parents[child].append(parent)
        children[parent].append(child)

    waiting = [len(p) for p in parents]
    ready = deque(node for node in range(node_count) if waiting[node] == 0)
    order: list[int] = []
    while ready:
        node = ready.popleft()
        order.append(node)
        for child in children[node]:
            waiting[child] -= 1
            if waiting[child] == 0:
                ready.append(child)
    if len(order) != node_count:
        raise ValueError("the graph has a cycle")
    return order, parents
