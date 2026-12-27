"""a033: fewest bulk replacements to make values contiguous."""

from collections import Counter
from typing import Sequence


def _groups(values: Sequence[int]) -> list[list[int]]:
    """Group distinct values whose spans overlap, directly or through a chain.

    Groups run left to right, and values inside a group are listed by first
    position. Every group must end up holding a single value.
    """
    last = {value: i for i, value in enumerate(values)}
    groups: list[list[int]] = []
    seen: set[int] = set()
    reach = -1  # last index covered by the current group
    for i, value in enumerate(values):
        if value in seen:
            continue
        seen.add(value)
        # Different values never share an index, so i == reach cannot happen
        # for a new value. Only i > reach opens a new group.
        if i > reach:
            groups.append([])
        groups[-1].append(value)
        reach = max(reach, last[value])
    return groups


def fewest_replacements(values: Sequence[int]) -> int:
    """Return the fewest operations that leave each remaining value in one run."""
    return sum(len(group) - 1 for group in _groups(values))


def replacement_steps(values: Sequence[int]) -> list[tuple[int, int]]:
    """Return a shortest list of operations (x, y) in the order to apply them.

    Ties keep the value that appears first. Operations are listed by the first
    position of x, and each value is changed at most once.
    """
    return [(x, group[0]) for group in _groups(values) for x in group[1:]]


def fewest_replacements_and_changes(values: Sequence[int]) -> tuple[int, int]:
    """Return (operations, changes).

    The first number is the fewest operations. The second is the smallest total
    number of element changes among plans that use that many operations.
    """
    counts = Counter(values)
    operations = 0
    changes = 0
    for group in _groups(values):
        sizes = [counts[value] for value in group]
        operations += len(group) - 1
        changes += sum(sizes) - max(sizes)  # keep the most frequent value
    return operations, changes


def fewest_replacements_on_ring(values: Sequence[int]) -> int:
    """Return the fewest operations when the last element is next to the first."""
    row = list(values)
    best = fewest_replacements(row)
    for start in range(1, len(row)):
        if best == 0:
            break
        # A cut between equal neighbors puts that value at both ends, which
        # is the worst case, so it can be skipped.
        if row[start] != row[start - 1]:
            best = min(best, fewest_replacements(row[start:] + row[:start]))
    return best


def running_fewest_replacements(values: Sequence[int]) -> list[int]:
    """Return one answer per prefix: entry i covers values[0] to values[i]."""
    first: dict[int, int] = {}
    starts: list[int] = []  # start index of each current group, left to right
    answers: list[int] = []
    for i, value in enumerate(values):
        if value not in first:
            first[value] = i
            starts.append(i)
        else:
            # The span of this value now reaches i, so it absorbs every group
            # that started after the value's first position.
            while starts[-1] > first[value]:
                starts.pop()
        answers.append(len(first) - len(starts))
    return answers
