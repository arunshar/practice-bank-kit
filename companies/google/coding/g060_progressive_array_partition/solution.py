"""g060: Progressive array partitioning.

Stage 1 checks that every distinct value appears a different number of times.
Stage 2 checks that the array splits into straights of consecutive integers.
All functions use only the standard library and accept any Python integers.
"""

from __future__ import annotations

from collections import Counter
from typing import Dict, List, Optional, Sequence


# ---------------------------------------------------------------------------
# Shared data model: one count per distinct value.
# Both stages start from this map, so Stage 2 reuses Stage 1's work.
# ---------------------------------------------------------------------------
def value_counts(nums: Sequence[int]) -> Dict[int, int]:
    """Return a map from each distinct value to how often it appears."""
    return dict(Counter(nums))


# ---------------------------------------------------------------------------
# Stage 1
# ---------------------------------------------------------------------------
def has_unique_group_sizes(nums: Sequence[int]) -> bool:
    """Return True when every distinct value has a different count.

    Time O(n), space O(u) for u distinct values.
    """
    counts = value_counts(nums)
    seen: set[int] = set()
    for size in counts.values():
        if size in seen:
            return False
        seen.add(size)
    return True


def min_deletions_for_unique_sizes(nums: Sequence[int]) -> int:
    """Follow-up: fewest deletions so that all nonzero group sizes differ.

    Sort the sizes from largest to smallest. Each size may be at most one less
    than the size kept just before it, and a size of 0 means the group vanished.
    Time O(n + u log u), space O(u).
    """
    sizes = sorted(value_counts(nums).values(), reverse=True)
    deletions = 0
    cap = sizes[0] if sizes else 0  # The largest size still allowed for the next group.
    for size in sizes:
        keep = min(size, cap)
        deletions += size - keep
        cap = max(keep - 1, 0)
    return deletions


# ---------------------------------------------------------------------------
# Stage 2, base: every straight has exactly k elements (k is given).
# ---------------------------------------------------------------------------
def _consume_straights(
    counts: Dict[int, int], k: int, keys: Optional[List[int]] = None
) -> bool:
    """Greedily remove straights of length k from a count map (mutates it).

    The smallest remaining value x cannot sit in the middle of any straight,
    because nothing smaller remains to come before it. So all c copies of x
    must each start a straight x, x+1, ..., x+k-1. Pass the sorted keys in
    `keys` to avoid sorting again when the caller tries several lengths.
    """
    for x in (sorted(counts) if keys is None else keys):
        c = counts[x]
        if c == 0:
            continue
        for v in range(x, x + k):
            have = counts.get(v, 0)
            if have < c:
                return False
            counts[v] = have - c
    return True


def can_split_into_straights(nums: Sequence[int], k: int) -> bool:
    """Return True when nums splits into straights of exactly k consecutive values.

    Time O(n + u log u). Each group start with c copies removes c*k >= k
    elements, so the inner loop does at most n units of work in total.
    Space O(u).
    """
    if k <= 0:
        raise ValueError("k must be a positive integer")
    if len(nums) % k != 0:
        return False
    return _consume_straights(value_counts(nums), k)


def split_into_straights(nums: Sequence[int], k: int) -> List[List[int]]:
    """Variant 4: return the straights themselves, or [] when no split exists.

    An empty input returns [] as well, and callers can tell the cases apart
    with len(nums). Groups come out in ascending order of their first value.
    """
    if k <= 0:
        raise ValueError("k must be a positive integer")
    if len(nums) % k != 0:
        return []
    counts = value_counts(nums)
    groups: List[List[int]] = []
    for x in sorted(counts):
        c = counts[x]
        if c == 0:
            continue
        for v in range(x, x + k):
            have = counts.get(v, 0)
            if have < c:
                return []
            counts[v] = have - c
        run = list(range(x, x + k))
        groups.extend(list(run) for _ in range(c))
    return groups


# ---------------------------------------------------------------------------
# Stage 2, Variant 2: one shared length L >= 2 that the solver may choose.
# ---------------------------------------------------------------------------
def can_split_equal_straights_any_length(nums: Sequence[int], min_len: int = 2) -> bool:
    """Return True when some length L >= min_len splits nums into straights of length L.

    L must divide n and cannot exceed the number of distinct values u, because
    a straight holds L different values. We try each such divisor, and the
    keys are sorted once. Each try costs O(n + u) for the copy and the greedy.
    Time O(d(n) * (n + u) + u log u), which is O(d(n) * n + u log u) because
    u <= n. Here d(n) is the divisor count of n (small).
    """
    n = len(nums)
    if n == 0:
        return True
    counts = value_counts(nums)
    u = len(counts)
    keys = sorted(counts)  # Sort once and share the order across every length.
    for length in range(max(min_len, 1), u + 1):
        if n % length == 0 and _consume_straights(dict(counts), length, keys):
            return True
    return False


# ---------------------------------------------------------------------------
# Stage 2, Variant 3: straights of any length, each at least m long.
# ---------------------------------------------------------------------------
def can_split_min_length(nums: Sequence[int], m: int = 3) -> bool:
    """Return True when nums splits into straights that each have >= m elements.

    Run-based greedy over the sorted distinct values. For each value x we keep
    open[j] = how many straights end at x-1 and currently have length j+1
    (j = 0 .. m-2), plus `long` = straights ending at x-1 with length >= m.
    Copies of x first extend the shortest open straights (they need it most),
    then long ones, and any leftover copies start new straights.
    Time O(n + u log u + u*m), space O(u + m).
    """
    if m <= 1:
        return True
    counts = value_counts(nums)
    prev: int | None = None
    open_runs = [0] * (m - 1)  # open_runs[j]: straights of length j+1 ending at prev.
    long_runs = 0
    for x in sorted(counts):
        c = counts[x]
        if prev is None or x != prev + 1:
            # A gap closes every straight. Short ones are failures.
            if any(open_runs):
                return False
            open_runs = [0] * (m - 1)
            long_runs = 0
        need_short = sum(open_runs)
        if c < need_short:
            return False
        c -= need_short
        extend_long = min(c, long_runs)
        c -= extend_long
        new_open = [0] * (m - 1)
        new_open[0] = c  # Leftover copies start new straights of length 1.
        for j in range(m - 2):
            new_open[j + 1] = open_runs[j]
        # open_runs[m-2] (length m-1) grows to length m and becomes long.
        long_runs = extend_long + open_runs[m - 2]
        open_runs = new_open
        prev = x
    return not any(open_runs)
