"""Similar restaurant names.

Four checks on a pair of names: one swap, k-anagrams, k changed positions and
k swaps. Every check returns a bool, and names of different lengths never match.
"""

from __future__ import annotations

from collections import Counter

Arrow = tuple[str, str]  # (character present now, character wanted here)


def are_similar(first: str, second: str) -> bool:
    """Return True when zero swaps or one swap turns first into second."""
    if len(first) != len(second):
        return False

    mismatches: list[int] = []
    for index, (a, b) in enumerate(zip(first, second)):
        if a != b:
            mismatches.append(index)
            if len(mismatches) > 2:
                return False

    if len(mismatches) == 2:
        i, j = mismatches
        return first[i] == second[j] and first[j] == second[i]
    return True


def are_k_anagrams(first: str, second: str, k: int) -> bool:
    """Return True when changing at most k characters makes first an anagram of second."""
    _validate_k(k)
    if len(first) != len(second):
        return False

    balance = [0] * 26
    for a, b in zip(first, second):
        balance[ord(a) - ord("a")] += 1
        balance[ord(b) - ord("a")] -= 1
    return sum(count for count in balance if count > 0) <= k


def are_similar_by_positions(first: str, second: str, k: int) -> bool:
    """Return True when the names are anagrams that differ in at most k positions."""
    _validate_k(k)
    if len(first) != len(second) or Counter(first) != Counter(second):
        return False
    return sum(a != b for a, b in zip(first, second)) <= k


def are_similar_within_swaps(first: str, second: str, k: int) -> bool:
    """Return True when at most k swaps of any two positions turn first into second.

    Each mismatch is an arrow from the character present to the character wanted.
    Arrows that mirror each other are resolved right away. A depth-first search
    with pruning tries every partner for the arrows that remain.
    """
    _validate_k(k)
    if len(first) != len(second) or Counter(first) != Counter(second):
        return False

    arrows = Counter((a, b) for a, b in zip(first, second) if a != b)
    swaps = _resolve_mirrored(arrows)
    start = tuple(sorted(arrows.elements()))
    best = {start: swaps}
    stack = [(start, swaps)]

    while stack:
        state, swaps = stack.pop()
        if swaps > best[state]:
            continue
        if not state:
            if swaps <= k:
                return True
            continue
        # A cycle of m arrows is closed by m - 1 swaps.
        if swaps + len(state) - 1 > k:
            continue

        have, want = state[0]
        partners = {target for source, target in state if source == want}
        for target in partners:
            remaining = Counter(state)
            remaining[(have, want)] -= 1
            remaining[(want, target)] -= 1
            remaining[(have, target)] += 1
            next_swaps = swaps + 1 + _resolve_mirrored(remaining)
            next_state = tuple(sorted(remaining.elements()))
            if next_swaps < best.get(next_state, k + 1):
                best[next_state] = next_swaps
                stack.append((next_state, next_swaps))
    return False


def _resolve_mirrored(arrows: Counter[Arrow]) -> int:
    """Remove pairs (x, y) and (y, x) in place and return the swaps they cost."""
    swaps = 0
    for a, b in list(arrows):
        if a < b:
            pairs = min(arrows[(a, b)], arrows[(b, a)])
            arrows[(a, b)] -= pairs
            arrows[(b, a)] -= pairs
            swaps += pairs
    return swaps


def _validate_k(k: int) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or k < 0:
        raise ValueError("k must be an integer that is zero or more")
