"""Rearrange a string so that equal characters are never neighbors (a063)."""

from __future__ import annotations

import heapq
from collections import Counter

# Returned when no valid arrangement exists.
NO_ARRANGEMENT = ""


def _require_text(text: str) -> None:
    if not isinstance(text, str):
        raise TypeError("text must be a string")


def _group(text: str, ignore_case: bool) -> list[list[str]]:
    """Collect the characters that count as equal, keeping their own case."""
    groups: dict[str, list[str]] = {}
    for char in text:
        key = char.casefold() if ignore_case else char
        groups.setdefault(key, []).append(char)
    return list(groups.values())


def rearrange(text: str, ignore_case: bool = False) -> str:
    """Return any order of text in which no two neighbors are equal.

    Every input character is used exactly once and keeps its case. Return
    NO_ARRANGEMENT when no such order exists. With ignore_case=True,
    characters that differ only in case count as equal.
    """
    _require_text(text)
    if not text:
        return ""
    groups = _group(text, ignore_case)
    top = max(range(len(groups)), key=lambda i: len(groups[i]))
    if len(groups[top]) > (len(text) + 1) // 2:
        return NO_ARRANGEMENT

    # The most common group must go first. The order of the rest is free.
    groups[0], groups[top] = groups[top], groups[0]
    ordered = [char for group in groups for char in group]

    # Fill positions 0, 2, 4, ... and then 1, 3, 5, ...
    result = [""] * len(text)
    even_count = (len(text) + 1) // 2
    result[0::2] = ordered[:even_count]
    result[1::2] = ordered[even_count:]
    return "".join(result)


def rearrange_left_to_right(text: str) -> str:
    """Return any order of text in which no two neighbors are equal.

    The contract matches rearrange with its default options, and the output
    is decided one character at a time from the left. Return NO_ARRANGEMENT
    when no such order exists.
    """
    if not can_rearrange(text):
        return NO_ARRANGEMENT
    # heapq is a min-heap, so counts are stored as negative numbers.
    heap = [(-count, char) for char, count in Counter(text).items()]
    heapq.heapify(heap)
    result: list[str] = []
    held: tuple[int, str] | None = None  # the character that was just used
    while heap:
        negative_count, char = heapq.heappop(heap)
        result.append(char)
        if held is not None:
            heapq.heappush(heap, held)  # it is safe to use again
        held = (negative_count + 1, char) if negative_count < -1 else None
    return "".join(result)


def rearrange_with_gap(text: str, gap: int) -> str:
    """Return any order of text where equal characters are gap or more apart.

    The distance between positions i and j is abs(i - j), so gap=1 allows any
    order and gap=2 forbids equal neighbors. Return NO_ARRANGEMENT when no
    such order exists. Raise ValueError when gap is not an integer of at
    least 1.
    """
    _require_text(text)
    if isinstance(gap, bool) or not isinstance(gap, int) or gap < 1:
        raise ValueError("gap must be an integer of at least 1")
    counts = Counter(text)
    largest = max(counts.values(), default=0)
    if largest <= 1:
        return text  # all characters are distinct

    leaders = [char for char, count in counts.items() if count == largest]
    block_count = largest - 1
    if block_count * gap + len(leaders) > len(text):
        return NO_ARRANGEMENT

    # Each block starts with all leaders, and one last set of leaders ends
    # the string. The other characters are dealt over the blocks in turn.
    blocks = [list(leaders) for _ in range(block_count)]
    # Characters with exactly block_count copies go first, so that each one
    # takes the same place in every block.
    full = [c for c, count in counts.items() if count == block_count]
    rest = [c for c, count in counts.items() if count < block_count]
    turn = 0
    for char in full + rest:
        for _ in range(counts[char]):
            blocks[turn % block_count].append(char)
            turn += 1
    blocks.append(leaders)
    return "".join(char for block in blocks for char in block)


def rearrange_smallest(text: str) -> str:
    """Return the first order, by code point, with no two equal neighbors.

    Return NO_ARRANGEMENT when no such order exists.
    """
    if not can_rearrange(text):
        return NO_ARRANGEMENT
    counts = Counter(text)
    # Two heaps hold each character once. Entries may be outdated, because only
    # the counts change. An entry is corrected when it reaches the top.
    by_char = sorted(counts)  # a sorted list is a valid heap
    by_count = [(-count, char) for char, count in counts.items()]
    heapq.heapify(by_count)

    def smallest_left() -> str:
        while not counts[by_char[0]]:
            heapq.heappop(by_char)
        return by_char[0]

    result: list[str] = []
    previous = ""
    for remaining in range(len(text), 0, -1):
        while -by_count[0][0] != counts[by_count[0][1]]:
            char = by_count[0][1]
            heapq.heapreplace(by_count, (-counts[char], char))
        largest, choice = -by_count[0][0], by_count[0][1]
        # A character that fills more than half of what is left must go now.
        if 2 * largest <= remaining:
            choice = smallest_left()
            if choice == previous:
                heapq.heappop(by_char)
                choice = smallest_left()
                heapq.heappush(by_char, previous)
        result.append(choice)
        counts[choice] -= 1
        previous = choice
    return "".join(result)


def min_insertions(text: str) -> int:
    """Return the fewest characters to add so that a valid order exists.

    The added characters may be any characters. Return 0 when text already
    has an order with no two equal neighbors.
    """
    _require_text(text)
    largest = max(Counter(text).values(), default=0)
    return max(0, 2 * largest - 1 - len(text))


def can_rearrange(text: str, ignore_case: bool = False) -> bool:
    """Return True when some order of text has no two equal neighbors.

    The empty string returns True. With ignore_case=True, characters that
    differ only in case count as equal.
    """
    _require_text(text)
    largest = max((len(g) for g in _group(text, ignore_case)), default=0)
    # Copies of one character need a separator between each pair.
    return largest <= (len(text) + 1) // 2
