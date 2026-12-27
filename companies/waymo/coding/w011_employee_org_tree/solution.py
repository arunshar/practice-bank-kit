"""w011: Employee tree with subtree score and capped insertion.

Three classes share one interface and return the same answers.

- OrgTree is the base answer: stored scores, a level-by-level search and an upward walk.
- FastAddOrgTree is follow-up 1: each employee also stores the distance to the nearest
  employee with room, so an ADD goes straight to the right spot.
- DeepOrgTree is follow-up 3: a balanced index over the tour of the tree, so that no
  operation depends on the height of the reporting tree.
"""
from __future__ import annotations

from collections import deque
from heapq import heapify, heappop, heappush
from random import Random
from typing import Iterable

NO_MANAGER = -1


# ---------------------------------------------------------------- input checks

def _check_eid(eid: int) -> None:
    """Reject anything that is not a non-negative int, because -1 is the CEO marker."""
    if isinstance(eid, bool) or not isinstance(eid, int) or eid < 0:
        raise ValueError(f"an eid must be a non-negative integer, got {eid!r}")


def _load(records: Iterable[tuple[int, int]], k: int
          ) -> tuple[dict[int, int], dict[int, list[int]], list[int]]:
    """Validate the starting tree. Return parent map, children map and a top-down order.

    In the returned order every manager comes before all of their reports.
    """
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError(f"k must be a positive integer, got {k!r}")
    parent: dict[int, int] = {}
    for eid, manager in records:
        _check_eid(eid)
        if manager != NO_MANAGER:
            _check_eid(manager)
        if eid in parent:
            raise ValueError(f"employee {eid} is listed twice")
        parent[eid] = manager

    # A record may appear before the record of its manager, so link in a second pass.
    children: dict[int, list[int]] = {eid: [] for eid in parent}
    roots: list[int] = []
    for eid, manager in parent.items():
        if manager == NO_MANAGER:
            roots.append(eid)
        elif manager not in parent:
            raise ValueError(f"employee {eid} has unknown manager {manager}")
        else:
            children[manager].append(eid)
            if len(children[manager]) > k:
                raise ValueError(f"employee {manager} starts with more than {k} reports")
    if len(roots) != 1:
        raise ValueError(f"expected exactly one CEO, found {len(roots)}")

    order = [roots[0]]
    for eid in order:  # the list grows while we read it, which makes it a queue
        order.extend(children[eid])
    if len(order) != len(parent):
        raise ValueError("the reporting lines contain a cycle")
    return parent, children, order


def _check_add(parent: dict[int, int], new_eid: int, manager_eid: int) -> None:
    """Check an ADD completely before any state changes."""
    _check_eid(new_eid)
    if new_eid in parent:
        raise ValueError(f"employee {new_eid} already exists")
    _known(parent, manager_eid)


def _known(parent: dict[int, int], eid: int) -> int:
    _check_eid(eid)
    if eid not in parent:
        raise ValueError(f"employee {eid} does not exist")
    return eid


def _initial_scores(parent: dict[int, int], order: list[int]) -> dict[int, int]:
    """Add each score into the manager's, from the bottom of the tree upward."""
    score = dict.fromkeys(order, 1)
    for eid in reversed(order):
        if parent[eid] != NO_MANAGER:
            score[parent[eid]] += score[eid]
    return score


# ---------------------------------------------------------------- base problem

class OrgTree:
    """Base problem."""

    def __init__(self, records: Iterable[tuple[int, int]], k: int) -> None:
        self._parent, self._children, order = _load(records, k)
        self._k = k
        self._score = _initial_scores(self._parent, order)

    def score(self, eid: int) -> int:
        """Return the number of employees in this employee's organization, themselves included."""
        return self._score[_known(self._parent, eid)]

    def parent(self, eid: int) -> int:
        """Return the eid of the direct manager, or -1 for the CEO."""
        return self._parent[_known(self._parent, eid)]

    def add(self, new_eid: int, manager_eid: int) -> int:
        """Return the eid of the direct manager that the new employee receives."""
        _check_add(self._parent, new_eid, manager_eid)
        queue = deque([manager_eid])
        # A leaf has zero reports and k >= 1, so the loop stops at a leaf at the latest.
        while len(self._children[queue[0]]) >= self._k:
            queue.extend(self._children[queue.popleft()])
        chosen = queue[0]

        self._children[chosen].append(new_eid)
        self._children[new_eid] = []
        self._parent[new_eid] = chosen
        self._score[new_eid] = 1
        above = chosen
        while above != NO_MANAGER:
            self._score[above] += 1
            above = self._parent[above]
        return chosen


# ---------------------------------------------------------------- follow-up 1

class FastAddOrgTree:
    """Follow-up 1."""

    # _gap[e] is the number of levels from e down to the nearest employee with room.
    # _options[e] is a heap of (gap of report, position of report). Gaps never shrink, so an
    # entry whose gap differs from the current one is out of date and can be thrown away.

    def __init__(self, records: Iterable[tuple[int, int]], k: int) -> None:
        self._parent, self._children, order = _load(records, k)
        self._k = k
        self._score = _initial_scores(self._parent, order)
        self._position = {c: i for reports in self._children.values() for i, c in enumerate(reports)}
        self._gap: dict[int, int] = {}
        self._options: dict[int, list[tuple[int, int]]] = {}
        for eid in reversed(order):  # reports before managers
            options = [(self._gap[c], i) for i, c in enumerate(self._children[eid])]
            heapify(options)
            self._options[eid] = options
            self._gap[eid] = self._compute_gap(eid)

    def _best_report(self, eid: int) -> int:
        """Drop outdated entries, then return the earliest report with the smallest gap."""
        options, reports = self._options[eid], self._children[eid]
        while options[0][0] != self._gap[reports[options[0][1]]]:
            heappop(options)
        return reports[options[0][1]]

    def _compute_gap(self, eid: int) -> int:
        if len(self._children[eid]) < self._k:
            return 0
        return 1 + self._gap[self._best_report(eid)]

    def score(self, eid: int) -> int:
        """Return the number of employees in this employee's organization, themselves included."""
        return self._score[_known(self._parent, eid)]

    def parent(self, eid: int) -> int:
        """Return the eid of the direct manager, or -1 for the CEO."""
        return self._parent[_known(self._parent, eid)]

    def add(self, new_eid: int, manager_eid: int) -> int:
        """Return the eid of the direct manager that the new employee receives."""
        _check_add(self._parent, new_eid, manager_eid)
        chosen = manager_eid
        while self._gap[chosen] > 0:
            chosen = self._best_report(chosen)

        position = self._position[new_eid] = len(self._children[chosen])
        self._children[chosen].append(new_eid)
        self._children[new_eid] = []
        self._options[new_eid] = []
        self._parent[new_eid] = chosen
        self._score[new_eid] = 1
        self._gap[new_eid] = 0
        heappush(self._options[chosen], (0, position))
        self._raise_gaps(chosen)

        above = chosen
        while above != NO_MANAGER:
            self._score[above] += 1
            above = self._parent[above]
        return chosen

    def _raise_gaps(self, eid: int) -> None:
        """Recompute gaps upward and stop at the first employee whose gap is unchanged."""
        while eid != NO_MANAGER:
            gap = self._compute_gap(eid)
            if gap == self._gap[eid]:
                return
            self._gap[eid] = gap
            manager = self._parent[eid]
            if manager != NO_MANAGER:
                heappush(self._options[manager], (gap, self._position[eid]))
            eid = manager


# ---------------------------------------------------------------- follow-up 3

_FULL = float("inf")


class DeepOrgTree:
    """Follow-up 3."""

    # Walk the tree in preorder and write an "enter" token and a "leave" token for each
    # employee. An organization is then one contiguous run of tokens, and a new last report
    # goes just before the manager's "leave" token. The tokens sit in a treap, which is a
    # binary search tree kept shallow by random priorities. Token 0 means "no token".
    #   _count[t] = tokens in t's treap subtree
    #   _level[t] = depth of the employee when t is an enter token with room, else infinity
    #   _best[t]  = leftmost token with the smallest level in t's treap subtree

    def __init__(self, records: Iterable[tuple[int, int]], k: int) -> None:
        self._parent, self._children, order = _load(records, k)
        self._k = k
        self._random = Random(11)
        self._left, self._right, self._up = [0], [0], [0]
        self._priority, self._count = [2.0], [0]
        self._level, self._best = [_FULL], [0]
        self._owner = [NO_MANAGER]
        self._enter: dict[int, int] = {}
        self._leave: dict[int, int] = {}
        self._depth: dict[int, int] = {}
        for eid in order:
            manager = self._parent[eid]
            self._depth[eid] = 0 if manager == NO_MANAGER else self._depth[manager] + 1
            self._new_tokens(eid)

        sequence: list[int] = []
        stack = [self._enter[order[0]]]
        while stack:
            token = stack.pop()
            sequence.append(token)
            eid = self._owner[token]
            if token == self._enter[eid]:
                stack.append(self._leave[eid])
                stack.extend(self._enter[c] for c in reversed(self._children[eid]))
        self._build(sequence)

    # ---- treap plumbing

    def _new_tokens(self, eid: int) -> None:
        has_room = len(self._children[eid]) < self._k
        for index, level in ((self._enter, self._depth[eid] if has_room else _FULL),
                             (self._leave, _FULL)):
            token = index[eid] = len(self._owner)
            self._owner.append(eid)
            self._left.append(0)
            self._right.append(0)
            self._up.append(0)
            self._priority.append(self._random.random())
            self._count.append(1)
            self._level.append(level)
            self._best.append(token)

    def _pull(self, t: int) -> None:
        """Recompute the summary of t from its two children."""
        left, right = self._left[t], self._right[t]
        self._count[t] = self._count[left] + 1 + self._count[right]
        level, best = self._level, self._best
        pick = best[left]  # a strict comparison keeps the leftmost token on a tie
        if level[t] < level[pick]:
            pick = t
        if level[best[right]] < level[pick]:
            pick = best[right]
        best[t] = pick

    def _build(self, sequence: list[int]) -> None:
        """Link the tokens into one treap in linear time. A lower priority sits higher."""
        spine: list[int] = []  # the rightmost path, from the top down
        for token in sequence:
            last = 0
            while spine and self._priority[spine[-1]] > self._priority[token]:
                last = spine.pop()
                self._pull(last)  # nothing joins the subtree of a popped token again
            self._left[token] = last
            if last:
                self._up[last] = token
            if spine:
                self._right[spine[-1]] = token
                self._up[token] = spine[-1]
            spine.append(token)
        while spine:
            self._pull(spine.pop())

    def _rotate_up(self, t: int) -> None:
        """Move t above its treap parent without changing the token sequence."""
        p = self._up[t]
        g = self._up[p]
        if self._left[p] == t:
            moved = self._left[p] = self._right[t]
            self._right[t] = p
        else:
            moved = self._right[p] = self._left[t]
            self._left[t] = p
        if moved:
            self._up[moved] = p
        self._up[p], self._up[t] = t, g
        if g:
            if self._left[g] == p:
                self._left[g] = t
            else:
                self._right[g] = t
        self._pull(p)

    def _insert_before(self, token: int, spot: int) -> None:
        if not self._left[spot]:
            self._left[spot] = token
        else:
            spot = self._left[spot]
            while self._right[spot]:
                spot = self._right[spot]
            self._right[spot] = token
        self._up[token] = spot
        while self._up[token] and self._priority[self._up[token]] > self._priority[token]:
            self._rotate_up(token)
        self._refresh(token)

    def _refresh(self, t: int) -> None:
        while t:
            self._pull(t)
            t = self._up[t]

    def _rank(self, t: int) -> int:
        """Return the number of tokens before t."""
        rank = self._count[self._left[t]]
        while self._up[t]:
            p = self._up[t]
            if self._right[p] == t:
                rank += self._count[self._left[p]] + 1
            t = p
        return rank

    def _first_open(self, a: int, b: int) -> int:
        """Return the leftmost token of smallest level between tokens a and b, inclusive."""
        above_b = {b}
        t = b
        while self._up[t]:
            t = self._up[t]
            above_b.add(t)

        # The candidates are gathered in sequence order: a side, meeting point, b side.
        candidates: list[int] = []
        t = a
        if a not in above_b:
            candidates += [a, self._best[self._right[a]]]
            while self._up[t] not in above_b:
                p = self._up[t]
                if self._left[p] == t:
                    candidates += [p, self._best[self._right[p]]]
                t = p
            t = self._up[t]
        meeting = t
        candidates.append(meeting)
        if b != meeting:
            tail = [b, self._best[self._left[b]]]
            t = b
            while self._up[t] != meeting:
                p = self._up[t]
                if self._right[p] == t:
                    tail += [p, self._best[self._left[p]]]
                t = p
            candidates += reversed(tail)
        return min(candidates, key=self._level.__getitem__)  # min keeps the first on a tie

    # ---- the public interface

    def score(self, eid: int) -> int:
        """Return the number of employees in this employee's organization, themselves included."""
        _known(self._parent, eid)
        # The run from enter to leave holds two tokens for each employee inside it.
        return (self._rank(self._leave[eid]) - self._rank(self._enter[eid]) + 1) // 2

    def parent(self, eid: int) -> int:
        """Return the eid of the direct manager, or -1 for the CEO."""
        return self._parent[_known(self._parent, eid)]

    def add(self, new_eid: int, manager_eid: int) -> int:
        """Return the eid of the direct manager that the new employee receives."""
        _check_add(self._parent, new_eid, manager_eid)
        chosen = self._owner[self._first_open(self._enter[manager_eid], self._leave[manager_eid])]

        self._children[chosen].append(new_eid)
        self._children[new_eid] = []
        self._parent[new_eid] = chosen
        self._depth[new_eid] = self._depth[chosen] + 1
        self._new_tokens(new_eid)
        self._insert_before(self._enter[new_eid], self._leave[chosen])
        self._insert_before(self._leave[new_eid], self._leave[chosen])
        if len(self._children[chosen]) == self._k:
            self._level[self._enter[chosen]] = _FULL
            self._refresh(self._enter[chosen])
        return chosen


# ---------------------------------------------------------------- text interface

def _to_int(token: str) -> int:
    """Parse an optional minus sign and ASCII digits, and nothing else."""
    digits = token[1:] if token.startswith("-") else token
    if not digits or any(ch not in "0123456789" for ch in digits):
        raise ValueError(f"not an integer: {token!r}")
    return int(token)


def run_commands(text: str, tree_type: type = OrgTree) -> list[int]:
    """Return the printed values, one for each operation in the text input."""
    lines = [line.split() for line in text.splitlines() if line.strip()]
    if not lines or len(lines[0]) != 3:
        raise ValueError("the first line must be: n k q")
    n, k, q = map(_to_int, lines[0])
    if n < 1 or q < 0 or len(lines) != 1 + n + q:
        raise ValueError("the line count does not match n and q")

    records: list[tuple[int, int]] = []
    for fields in lines[1:n + 1]:
        if len(fields) != 2:
            raise ValueError(f"bad employee line: {' '.join(fields)}")
        records.append((_to_int(fields[0]), _to_int(fields[1])))
    tree = tree_type(records, k)

    output: list[int] = []
    for fields in lines[n + 1:]:
        name, args = fields[0], [_to_int(field) for field in fields[1:]]
        if name == "SCORE" and len(args) == 1:
            output.append(tree.score(args[0]))
        elif name == "PARENT" and len(args) == 1:
            output.append(tree.parent(args[0]))
        elif name == "ADD" and len(args) == 2:
            output.append(tree.add(args[0], args[1]))
        else:
            raise ValueError(f"unknown operation: {' '.join(fields)}")
    return output


if __name__ == "__main__":
    import sys

    print("\n".join(map(str, run_commands(sys.stdin.read()))))
