"""g016: longest descending walk in a grid with a one-step look-back rule.

Base rule ("either"): a walk moves between adjacent cells. The first step must
go to a strictly smaller value. Every later step must go to a value that is
strictly smaller than the current cell OR strictly smaller than the previous
cell, which is the same as strictly smaller than max(previous, current).

Key fact: the walk can revisit a cell, but it can never loop forever. In any
repeating cycle, the largest value M would need a predecessor larger than M,
which is impossible. So the graph of states (previous cell, current cell) is
a DAG, and memoized DP over those states is correct.

All functions here use an explicit stack, so large grids do not hit Python's
recursion limit.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Sequence, Tuple

Grid = Sequence[Sequence[int]]
Cell = Tuple[int, int]

FOUR_DIRS: Tuple[Cell, ...] = ((1, 0), (-1, 0), (0, 1), (0, -1))
EIGHT_DIRS: Tuple[Cell, ...] = FOUR_DIRS + ((1, 1), (1, -1), (-1, 1), (-1, -1))

MOD = 10**9 + 7

# A rule decides whether a step to value `nxt` is legal, given the value of
# the previous cell (None on the very first step) and of the current cell.
Rule = Callable[[Optional[int], int, int], bool]


def _rule_either(prev: Optional[int], cur: int, nxt: int) -> bool:
    """Base problem: next < current OR next < previous."""
    if prev is None:
        return nxt < cur
    return nxt < cur or nxt < prev


def _rule_current(prev: Optional[int], cur: int, nxt: int) -> bool:
    """Classic variant (no look-back): next < current only."""
    return nxt < cur


def _rule_both(prev: Optional[int], cur: int, nxt: int) -> bool:
    """Stricter variant: next < current AND next < previous."""
    if prev is None:
        return nxt < cur
    return nxt < cur and nxt < prev


RULES: Dict[str, Rule] = {
    "either": _rule_either,
    "current": _rule_current,
    "both": _rule_both,
}


class _StateGraph:
    """States are (prev_index, cur_index). prev_index is -1 at the start."""

    def __init__(self, grid: Grid, diagonal: bool, rule: str) -> None:
        if rule not in RULES:
            raise ValueError(f"unknown rule {rule!r}; use one of {sorted(RULES)}")
        self.grid = grid
        self.rows = len(grid)
        self.cols = len(grid[0]) if self.rows else 0
        self.rule = RULES[rule]
        dirs = EIGHT_DIRS if diagonal else FOUR_DIRS
        # Precompute the neighbor list of every cell once.
        self.nbrs: List[List[int]] = []
        for r in range(self.rows):
            for c in range(self.cols):
                out = []
                for dr, dc in dirs:
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < self.rows and 0 <= nc < self.cols:
                        out.append(nr * self.cols + nc)
                self.nbrs.append(out)

    def value(self, idx: int) -> int:
        return self.grid[idx // self.cols][idx % self.cols]

    def children(self, state: Tuple[int, int]) -> List[Tuple[int, int]]:
        p, c = state
        pv = None if p < 0 else self.value(p)
        cv = self.value(c)
        return [(c, n) for n in self.nbrs[c] if self.rule(pv, cv, self.value(n))]

    def cell(self, idx: int) -> Cell:
        return (idx // self.cols, idx % self.cols)


def _evaluate(
    g: _StateGraph,
    combine: Callable[[List[int]], int],
) -> Dict[Tuple[int, int], int]:
    """Post-order DP over every start state. combine(child_values) -> value."""
    memo: Dict[Tuple[int, int], int] = {}
    for start in range(g.rows * g.cols):
        root = (-1, start)
        if root in memo:
            continue
        stack: List[Tuple[Tuple[int, int], bool]] = [(root, False)]
        while stack:
            state, expanded = stack.pop()
            if state in memo:
                continue
            kids = g.children(state)
            if expanded:
                memo[state] = combine([memo[k] for k in kids])
                continue
            stack.append((state, True))
            for k in kids:
                if k not in memo:
                    stack.append((k, False))
    return memo


def longest_descending_path(
    grid: Grid, diagonal: bool = False, rule: str = "either"
) -> int:
    """Number of cells on the longest legal walk. 0 for an empty grid."""
    if not grid or not grid[0]:
        return 0
    g = _StateGraph(grid, diagonal, rule)
    memo = _evaluate(g, lambda kids: 1 + max(kids, default=0))
    return max(memo[(-1, s)] for s in range(g.rows * g.cols))


def longest_descending_path_cells(
    grid: Grid, diagonal: bool = False, rule: str = "either"
) -> List[Cell]:
    """One longest legal walk as a list of (row, col) cells."""
    if not grid or not grid[0]:
        return []
    g = _StateGraph(grid, diagonal, rule)
    memo = _evaluate(g, lambda kids: 1 + max(kids, default=0))
    state = max(((-1, s) for s in range(g.rows * g.cols)), key=lambda st: memo[st])
    path = [g.cell(state[1])]
    while True:
        kids = g.children(state)
        if not kids:
            return path
        state = max(kids, key=lambda st: memo[st])
        path.append(g.cell(state[1]))


def count_descending_paths(
    grid: Grid, diagonal: bool = False, rule: str = "either", mod: int = MOD
) -> int:
    """Number of legal walks with at least one cell, modulo `mod`.

    A single cell counts as a walk. Two walks differ if their cell sequences
    differ.
    """
    if not grid or not grid[0]:
        return 0
    g = _StateGraph(grid, diagonal, rule)
    memo = _evaluate(g, lambda kids: (1 + sum(kids)) % mod)
    return sum(memo[(-1, s)] for s in range(g.rows * g.cols)) % mod
