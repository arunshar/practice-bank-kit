"""Rebuild DNA strings from tagged fragments.

Labeled fragments are chained through a dictionary keyed by start_id. Unlabeled
fragments are edges of an undirected multigraph, and an iterative Hierholzer
traversal finds the walk that uses each edge once.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Callable, Iterable, NamedTuple


class Sequence(NamedTuple):
    """One fragment: two tags and the text between them."""

    start_id: str
    end_id: str
    payload: str


class Report(NamedTuple):
    """The result of analyze_fragments.

    clean: True when no fragment is ambiguous.
    chains: the string of each clean group, ordered by earliest fragment.
    ambiguous: the fragments of all other groups, in input order.
    """

    clean: bool
    chains: list[str]
    ambiguous: list[Sequence]


ReadBackward = Callable[[str], str]

_COMPLEMENT = {"A": "T", "T": "A", "C": "G", "G": "C"}


def reverse_payload(payload: str) -> str:
    """Return the payload with its characters in the opposite order."""
    return payload[::-1]


def reverse_complement(payload: str) -> str:
    """Return the opposite DNA strand, read backward."""
    for base in payload:
        if base not in _COMPLEMENT:
            raise ValueError(f"not a DNA base: {base!r}")
    return "".join(_COMPLEMENT[base] for base in reversed(payload))


def shotgun_sequence(sequences: Iterable[Sequence]) -> str:
    """Part 1: join the payloads in the single order that uses every fragment."""
    chains = assemble_directed_chains(sequences)
    if not chains:
        return ""
    if len(chains) > 1:
        raise ValueError("the fragments form more than one chain")
    return chains[0]


def assemble_undirected(
    sequences: Iterable[Sequence], read_backward: ReadBackward = reverse_payload
) -> str:
    """Part 2: join the payloads along a walk that uses every fragment once.

    Fragments may be read from either side. Raise ValueError when no walk exists.
    """
    fragments = _parse(sequences)
    if not fragments:
        return ""
    return _euler_walk(fragments, list(range(len(fragments))), read_backward)


def assemble_chains(
    sequences: Iterable[Sequence], read_backward: ReadBackward = reverse_payload
) -> list[str]:
    """Part 3: assemble each connected group, ordered by its earliest fragment."""
    fragments = _parse(sequences)
    return [
        _euler_walk(fragments, group, read_backward)
        for group in _connected_groups(fragments)
    ]


def assemble_directed_chains(sequences: Iterable[Sequence]) -> list[str]:
    """Part 3 with labeled ends: assemble every chain, in input order.

    Raise ValueError on a repeated start_id, a repeated end_id or a closed ring.
    """
    fragments = _parse(sequences)
    by_start = {fragment.start_id: fragment for fragment in fragments}
    end_ids = {fragment.end_id for fragment in fragments}
    if len(by_start) != len(fragments):
        raise ValueError("a start_id is used twice")
    if len(end_ids) != len(fragments):
        raise ValueError("an end_id is used twice")

    chains: list[str] = []
    visited = 0
    for head in fragments:
        if head.start_id in end_ids:
            continue
        pieces: list[str] = []
        current: Sequence | None = head
        while current is not None:
            pieces.append(current.payload)
            current = by_start.get(current.end_id)
        visited += len(pieces)
        chains.append("".join(pieces))

    if visited != len(fragments):
        raise ValueError("some fragments form a closed ring")
    return chains


def analyze_fragments(
    sequences: Iterable[Sequence], read_backward: ReadBackward = reverse_payload
) -> Report:
    """Variant: assemble the clean groups and list the ambiguous fragments.

    A group is clean when it is an open line: two tags are used once, and every
    other tag joins exactly two fragment ends.
    """
    fragments = _parse(sequences)
    chains: list[str] = []
    ambiguous: list[int] = []
    for group in _connected_groups(fragments):
        degree: Counter[str] = Counter()
        for index in group:
            degree[fragments[index].start_id] += 1
            degree[fragments[index].end_id] += 1
        loose_ends = sum(1 for count in degree.values() if count == 1)
        if loose_ends == 2 and max(degree.values()) <= 2:
            chains.append(_euler_walk(fragments, group))
        else:
            ambiguous.extend(group)
    ambiguous.sort()
    return Report(not ambiguous, chains, [fragments[index] for index in ambiguous])


def _parse(sequences: Iterable[Sequence]) -> list[Sequence]:
    """Validate the records and drop exact repeats, keeping input order."""
    unique: dict[Sequence, None] = {}
    for record in sequences:
        if not isinstance(record, (tuple, list)) or len(record) != 3:
            raise ValueError("a fragment needs start_id, end_id and payload")
        if not all(isinstance(field, str) for field in record):
            raise ValueError("tags and payloads must be strings")
        fragment = Sequence(*record)
        if not fragment.start_id or not fragment.end_id:
            raise ValueError("a tag must not be empty")
        unique.setdefault(fragment)
    return list(unique)


def _connected_groups(fragments: list[Sequence]) -> list[list[int]]:
    """Group fragment indices that share tags, using union-find over the tags."""
    parent: dict[str, str] = {}

    def find(tag: str) -> str:
        parent.setdefault(tag, tag)
        while parent[tag] != tag:
            parent[tag] = parent[parent[tag]]
            tag = parent[tag]
        return tag

    size: Counter[str] = Counter()
    for start, end, _ in fragments:
        a, b = find(start), find(end)
        if a != b:
            if size[a] < size[b]:
                a, b = b, a
            parent[b] = a
            size[a] += size[b] + 1

    groups: dict[str, list[int]] = {}
    for index, fragment in enumerate(fragments):
        groups.setdefault(find(fragment.start_id), []).append(index)
    return list(groups.values())


def _choose_start(fragments: list[Sequence], group: list[int]) -> str:
    """Return the tag where the walk begins.

    An Eulerian walk needs zero or two tags of odd degree.
    """
    degree: Counter[str] = Counter()
    balance: Counter[str] = Counter()
    for index in group:
        start, end, _ = fragments[index]
        degree[start] += 1
        degree[end] += 1
        balance[start] += 1
        balance[end] -= 1
    odd = [tag for tag, count in degree.items() if count % 2 == 1]
    if len(odd) not in (0, 2):
        raise ValueError("no walk uses every fragment once")
    if not odd:
        return fragments[group[0]].start_id
    return max(odd, key=lambda tag: balance[tag])


def _euler_walk(
    fragments: list[Sequence],
    group: list[int],
    read_backward: ReadBackward = reverse_payload,
) -> str:
    """Run an iterative Hierholzer traversal and join the payloads it visits."""
    start = _choose_start(fragments, group)

    edges: defaultdict[str, list[tuple[int, str, bool]]] = defaultdict(list)
    for index in reversed(group):
        left, right, _ = fragments[index]
        edges[left].append((index, right, True))
        if left != right:
            edges[right].append((index, left, False))

    used: set[int] = set()
    stack: list[tuple[str, str]] = [(start, "")]
    pieces: list[str] = []
    while stack:
        tag, piece = stack[-1]
        options = edges[tag]
        while options and options[-1][0] in used:
            options.pop()
        if options:
            index, other, forward = options.pop()
            used.add(index)
            payload = fragments[index].payload
            stack.append((other, payload if forward else read_backward(payload)))
        else:
            stack.pop()
            pieces.append(piece)
    return "".join(reversed(pieces))
