"""a016: merge two commit branches with the fewest priority conflicts."""

from __future__ import annotations

from typing import Sequence

Run = tuple[str, int]


def get_minimum_conflicts(primary: str, secondary: str) -> int:
    """Return the fewest conflicts over all order-preserving merges."""
    # The order inside a branch is fixed, so its own conflicts are a constant.
    return (
        count_conflicts(primary)
        + count_conflicts(secondary)
        + minimum_cross_conflicts(primary, secondary)
    )


def count_conflicts(merged: str) -> int:
    """Return the number of pairs i < j with merged[i] > merged[j]."""
    # Bottom-up merge sort. When a right item is placed before the remaining
    # left items, it forms one conflict with each of them.
    items = list(merged)
    size = len(items)
    conflicts = 0
    width = 1
    while width < size:
        ordered: list[str] = []
        for start in range(0, size, 2 * width):
            left = items[start:start + width]
            right = items[start + width:start + 2 * width]
            i = j = 0
            while i < len(left) and j < len(right):
                if left[i] <= right[j]:  # A tie is not a conflict.
                    ordered.append(left[i])
                    i += 1
                else:
                    conflicts += len(left) - i
                    ordered.append(right[j])
                    j += 1
            ordered.extend(left[i:])
            ordered.extend(right[j:])
        items = ordered
        width *= 2
    return conflicts


def minimum_cross_conflicts(primary: str, secondary: str) -> int:
    """Return the fewest conflicts between commits of different branches.

    Conflicts between two commits of the same branch are not counted.
    """
    # The problem is symmetric, so the shorter branch gets the stored row.
    if len(secondary) > len(primary):
        primary, secondary = secondary, primary

    # best[j] is the answer for the primary commits handled so far and the
    # first j secondary commits. With no primary commit, every entry is 0.
    best = [0] * (len(secondary) + 1)
    # greater_primary[j] counts handled primary commits > secondary[j].
    greater_primary = [0] * len(secondary)

    for commit in primary:
        greater_secondary = 0  # secondary commits up to j that are > commit
        current = 0  # best[0] stays 0, because one branch alone has no cross pair
        for j, other in enumerate(secondary):
            if commit > other:
                greater_primary[j] += 1
            elif other > commit:
                greater_secondary += 1
            # Either `commit` is last in the merged prefix, or `other` is.
            primary_last = best[j + 1] + greater_secondary
            secondary_last = current + greater_primary[j]
            current = min(primary_last, secondary_last)
            best[j + 1] = current
    return best[-1]


def best_merge(primary: str, secondary: str) -> str:
    """Return a merge with the fewest conflicts.

    When several merges are equally good, the next commit comes from primary
    whenever a best merge still allows it.
    """
    n, m = len(primary), len(secondary)
    # Work from the end. rest[j] is the fewest cross conflicts among
    # primary[i:] and secondary[j:]. The first commit taken from them pays for
    # the smaller commits of the other branch that still have to come.
    rest = [0] * (m + 1)
    smaller_primary = [0] * m  # commits of primary[i:] that are < secondary[j]
    take_primary = [bytearray(m + 1) for _ in range(n)]

    for i in range(n - 1, -1, -1):
        commit = primary[i]
        smaller_secondary = 0  # commits of secondary[j:] that are < commit
        take_primary[i][m] = 1  # secondary is used up
        for j in range(m - 1, -1, -1):
            other = secondary[j]
            if other < commit:
                smaller_secondary += 1
            elif commit < other:
                smaller_primary[j] += 1
            primary_first = rest[j] + smaller_secondary
            secondary_first = rest[j + 1] + smaller_primary[j]
            if primary_first <= secondary_first:  # A tie goes to primary.
                take_primary[i][j] = 1
                rest[j] = primary_first
            else:
                rest[j] = secondary_first

    merged: list[str] = []
    i = j = 0
    while i < n:
        if take_primary[i][j]:
            merged.append(primary[i])
            i += 1
        else:
            merged.append(secondary[j])
            j += 1
    merged.extend(secondary[j:])
    return "".join(merged)


def _check_runs(runs: Sequence[Run]) -> None:
    for priority, count in runs:
        if not isinstance(priority, str) or len(priority) != 1:
            raise ValueError("a priority must be a single character")
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise ValueError("a run count must be an integer of at least 1")


def _conflicts_inside_runs(runs: Sequence[Run]) -> int:
    seen: dict[str, int] = {}
    conflicts = 0
    for priority, count in runs:
        greater = sum(c for p, c in seen.items() if p > priority)
        conflicts += count * greater
        seen[priority] = seen.get(priority, 0) + count
    return conflicts


def minimum_conflicts_of_runs(
    primary_runs: Sequence[Run], secondary_runs: Sequence[Run]
) -> int:
    """Return the fewest conflicts when each branch is a list of runs.

    A run (priority, count) stands for count equal commits in a row. Raise
    ValueError when a priority is not a single character or when a count is
    not an integer of at least 1.
    """
    _check_runs(primary_runs)
    _check_runs(secondary_runs)

    # This is the same recurrence as before, with whole runs as the items.
    best = [0] * (len(secondary_runs) + 1)
    greater_primary = [0] * len(secondary_runs)
    for priority, count in primary_runs:
        greater_secondary = 0
        current = 0
        for j, (other, other_count) in enumerate(secondary_runs):
            if priority > other:
                greater_primary[j] += count
            elif other > priority:
                greater_secondary += other_count
            current = min(
                best[j + 1] + count * greater_secondary,
                current + other_count * greater_primary[j],
            )
            best[j + 1] = current
    return (
        best[-1]
        + _conflicts_inside_runs(primary_runs)
        + _conflicts_inside_runs(secondary_runs)
    )
