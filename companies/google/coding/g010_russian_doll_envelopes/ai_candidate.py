"""Russian doll envelopes (LC 354) and its common variants.

Sort by width ascending (height descending on ties) so the width condition is
handled by the order, then run a strictly increasing LIS on the heights with
patience sorting. Every function runs in O(n log n) except the 3D box variant.
"""

from __future__ import annotations

import json
import sys
from bisect import bisect_left, bisect_right
from typing import List, Sequence, Tuple

Envelope = Sequence[int]


def length_of_lis(nums: Sequence[int]) -> int:
    """Return the length of the longest strictly increasing subsequence."""
    tails: List[int] = []
    for x in nums:
        i = bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
    return len(tails)


def _sort_envelopes(envelopes: Sequence[Envelope]) -> List[Tuple[int, int]]:
    """Sort by width ascending and by height descending when widths tie."""
    return sorted(((int(w), int(h)) for w, h in envelopes), key=lambda e: (e[0], -e[1]))


def max_envelopes(envelopes: Sequence[Envelope]) -> int:
    """Return the length of the longest strictly nested chain (no rotation)."""
    return length_of_lis([h for _, h in _sort_envelopes(envelopes)])


def max_envelopes_chain(envelopes: Sequence[Envelope]) -> List[Tuple[int, int]]:
    """Return one longest chain, listed from the innermost envelope outward."""
    env = _sort_envelopes(envelopes)
    tails_h: List[int] = []
    tails_idx: List[int] = []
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
        chain.insert(0, env[cur])
        cur = parent[cur]
    return chain


def max_envelopes_rotatable(envelopes: Sequence[Envelope]) -> int:
    """Rotation allowed: normalize each envelope to (short side, long side)."""
    return max_envelopes([(min(w, h), max(w, h)) for w, h in envelopes])


def max_envelopes_non_strict(envelopes: Sequence[Envelope]) -> int:
    """Non-strict nesting: an envelope fits when w_a <= w_b and h_a <= h_b.

    Equal heights may now chain, so the LIS uses bisect_right to find the
    longest non-decreasing run of heights.
    """
    tails: List[int] = []
    for _, h in _sort_envelopes(envelopes):
        i = bisect_right(tails, h)
        if i == len(tails):
            tails.append(h)
        else:
            tails[i] = h
    return len(tails)


def max_boxes_3d(boxes: Sequence[Sequence[int]]) -> int:
    """Strict nesting in three dimensions with an O(n^2) DP over sorted boxes."""
    b = sorted(tuple(x) for x in boxes)
    dp = [1] * len(b)
    for i in range(len(b)):
        for j in range(i):
            if all(p < q for p, q in zip(b[j], b[i])):
                dp[i] = max(dp[i], dp[j] + 1)
    return max(dp, default=0)


def _lis_ending_at(nums: Sequence[int]) -> List[int]:
    """For each index, return the LIS length of a run that ends there."""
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
    """Return the longest subsequence that strictly rises and then strictly falls."""
    up = _lis_ending_at(nums)
    down = _lis_ending_at(list(reversed(nums)))[::-1]
    return max((u + d - 1 for u, d in zip(up, down)), default=0)


def main() -> None:
    """Read {"envelopes": [...]} from stdin and print the answer."""
    data = json.load(sys.stdin)
    print(max_envelopes(data.get("envelopes", [])))


if __name__ == "__main__":
    main()
