"""b023: remove duplicate letters and keep the smallest result, plus four variants.

A monotonic stack drives every function. The key passed to the stack decides the
order, so the base problem, the largest result and the custom order share one loop.
"""

from collections import Counter
from typing import Callable, Dict, List, Set


def _unique_by_key(s: str, key: Callable[[str], int]) -> str:
    """Return the valid result that is smallest when characters compare by key."""
    last_index = {char: i for i, char in enumerate(s)}
    stack: List[str] = []
    on_stack: Set[str] = set()
    for i, char in enumerate(s):
        if char in on_stack:
            continue
        while stack and key(stack[-1]) > key(char) and last_index[stack[-1]] > i:
            on_stack.remove(stack.pop())
        stack.append(char)
        on_stack.add(char)
    return "".join(stack)


def smallest_unique(s: str) -> str:
    """Return the smallest subsequence that holds each character of s once.

    Runs in O(n) time with O(d) extra space for d different characters.
    """
    return _unique_by_key(s, ord)


def largest_unique(s: str) -> str:
    """Variant 1: return the valid result that is last in dictionary order."""
    return _unique_by_key(s, lambda char: -ord(char))


def smallest_unique_by_order(s: str, order: str) -> str:
    """Variant 2: return the smallest valid result under a custom order.

    order lists the characters from smallest to largest. An order that cannot
    rank the input raises ValueError.
    """
    rank: Dict[str, int] = {char: i for i, char in enumerate(order)}
    if len(rank) != len(order):
        raise ValueError("order must not repeat a character")
    if len(rank) < len(set(s)):
        raise ValueError("order must list every character of s")
    return _unique_by_key(s, lambda char: rank[char])


def smallest_unique_positions(s: str) -> List[int]:
    """Variant 3: return the indices in s that spell the smallest result.

    Each search starts where the previous one stopped, so the scan is O(n).
    """
    positions: List[int] = []
    end = len(s)
    for char in reversed(smallest_unique(s)):
        end = s.rindex(char, 0, end)
        positions.append(end)
    positions.reverse()
    return positions


def smallest_with_k_copies(s: str, k: int) -> str:
    """Variant 4: keep exactly min(k, count) copies of each character.

    Runs in O(n) time, because each index enters and leaves the stack at most once.
    """
    if k < 0:
        raise ValueError("k must be zero or more")
    counts = Counter(s)
    target: Dict[str, int] = {char: min(k, count) for char, count in counts.items()}
    remaining: Dict[str, int] = dict(counts)
    used: Dict[str, int] = dict.fromkeys(counts, 0)
    stack: List[str] = []
    for char in s:
        remaining[char] -= 1
        if used[char] == target[char]:
            continue
        while stack and stack[-1] > char:
            top = stack[-1]
            if used[top] + remaining[top] < target[top]:
                break
            stack.pop()
            used[top] -= 1
        stack.append(char)
        used[char] += 1
    return "".join(stack)
