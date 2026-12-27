"""b023: smallest string after duplicate letters are removed, plus variants."""

from collections import Counter
from typing import Callable, Dict, List, Set


def smallest_unique(s: str) -> str:
    """Base problem: the smallest subsequence with each character of s once.

    Time is O(n). Extra space is O(d) for d different characters.
    """
    last = {char: i for i, char in enumerate(s)}  # last index of each character
    stack: List[str] = []
    kept: Set[str] = set()  # the characters now in stack
    for i, char in enumerate(s):
        if char in kept:
            continue  # the earlier copy is at least as good
        # Drop larger characters that can be added again later.
        while stack and stack[-1] > char and last[stack[-1]] > i:
            kept.remove(stack.pop())
        stack.append(char)
        kept.add(char)
    return "".join(stack)


def _best_positions(s: str, rank: Callable[[str], int]) -> List[int]:
    """The same stack, but it holds indices and compares characters by rank."""
    last = {char: i for i, char in enumerate(s)}
    stack: List[int] = []
    kept: Set[str] = set()
    for i, char in enumerate(s):
        if char in kept:
            continue
        while (
            stack
            and rank(s[stack[-1]]) > rank(char)
            and last[s[stack[-1]]] > i
        ):
            kept.remove(s[stack.pop()])
        stack.append(i)
        kept.add(char)
    return stack


def largest_unique(s: str) -> str:
    """Variant 1: the valid result that is last in dictionary order."""
    return "".join(s[i] for i in _best_positions(s, lambda char: -ord(char)))


def smallest_unique_by_order(s: str, order: str) -> str:
    """Variant 2: the smallest valid result when order lists small to large."""
    rank: Dict[str, int] = {char: i for i, char in enumerate(order)}
    if len(rank) != len(order):
        raise ValueError("order must not repeat a character")
    if any(char not in rank for char in s):
        raise ValueError("order must list every character of s")
    return "".join(s[i] for i in _best_positions(s, rank.__getitem__))


def smallest_unique_positions(s: str) -> List[int]:
    """Variant 3: the smallest index list that spells the best string."""
    return _best_positions(s, ord)


def smallest_with_k_copies(s: str, k: int) -> str:
    """Variant 4: keep exactly min(k, count) copies of each character."""
    if k < 0:
        raise ValueError("k must be zero or more")
    remaining = Counter(s)  # copies at the current index or later
    need = {char: min(k, count) for char, count in remaining.items()}
    kept: Counter = Counter()
    stack: List[str] = []
    for char in s:
        if kept[char] < need[char]:
            # The top may go only if enough copies of it are still to come.
            while (
                stack
                and stack[-1] > char
                and kept[stack[-1]] - 1 + remaining[stack[-1]] >= need[stack[-1]]
            ):
                kept[stack.pop()] -= 1
            stack.append(char)
            kept[char] += 1
        remaining[char] -= 1
    return "".join(stack)
