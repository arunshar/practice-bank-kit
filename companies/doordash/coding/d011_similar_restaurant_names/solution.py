"""Similar restaurant names: one swap, k-anagrams, k swaps and k positions."""

from __future__ import annotations

from collections import Counter

Move = tuple[str, str]  # (character present now, character wanted here)


def are_similar(first: str, second: str) -> bool:
    """Return True when zero swaps or one swap turns first into second.

    A swap exchanges the characters at any two positions of one name.
    Names of different lengths are never similar.
    """
    if len(first) != len(second):
        return False
    pending: Move | None = None  # the first mismatch, until it finds a partner
    repaired = False
    for have, want in zip(first, second):
        if have == want:
            continue
        if repaired:
            return False  # a third mismatch
        if pending is None:
            pending = (have, want)
        elif pending == (want, have):
            repaired = True
        else:
            return False
    # A lone mismatch means a replaced character, which no swap can explain.
    return pending is None or repaired


def are_k_anagrams(first: str, second: str, k: int) -> bool:
    """Return True when changing at most k characters makes first an anagram of second.

    Names of different lengths always give False.
    Raise ValueError when k is negative or is not an integer.
    """
    _check_limit(k)
    if len(first) != len(second):
        return False
    # Counter subtraction keeps only positive counts: the surplus in first.
    surplus = Counter(first) - Counter(second)
    return sum(surplus.values()) <= k


def are_similar_by_positions(first: str, second: str, k: int) -> bool:
    """Return True when the names are anagrams that differ in at most k positions.

    Names of different lengths always give False.
    Raise ValueError when k is negative or is not an integer.
    """
    _check_limit(k)
    if len(first) != len(second):
        return False
    mismatches = sum(have != want for have, want in zip(first, second))
    return mismatches <= k and Counter(first) == Counter(second)


def are_similar_within_swaps(first: str, second: str, k: int) -> bool:
    """Return True when at most k swaps turn first into second.

    Each swap exchanges the characters at any two positions of one name.
    Names of different lengths always give False.
    Raise ValueError when k is negative or is not an integer.
    """
    _check_limit(k)
    if len(first) != len(second) or Counter(first) != Counter(second):
        return False

    moves = Counter((h, w) for h, w in zip(first, second) if h != w)
    used = _cancel_opposites(moves)
    start = tuple(sorted(moves.elements()))
    fewest_used = {start: used}
    stack = [(start, used)]
    while stack:
        state, used = stack.pop()
        if used > fewest_used[state]:
            continue  # a cheaper route to this state was found later
        # No opposite pair is left, so every cycle has three or more moves.
        # A cycle of c moves costs c - 1 swaps, so m moves cost >= m - m // 3.
        if used + len(state) - len(state) // 3 > k:
            continue
        if not state:
            return True

        # Fix the position of the first move (have -> want). The character
        # `want` must come from another position, which wants `other`.
        have, want = state[0]
        for source, other in set(state):
            if source != want:
                continue
            following = Counter(state)
            following[(have, want)] -= 1
            following[(want, other)] -= 1
            following[(have, other)] += 1  # `have` lands where `want` was
            next_used = used + 1 + _cancel_opposites(following)
            next_state = tuple(sorted(following.elements()))
            if next_used < fewest_used.get(next_state, k + 1):
                fewest_used[next_state] = next_used
                stack.append((next_state, next_used))
    return False


def _cancel_opposites(moves: Counter[Move]) -> int:
    """Remove pairs (x, y) and (y, x) in place and return the swaps they cost."""
    swaps = 0
    for have, want in list(moves):
        if have < want:
            pairs = min(moves[(have, want)], moves[(want, have)])
            moves[(have, want)] -= pairs
            moves[(want, have)] -= pairs
            swaps += pairs
    return swaps


def _check_limit(k: int) -> None:
    if isinstance(k, bool) or not isinstance(k, int) or k < 0:
        raise ValueError("k must be an integer that is zero or more")
