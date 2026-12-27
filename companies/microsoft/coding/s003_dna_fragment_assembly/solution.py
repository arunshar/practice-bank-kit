"""s003: rebuild strings from fragments that carry a tag at each end."""

from __future__ import annotations

from collections import Counter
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


def reverse_payload(payload: str) -> str:
    """Return the payload with its characters in the opposite order."""
    return payload[::-1]


def reverse_complement(payload: str) -> str:
    """Return the text of the opposite DNA strand, read backward.

    A pairs with T, and C pairs with G. Raise ValueError on any other character.
    """
    pairs = {"A": "T", "T": "A", "C": "G", "G": "C"}
    try:
        return "".join(pairs[base] for base in reversed(payload))
    except KeyError as error:
        raise ValueError(f"not a DNA base: {error.args[0]!r}") from None


def shotgun_sequence(sequences: Iterable[Sequence]) -> str:
    """Part 1: return the payloads joined in the one order that uses every fragment.

    A fragment is followed by the fragment whose start_id equals its end_id.
    Return "" for no fragments. Raise ValueError when no such single order exists.
    """
    chains = assemble_directed_chains(sequences)
    if len(chains) > 1:
        raise ValueError("the fragments form more than one chain")
    return chains[0] if chains else ""


def assemble_undirected(
    sequences: Iterable[Sequence], read_backward: ReadBackward = reverse_payload
) -> str:
    """Part 2: return the string of a walk that uses every fragment once.

    A fragment may be read from either side, and read_backward gives its text
    when it is read from end_id to start_id. The Assumptions in question.md fix
    which walk is returned. Return "" for no fragments. Raise ValueError when no
    such walk exists.
    """
    fragments = _clean_input(sequences)
    if not fragments:
        return ""
    # A disconnected input fails inside _walk, because fragments stay unused.
    return _walk(fragments, range(len(fragments)), read_backward)


def assemble_chains(
    sequences: Iterable[Sequence], read_backward: ReadBackward = reverse_payload
) -> list[str]:
    """Part 3: return one string for every separate group of fragments.

    Each group follows the rules of assemble_undirected. The strings are ordered
    by the earliest fragment of each group. Raise ValueError when some group has
    no walk that uses all of its fragments.
    """
    fragments = _clean_input(sequences)
    return [_walk(fragments, group, read_backward) for group in _groups(fragments)]


def assemble_directed_chains(sequences: Iterable[Sequence]) -> list[str]:
    """Part 3 with labeled ends: return the string of every chain.

    Chains are ordered by their earliest fragment in the input. Raise ValueError
    on a repeated start_id, a repeated end_id or a closed ring.
    """
    fragments = _clean_input(sequences)
    by_start: dict[str, int] = {}
    end_ids: set[str] = set()
    for index, fragment in enumerate(fragments):
        if fragment.start_id in by_start:
            raise ValueError(f"start_id {fragment.start_id!r} is used twice")
        if fragment.end_id in end_ids:
            raise ValueError(f"end_id {fragment.end_id!r} is used twice")
        by_start[fragment.start_id] = index
        end_ids.add(fragment.end_id)

    chains: list[tuple[int, str]] = []
    used = 0
    for head, fragment in enumerate(fragments):
        if fragment.start_id in end_ids:
            continue  # Another fragment comes before this one.
        order: list[int] = []
        current: int | None = head
        while current is not None:
            order.append(current)
            current = by_start.get(fragments[current].end_id)
        used += len(order)
        text = "".join(fragments[i].payload for i in order)
        chains.append((min(order), text))
    # A ring has no head, so its fragments were never visited.
    if used != len(fragments):
        raise ValueError("some fragments form a closed ring")
    return [text for _, text in sorted(chains)]


def analyze_fragments(
    sequences: Iterable[Sequence], read_backward: ReadBackward = reverse_payload
) -> Report:
    """Variant: separate the clean groups from the ambiguous fragments.

    A group is clean when it is an open line of fragments with no branch and no
    ring. A group that is not clean does not raise an error.
    """
    fragments = _clean_input(sequences)
    chains: list[str] = []
    ambiguous: list[int] = []
    for group in _groups(fragments):
        uses = Counter(
            tag for i in group for tag in (fragments[i].start_id, fragments[i].end_id)
        )
        # The group is connected. With no tag above 2 it is a line or a ring,
        # and only a line has tags that are used once.
        is_line = max(uses.values()) <= 2 and 1 in uses.values()
        if is_line:
            chains.append(_walk(fragments, group, read_backward))
        else:
            ambiguous.extend(group)
    return Report(not ambiguous, chains, [fragments[i] for i in sorted(ambiguous)])


def _clean_input(sequences: Iterable[Sequence]) -> list[Sequence]:
    """Validate every record and keep the first copy of each repeated one."""
    kept: dict[Sequence, None] = {}  # A dict keeps insertion order.
    for record in sequences:
        if not isinstance(record, (tuple, list)) or len(record) != 3:
            raise ValueError("a fragment needs start_id, end_id and payload")
        if not all(isinstance(field, str) for field in record):
            raise ValueError("tags and payloads must be strings")
        fragment = Sequence(*record)
        if not fragment.start_id or not fragment.end_id:
            raise ValueError("a tag must not be empty")
        kept.setdefault(fragment)
    return list(kept)


def _groups(fragments: list[Sequence]) -> list[list[int]]:
    """Return the connected groups as sorted index lists, earliest group first."""
    at_tag: dict[str, list[int]] = {}
    for index, fragment in enumerate(fragments):
        at_tag.setdefault(fragment.start_id, []).append(index)
        at_tag.setdefault(fragment.end_id, []).append(index)

    seen = [False] * len(fragments)
    groups: list[list[int]] = []
    for first in range(len(fragments)):
        if seen[first]:
            continue
        seen[first] = True
        group = [first]
        for index in group:  # The list grows while we scan it, like a queue.
            for tag in fragments[index][:2]:
                # pop() empties each tag once, so the scan stays linear.
                for neighbor in at_tag.pop(tag, ()):
                    if not seen[neighbor]:
                        seen[neighbor] = True
                        group.append(neighbor)
        groups.append(sorted(group))
    return groups


def _start_tag(fragments: list[Sequence], group: Iterable[int]) -> str:
    """Pick the first tag of the walk, or raise ValueError when none can work."""
    degree: Counter[str] = Counter()
    balance: Counter[str] = Counter()  # start_id uses minus end_id uses
    first_tag = ""
    for index in group:
        start, end, _ = fragments[index]
        first_tag = first_tag or start
        degree[start] += 1
        degree[end] += 1
        balance[start] += 1
        balance[end] -= 1
    odd = [tag for tag, count in degree.items() if count % 2]
    if not odd:
        return first_tag
    if len(odd) != 2:
        raise ValueError("no walk uses every fragment once")
    # Counter keeps first-seen order, and max keeps the first of equal items.
    return max(odd, key=lambda tag: balance[tag])


def _walk(
    fragments: list[Sequence], group: Iterable[int], read_backward: ReadBackward
) -> str:
    """Hierholzer's algorithm with an explicit stack, on the given fragments."""
    group = list(group)  # Indices in increasing order.
    start = _start_tag(fragments, group)

    # tag -> (fragment index, tag on the other side, read as written?)
    links: dict[str, list[tuple[int, str, bool]]] = {}
    for index in group:
        left, right, _ = fragments[index]
        links.setdefault(left, []).append((index, right, True))
        if left != right:
            links.setdefault(right, []).append((index, left, False))

    next_link = dict.fromkeys(links, 0)
    used: set[int] = set()
    # Each entry holds a tag and the fragment that led to it.
    stack: list[tuple[str, int, bool]] = [(start, -1, True)]
    backward_order: list[tuple[int, bool]] = []
    while stack:
        tag, index, forward = stack[-1]
        options = links[tag]
        position = next_link[tag]
        while position < len(options) and options[position][0] in used:
            position += 1
        if position < len(options):
            chosen, other, as_written = options[position]
            used.add(chosen)
            next_link[tag] = position + 1
            stack.append((other, chosen, as_written))
        else:
            # Nothing is left here, so this fragment is final in the walk.
            next_link[tag] = position
            stack.pop()
            if index >= 0:
                backward_order.append((index, forward))

    if len(backward_order) != len(group):
        raise ValueError("the fragments are not all connected")
    pieces = []
    for index, forward in reversed(backward_order):
        payload = fragments[index].payload
        pieces.append(payload if forward else read_backward(payload))
    return "".join(pieces)
