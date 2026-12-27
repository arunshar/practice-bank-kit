"""g031: shortest contiguous block to delete so the remaining items are all distinct.

The kept part is s[:i] + s[j:], and the deleted block is s[i:j].
All functions run in O(n) time with O(distinct values) extra space.
"""

from collections import Counter
from typing import Hashable, Sequence, Tuple


def shortest_deletion_span_k(seq: Sequence[Hashable], k: int = 1) -> Tuple[int, int]:
    """Return [start, end) of a shortest block whose removal leaves every value at most k times.

    Ties go to the smallest start. Works for strings and for lists of hashable values.
    """
    if k < 1:
        raise ValueError("k must be at least 1")
    n = len(seq)
    suf: Counter = Counter()
    # Step 1: find the smallest j such that the suffix seq[j:] alone is valid.
    j = n
    while j > 0 and suf[seq[j - 1]] < k:
        suf[seq[j - 1]] += 1
        j -= 1
    best_start, best_end = 0, j  # prefix of length 0 keeps seq[j:]

    pre: Counter = Counter()
    # Step 2: grow the kept prefix one item at a time. The matching j never moves left,
    # because a larger prefix can only add counts, never remove them.
    for i in range(1, n + 1):
        c = seq[i - 1]
        pre[c] += 1
        if pre[c] > k:
            break  # this prefix is invalid, and every longer prefix is invalid too
        # Move j right until the suffix starts at or after i and the counts fit.
        while j < i or pre[c] + suf[c] > k:
            suf[seq[j]] -= 1
            j += 1
        if j - i < best_end - best_start:
            best_start, best_end = i, j
    return best_start, best_end


def shortest_deletion_span(seq: Sequence[Hashable]) -> Tuple[int, int]:
    """Variant 1 and 3: [start, end) of a shortest block that leaves all values distinct."""
    return shortest_deletion_span_k(seq, 1)


def shortest_deletion_length(s: Sequence[Hashable]) -> int:
    """Base problem: length of the shortest block to delete so the rest is all distinct."""
    start, end = shortest_deletion_span(s)
    return end - start


def shortest_deletion_length_k(seq: Sequence[Hashable], k: int) -> int:
    """Variant 2: length of the shortest block so each value remains at most k times."""
    start, end = shortest_deletion_span_k(seq, k)
    return end - start


def min_deletions_any_positions(s: Sequence[Hashable]) -> int:
    """Follow-up 2: deleting any positions (a subsequence) needs n minus the distinct count."""
    return len(s) - len(set(s))
