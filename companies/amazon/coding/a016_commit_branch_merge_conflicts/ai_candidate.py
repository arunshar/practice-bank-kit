"""Merge two commit branches with the fewest priority conflicts.

Conflicts inside one branch are the same in every valid merge, so they are
counted once with a merge sort in O(n log n) time. Conflicts between the
branches are minimized with dynamic programming over prefixes in O(n * m) time
and O(min(n, m)) space.
"""

from __future__ import annotations

from typing import Sequence

Run = tuple[str, int]


def get_minimum_conflicts(primary: str, secondary: str) -> int:
    """Return the fewest conflicts over all order-preserving merges."""
    inside = count_conflicts(primary) + count_conflicts(secondary)
    return inside + minimum_cross_conflicts(primary, secondary)


def count_conflicts(merged: str) -> int:
    """Return the number of pairs i < j with merged[i] > merged[j]."""
    _, conflicts = _sort_and_count(list(merged))
    return conflicts


def _sort_and_count(items: list[str]) -> tuple[list[str], int]:
    """Sort items and count the pairs that were out of order."""
    if len(items) < 2:
        return items, 0
    middle = len(items) // 2
    left, left_conflicts = _sort_and_count(items[:middle])
    right, right_conflicts = _sort_and_count(items[middle:])
    conflicts = left_conflicts + right_conflicts

    ordered: list[str] = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            ordered.append(left[i])
            i += 1
        else:
            # Every commit still waiting on the left is greater than right[j].
            conflicts += len(left) - i
            ordered.append(right[j])
            j += 1
    ordered.extend(left[i:])
    ordered.extend(right[j:])
    return ordered, conflicts


def minimum_cross_conflicts(primary: str, secondary: str) -> int:
    """Return the fewest conflicts between commits of different branches."""
    # The problem is symmetric, so keep the row for the shorter branch.
    if len(secondary) > len(primary):
        primary, secondary = secondary, primary

    # best[j] is the optimum for the primary prefix so far and secondary[:j].
    best = [0] * (len(secondary) + 1)
    # greater_primary[j] is the number of primary commits above secondary[j].
    greater_primary = [0] * len(secondary)

    for commit in primary:
        greater_secondary = 0
        current = 0
        for j, other in enumerate(secondary):
            if other > commit:
                greater_secondary += 1
            primary_last = best[j + 1] + greater_secondary
            secondary_last = current + greater_primary[j]
            current = min(primary_last, secondary_last)
            best[j + 1] = current
            if commit > other:
                greater_primary[j] += 1
    return best[-1]


def best_merge(primary: str, secondary: str) -> str:
    """Return a merge with the fewest conflicts, preferring primary on ties."""
    n, m = len(primary), len(secondary)

    # rest[i][j] is the fewest cross conflicts among primary[i:] and
    # secondary[j:]. The commit taken first pays for every smaller commit of
    # the other branch that still has to come.
    rest = [[0] * (m + 1) for _ in range(n + 1)]
    take_primary = [[True] * (m + 1) for _ in range(n + 1)]
    smaller_primary = [0] * m
    for i in range(n - 1, -1, -1):
        smaller_secondary = 0
        for j in range(m - 1, -1, -1):
            if secondary[j] < primary[i]:
                smaller_secondary += 1
            elif primary[i] < secondary[j]:
                smaller_primary[j] += 1
            primary_first = rest[i + 1][j] + smaller_secondary
            secondary_first = rest[i][j + 1] + smaller_primary[j]
            take_primary[i][j] = primary_first <= secondary_first
            rest[i][j] = min(primary_first, secondary_first)

    merged: list[str] = []

    def build(i: int, j: int) -> None:
        """Append the best merge of primary[i:] and secondary[j:]."""
        if i == n or j == m:
            merged.append(primary[i:] + secondary[j:])
        elif take_primary[i][j]:
            merged.append(primary[i])
            build(i + 1, j)
        else:
            merged.append(secondary[j])
            build(i, j + 1)

    build(0, 0)
    return "".join(merged)


def _check_runs(runs: Sequence[Run]) -> None:
    for priority, count in runs:
        if not isinstance(priority, str) or len(priority) != 1:
            raise ValueError("a priority must be a single character")
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise ValueError("a run count must be an integer of at least 1")


def _conflicts_inside_runs(runs: Sequence[Run]) -> int:
    """Return the conflicts between the runs of one branch."""
    placed: dict[str, int] = {}
    conflicts = 0
    for priority, count in runs:
        greater = sum(size for other, size in placed.items() if other > priority)
        conflicts += count * greater
        placed[priority] = count
    return conflicts


def minimum_conflicts_of_runs(
    primary_runs: Sequence[Run], secondary_runs: Sequence[Run]
) -> int:
    """Return the fewest conflicts when each branch is a list of runs.

    A run (priority, count) stands for count equal commits in a row. An optimal
    merge never has to split a run, so each run is one weighted item. Raise
    ValueError when a run is malformed.
    """
    _check_runs(primary_runs)
    _check_runs(secondary_runs)

    best = [0] * (len(secondary_runs) + 1)
    greater_primary = [0] * len(secondary_runs)
    for priority, count in primary_runs:
        greater_secondary = 0
        current = 0
        for j, (other, other_count) in enumerate(secondary_runs):
            if other > priority:
                greater_secondary += other_count
            elif priority > other:
                greater_primary[j] += count
            primary_last = best[j + 1] + count * greater_secondary
            secondary_last = current + other_count * greater_primary[j]
            current = min(primary_last, secondary_last)
            best[j + 1] = current

    inside = _conflicts_inside_runs(primary_runs) + _conflicts_inside_runs(secondary_runs)
    return best[-1] + inside
