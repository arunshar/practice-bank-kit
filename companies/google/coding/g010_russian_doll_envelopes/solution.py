"""Russian doll envelopes (LC 354) and its variants.

The core idea is to sort by width ascending and by height descending when
widths tie, then run a strictly increasing LIS on the heights.
"""

from __future__ import annotations

import json
import sys
from bisect import bisect_left, bisect_right
from typing import List, Sequence, Tuple

Envelope = Sequence[int]


def length_of_lis(nums: Sequence[int]) -> int:
    """Length of the longest strictly increasing subsequence in O(n log n).

    tails[k] holds the smallest possible tail of an increasing run of
    length k + 1. bisect_left makes the run strictly increasing.
    """
    tails: List[int] = []
    for x in nums:
        i = bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
    return len(tails)


def _sorted_for_strict(envelopes: Sequence[Envelope]) -> List[Tuple[int, int]]:
    # Width ascending, height descending on ties, so two envelopes with the
    # same width can never both appear in a strictly increasing height run.
    return sorted(((int(w), int(h)) for w, h in envelopes), key=lambda e: (e[0], -e[1]))


def max_envelopes(envelopes: Sequence[Envelope]) -> int:
    """Base problem: longest strictly nested chain, no rotation."""
    return length_of_lis([h for _, h in _sorted_for_strict(envelopes)])


def max_envelopes_chain(envelopes: Sequence[Envelope]) -> List[Tuple[int, int]]:
    """Variant 1: return one longest chain, innermost envelope first."""
    env = _sorted_for_strict(envelopes)
    tails_idx: List[int] = []  # index into env of the tail for each length
    tails_h: List[int] = []  # heights of those tails, kept sorted
    parent = [-1] * len(env)
    for i, (_, h) in enumerate(env):
        k = bisect_left(tails_h, h)
        parent[i] = tails_idx[k - 1] if k > 0 else -1
        if k == len(tails_h):
            tails_h.append(h)
            tails_idx.append(i)
        else:
            tails_h[k] = h
            tails_idx[k] = i
    chain: List[Tuple[int, int]] = []
    cur = tails_idx[-1] if tails_idx else -1
    while cur != -1:
        chain.append(env[cur])
        cur = parent[cur]
    chain.reverse()
    return chain


def max_envelopes_rotatable(envelopes: Sequence[Envelope]) -> int:
    """Variant 2: rotation allowed.

    Put each envelope in (short side, long side) form. If a fits in b in some
    orientation, then it also fits with both in this normalized form.
    """
    return max_envelopes([(min(w, h), max(w, h)) for w, h in envelopes])


def max_envelopes_non_strict(envelopes: Sequence[Envelope]) -> int:
    """Variant 3: fit when w_a <= w_b and h_a <= h_b.

    Sort both keys ascending, then take a longest non-decreasing run of
    heights with bisect_right.
    """
    env = sorted((int(w), int(h)) for w, h in envelopes)
    tails: List[int] = []
    for _, h in env:
        i = bisect_right(tails, h)
        if i == len(tails):
            tails.append(h)
        else:
            tails[i] = h
    return len(tails)


def max_boxes_3d(boxes: Sequence[Sequence[int]]) -> int:
    """Variant 4: strict nesting in three dimensions, O(n^2) DP.

    After sorting by the first dimension, any box can only contain boxes
    that come earlier, so dp over the sorted order is a DAG longest path.
    """
    b = sorted(tuple(x) for x in boxes)
    n = len(b)
    dp = [1] * n
    best = 0
    for i in range(n):
        for j in range(i):
            if b[j][0] < b[i][0] and b[j][1] < b[i][1] and b[j][2] < b[i][2]:
                if dp[j] + 1 > dp[i]:
                    dp[i] = dp[j] + 1
        best = max(best, dp[i])
    return best


def _lis_ending_at(nums: Sequence[int]) -> List[int]:
    """For each i, the length of the longest strictly increasing run ending at i."""
    tails: List[int] = []
    out: List[int] = []
    for x in nums:
        i = bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
        out.append(i + 1)
    return out


def longest_mountain_subsequence(nums: Sequence[int]) -> int:
    """Variant 6: longest strictly rising then strictly falling subsequence.

    Both sides must be nonempty, so a peak needs up[i] >= 2 and down[i] >= 2.
    Returns 0 when no valid peak exists.
    """
    up = _lis_ending_at(nums)
    down = _lis_ending_at(list(reversed(nums)))[::-1]
    best = 0
    for u, d in zip(up, down):
        if u >= 2 and d >= 2:
            best = max(best, u + d - 1)
    return best


def main() -> None:
    """Read {"envelopes": [...]} from stdin and print the answer."""
    data = json.load(sys.stdin)
    print(max_envelopes(data.get("envelopes", [])))


if __name__ == "__main__":
    main()
