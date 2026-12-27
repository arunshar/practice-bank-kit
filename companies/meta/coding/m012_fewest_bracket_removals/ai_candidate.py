"""Remove the fewest brackets to make a string valid.

The base problem uses a stack of unmatched "(" indices. The version for several
bracket types first simplifies the input, then runs an interval dynamic program
on the brackets that are left.
"""

from __future__ import annotations

PAIRS = {"(": ")", "[": "]", "{": "}"}
CLOSERS = frozenset(PAIRS.values())


def min_remove(text: str) -> str:
    """Return a valid string after the fewest "(" and ")" deletions, in O(n) time."""
    open_indices: list[int] = []
    dropped: set[int] = set()
    for i, ch in enumerate(text):
        if ch == "(":
            open_indices.append(i)
        elif ch == ")":
            if open_indices:
                open_indices.pop()
            else:
                dropped.add(i)
    dropped.update(open_indices)
    return "".join(ch for i, ch in enumerate(text) if i not in dropped)


def count_min_removals(text: str) -> int:
    """Return the fewest "(" and ")" deletions, in O(n) time and O(1) extra space."""
    balance = 0
    lowest = 0
    for ch in text:
        if ch == "(":
            balance += 1
        elif ch == ")":
            balance -= 1
            lowest = min(lowest, balance)
    extra_closers = -lowest
    extra_openers = max(balance, 0)
    return extra_closers + extra_openers


def remove_by_reported_rule(text: str) -> str:
    """Apply the stack rule for (), [] and {} and return what is left, in O(n) time.

    A closing bracket stays only when it matches the most recent opening bracket
    that is still waiting. Openers that still wait at the end are deleted.
    """
    stack: list[tuple[int, str]] = []
    dropped: list[int] = []
    for i, ch in enumerate(text):
        if ch in PAIRS:
            stack.append((i, PAIRS[ch]))
        elif ch in CLOSERS:
            if stack and stack[-1][1] == ch:
                stack.pop()
            else:
                dropped.append(i)
    dropped.extend(i for i, _ in stack)
    return "".join(ch for i, ch in enumerate(text) if i not in dropped)


def min_remove_multi(text: str) -> str:
    """Return a valid string after the fewest (), [] and {} deletions.

    Pairs must match in type and must not cross.
    """
    core = [i for i, ch in enumerate(text) if ch in PAIRS or ch in CLOSERS]
    dropped: set[int] = set()
    core = _cancel_pairs(text, core)
    while lonely := _without_partner(text, core):
        dropped |= lonely
        core = _cancel_pairs(text, [i for i in core if i not in lonely])
    dropped |= set(core) - _largest_selection(text, core)
    return "".join(ch for i, ch in enumerate(text) if i not in dropped)


def _cancel_pairs(text: str, indices: list[int]) -> list[int]:
    """Cancel adjacent matching pairs repeatedly and return the indices left over."""
    stack: list[int] = []
    for i in indices:
        if stack and PAIRS.get(text[stack[-1]]) == text[i]:
            stack.pop()
        else:
            stack.append(i)
    return stack


def _without_partner(text: str, core: list[int]) -> set[int]:
    """Return the indices whose bracket has no possible partner in core."""
    lonely: set[int] = set()
    expected: set[str] = set()
    for i in core:
        if text[i] in PAIRS:
            expected.add(PAIRS[text[i]])
        elif text[i] not in expected:
            lonely.add(i)
    available: set[str] = set()
    for i in reversed(core):
        if text[i] in CLOSERS:
            available.add(text[i])
        elif PAIRS[text[i]] not in available:
            lonely.add(i)
    return lonely


def _largest_selection(text: str, core: list[int]) -> set[int]:
    """Return the indices that a largest valid selection from core keeps.

    best[i][j] is the largest number of pairs in core[i:j], and partner[i][j] is
    the position that i pairs with, or -1 when i is deleted.
    """
    m = len(core)
    chars = [text[i] for i in core]
    best = [[0] * (m + 1) for _ in range(m + 2)]
    partner = [[-1] * (m + 1) for _ in range(m + 1)]
    for i in range(m - 1, -1, -1):
        closer = PAIRS.get(chars[i])
        match = next((k for k in range(i + 1, m) if chars[k] == closer), m)
        for j in range(i + 1, m + 1):
            best[i][j] = best[i + 1][j]
            if match < j:
                pairs = 1 + best[i + 1][match] + best[match + 1][j]
                if pairs > best[i][j]:
                    best[i][j] = pairs
                    partner[i][j] = match

    kept: set[int] = set()
    intervals = [(0, m)]
    while intervals:
        i, j = intervals.pop()
        if i >= j:
            continue
        k = partner[i][j]
        if k == -1:
            intervals.append((i + 1, j))
        else:
            kept.update((core[i], core[k]))
            intervals.append((i + 1, k))
            intervals.append((k + 1, j))
    return kept
