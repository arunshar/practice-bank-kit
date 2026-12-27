"""g047: Longest Duplicate Substring (LC 1044).

Base problem: return the longest substring that occurs at least twice in s.
Occurrences may overlap. Return "" when no substring repeats.

Main method: binary search on the length L, with a Rabin-Karp rolling hash
check for each L. Every hash match is confirmed by a direct slice comparison,
so a hash collision can never produce a wrong answer.

Also provided:
  * longest_dup_suffix_array: suffix array plus Kasai LCP, no hashing.
  * longest_dup_length: the length-only variant.
  * longest_substring_at_least_k: the substring must occur at least k times.
  * longest_non_overlapping_dup: the two occurrences must not overlap.
"""

from __future__ import annotations

from typing import Dict, List, Optional

_MOD = (1 << 61) - 1  # a Mersenne prime keeps collisions very rare
_BASE = 131


def _find_repeat(
    s: str, length: int, k: int = 2, non_overlap: bool = False
) -> Optional[int]:
    """Return a start index of a substring of this length that repeats.

    "Repeats" means at least k overlapping occurrences, or, when non_overlap
    is True, two occurrences whose start positions differ by at least length.
    Returns None when no such substring exists.
    """
    n = len(s)
    if length == 0:
        return 0
    if length > n:
        return None

    power = pow(_BASE, length, _MOD)  # weight of the character that leaves
    h = 0
    for i in range(length):
        h = (h * _BASE + ord(s[i])) % _MOD

    # Each hash maps to a list of groups. A group holds the distinct substring
    # (as its first start), its occurrence count, and its first start index.
    seen: Dict[int, List[List[int]]] = {}

    def record(start: int, hv: int) -> bool:
        groups = seen.setdefault(hv, [])
        # Slice only on a hash hit. Slicing every window would cost O(L) per
        # window and turn each check into O(n * L) instead of O(n).
        piece = s[start : start + length] if groups else ""
        for g in groups:
            first = g[0]
            if s[first : first + length] == piece:  # exact check, no false hits
                if non_overlap:
                    return start - first >= length
                g[1] += 1
                return g[1] >= k
        groups.append([start, 1])
        return (not non_overlap) and k <= 1

    if record(0, h):
        return 0
    for start in range(1, n - length + 1):
        # Remove the outgoing character, shift, and add the incoming one.
        h = (h * _BASE - ord(s[start - 1]) * power + ord(s[start + length - 1])) % _MOD
        if record(start, h):
            return start
    return None


def _binary_search(s: str, k: int = 2, non_overlap: bool = False) -> str:
    """Find the largest L that passes the check. The check is monotone in L."""
    lo, hi = 0, len(s)  # invariant: lo always passes (length 0 trivially does)
    best_start = 0
    while lo < hi:
        mid = (lo + hi + 1) // 2
        start = _find_repeat(s, mid, k, non_overlap)
        if start is not None:
            lo, best_start = mid, start
        else:
            hi = mid - 1
    return s[best_start : best_start + lo]


def longest_dup_substring(s: str) -> str:
    """Base problem. O(n log n) expected time, O(n) space.

    Each check stops at the first verified repeat, so only hash collisions
    (rare) trigger an extra O(L) comparison.
    """
    return _binary_search(s)


def longest_dup_length(s: str) -> int:
    """Variant: return only the length of the longest duplicate substring."""
    return len(longest_dup_substring(s))


def longest_substring_at_least_k(s: str, k: int) -> str:
    """Variant: longest substring that occurs at least k times (overlap allowed).

    For k <= 1 the whole string qualifies.
    """
    if k <= 1:
        return s
    return _binary_search(s, k=k)


def longest_non_overlapping_dup(s: str) -> str:
    """Variant: longest substring with two occurrences that do not overlap.

    Every true match that sits too close is still verified by a slice, so a
    periodic input such as "abab..." costs O(n * L) per check in the worst
    case. Trusting a 61-bit (or double) hash without the slice gives O(n).
    """
    return _binary_search(s, non_overlap=True)


# ---------------------------------------------------------------------------
# Deterministic alternative: suffix array (prefix doubling) plus Kasai LCP.
# ---------------------------------------------------------------------------


def suffix_array(s: str) -> List[int]:
    """Build the suffix array with prefix doubling.

    This version uses a comparison sort per round, so it runs in O(n log^2 n).
    A radix sort per round would bring it to O(n log n).
    """
    n = len(s)
    if n == 0:
        return []
    rank = [ord(c) for c in s]
    sa = list(range(n))
    k = 1
    while True:
        # Sort by (rank[i], rank[i+k]) using Python's stable sort on a key.
        key = [(rank[i], rank[i + k] if i + k < n else -1) for i in range(n)]
        sa.sort(key=lambda i: key[i])
        new_rank = [0] * n
        for idx in range(1, n):
            prev, cur = sa[idx - 1], sa[idx]
            new_rank[cur] = new_rank[prev] + (key[cur] != key[prev])
        rank = new_rank
        if rank[sa[-1]] == n - 1:
            break
        k <<= 1
    return sa


def lcp_array(s: str, sa: List[int]) -> List[int]:
    """Kasai: lcp[i] is the common prefix length of suffixes sa[i-1] and sa[i]."""
    n = len(s)
    rank = [0] * n
    for i, p in enumerate(sa):
        rank[p] = i
    lcp = [0] * n
    h = 0
    for i in range(n):
        if rank[i] > 0:
            j = sa[rank[i] - 1]
            while i + h < n and j + h < n and s[i + h] == s[j + h]:
                h += 1
            lcp[rank[i]] = h
            if h:
                h -= 1
        else:
            h = 0
    return lcp


def longest_dup_suffix_array(s: str) -> str:
    """Base problem via the maximum adjacent LCP. No hashing, no randomness."""
    if len(s) < 2:
        return ""
    sa = suffix_array(s)
    lcp = lcp_array(s, sa)
    best = max(range(len(s)), key=lambda i: lcp[i])
    return s[sa[best] : sa[best] + lcp[best]]
