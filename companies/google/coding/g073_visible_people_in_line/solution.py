"""g073: Visible people in a line.

Index 0 is the front of the line and index n - 1 is the back.

Main visibility rule (the one the reported example uses):
    Person a sees person b when nobody strictly between them is taller
    than BOTH of them, that is, max(heights between) <= max(h[a], h[b]).
    A person of equal height never blocks, because they are not taller.

Variant rule (the classic textbook rule):
    Person a sees person b when everybody strictly between them is
    shorter than both, that is, max(heights between) < min(h[a], h[b]).

Both relations are symmetric, so "how many people does i see" is the
count to the left plus the count to the right.
"""

from __future__ import annotations

from typing import List, Sequence


# ---------------------------------------------------------------------------
# Main rule
# ---------------------------------------------------------------------------


def _left_counts_main(heights: Sequence[int]) -> List[int]:
    """For each i, count the people in front of i (indices j < i) that i sees.

    Key facts for person i, using the main rule:
      * Let p be the nearest index left of i with h[p] > h[i].
        Everyone from p up to i - 1 is visible, because nobody between
        them and i is taller than h[i]. That is i - p people.
      * Someone at j < p is visible only if h[j] >= every height between
        j and i, since the blocker h[p] already exceeds h[i]. Those j are
        exactly the non-strict suffix maxima of h[0..i-1] that sit below p.
    The non-strict suffix maxima form a monotonic stack (non-increasing
    from bottom to top). p is the topmost stack entry taller than h[i],
    and the number of stack entries below p is p's position in the stack.

    To find p in O(1) amortized time even with runs of equal heights,
    every stack entry stores `taller_pos`: the stack position of the
    nearest entry below it that is strictly taller (or -1).
    """
    stack_idx: List[int] = []  # indices, heights non-increasing bottom to top
    taller_pos: List[int] = []  # per entry: stack position of nearest strictly taller below
    out: List[int] = []
    for i, h in enumerate(heights):
        # Drop entries strictly shorter than h. They stop being suffix maxima.
        while stack_idx and heights[stack_idx[-1]] < h:
            stack_idx.pop()
            taller_pos.pop()

        if not stack_idx:
            p_pos = -1
        elif heights[stack_idx[-1]] > h:
            p_pos = len(stack_idx) - 1
        else:  # top has equal height, so reuse its pointer
            p_pos = taller_pos[-1]

        if p_pos == -1:
            out.append(i)  # nobody in front is taller, so i sees everyone in front
        else:
            p = stack_idx[p_pos]
            out.append((i - p) + p_pos)

        stack_idx.append(i)
        taller_pos.append(p_pos)
    return out


def last_person_visible(heights: Sequence[int]) -> int:
    """Part 1: how many people the last person in line sees (main rule).

    O(n) time and O(1) extra space. Scan from the back toward the front.
    While the running max of the people already passed is <= h[last],
    every person is visible. After that, a person is visible only if they
    are at least as tall as everyone between them and the last person.
    """
    n = len(heights)
    if n <= 1:
        return 0
    me = heights[-1]
    count = 0
    running_max = float("-inf")  # max of heights strictly between j and the last person
    for j in range(n - 2, -1, -1):
        if running_max <= me or heights[j] >= running_max:
            count += 1
        running_max = max(running_max, heights[j])
    return count


def visible_counts(heights: Sequence[int], direction: str = "both") -> List[int]:
    """Part 2: for every person, how many people they see (main rule).

    direction: "both" (default), "front" (only people with smaller index),
    or "back" (only people with larger index). O(n) time, O(n) space.
    """
    if direction not in ("both", "front", "back"):
        raise ValueError("direction must be 'both', 'front' or 'back'")
    left = _left_counts_main(heights)
    if direction == "front":
        return left
    right = _left_counts_main(heights[::-1])[::-1]
    if direction == "back":
        return right
    return [a + b for a, b in zip(left, right)]


def total_visible_pairs(heights: Sequence[int]) -> int:
    """Follow-up: number of unordered pairs that see each other (main rule)."""
    return sum(_left_counts_main(heights))


class LineWatcher:
    """Follow-up: people join the back of the line one at a time.

    add(h) returns how many people the newcomer sees. Amortized O(1).
    """

    def __init__(self) -> None:
        self._heights: List[int] = []
        self._stack_idx: List[int] = []
        self._taller_pos: List[int] = []

    def add(self, h: int) -> int:
        i = len(self._heights)
        self._heights.append(h)
        hs, st, tp = self._heights, self._stack_idx, self._taller_pos
        while st and hs[st[-1]] < h:
            st.pop()
            tp.pop()
        if not st:
            p_pos = -1
        elif hs[st[-1]] > h:
            p_pos = len(st) - 1
        else:
            p_pos = tp[-1]
        ans = i if p_pos == -1 else (i - st[p_pos]) + p_pos
        st.append(i)
        tp.append(p_pos)
        return ans


# ---------------------------------------------------------------------------
# Variant: classic rule (everyone between must be shorter than both)
# ---------------------------------------------------------------------------


def _left_counts_classic(heights: Sequence[int]) -> List[int]:
    """For each i, count j < i with max(between) < min(h[i], h[j]).

    The stack holds strict suffix maxima of h[0..i-1] (strictly decreasing
    from bottom to top). Entries shorter than h[i] are all visible and get
    popped. The next entry, if any, is also visible. If it equals h[i] it
    is popped too, since it can no longer be a strict suffix maximum.
    """
    stack: List[int] = []
    out: List[int] = []
    for h in heights:
        cnt = 0
        while stack and stack[-1] < h:
            stack.pop()
            cnt += 1
        if stack:
            cnt += 1
            if stack[-1] == h:
                stack.pop()
        stack.append(h)
        out.append(cnt)
    return out


def visible_counts_classic(heights: Sequence[int], direction: str = "both") -> List[int]:
    """Variant: per-person counts under the classic rule. O(n)."""
    if direction not in ("both", "front", "back"):
        raise ValueError("direction must be 'both', 'front' or 'back'")
    left = _left_counts_classic(heights)
    if direction == "front":
        return left
    right = _left_counts_classic(heights[::-1])[::-1]
    if direction == "back":
        return right
    return [a + b for a, b in zip(left, right)]


def last_person_visible_classic(heights: Sequence[int]) -> int:
    """Variant: Part 1 under the classic rule. O(n) time, O(1) space.

    Walking toward the front, a person is visible exactly when they are
    taller than everyone already passed, and we can stop once someone is
    at least as tall as the last person.
    """
    n = len(heights)
    if n <= 1:
        return 0
    me = heights[-1]
    count = 0
    running_max = float("-inf")
    for j in range(n - 2, -1, -1):
        if heights[j] > running_max:
            count += 1
            running_max = heights[j]
            if running_max >= me:
                break
    return count
