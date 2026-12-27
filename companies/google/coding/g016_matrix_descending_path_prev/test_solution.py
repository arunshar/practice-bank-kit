"""Tests for g016. Run: practicebank test g016 --target solution"""

import random
import unittest
from typing import List, Optional, Sequence, Tuple

from solution import (
    MOD,
    count_descending_paths,
    longest_descending_path,
    longest_descending_path_cells,
)

FOUR = ((1, 0), (-1, 0), (0, 1), (0, -1))
EIGHT = FOUR + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def legal(rule: str, prev: Optional[int], cur: int, nxt: int) -> bool:
    if rule == "current" or prev is None:
        return nxt < cur
    if rule == "either":
        return nxt < cur or nxt < prev
    return nxt < cur and nxt < prev  # "both"


def brute_walks(grid: Sequence[Sequence[int]], diagonal: bool, rule: str) -> List[List[Tuple[int, int]]]:
    """Enumerate every legal walk by plain DFS. Finite because the rules are acyclic."""
    if not grid or not grid[0]:
        return []
    rows, cols = len(grid), len(grid[0])
    dirs = EIGHT if diagonal else FOUR
    walks: List[List[Tuple[int, int]]] = []

    def dfs(path: List[Tuple[int, int]]) -> None:
        walks.append(list(path))
        r, c = path[-1]
        prev = grid[path[-2][0]][path[-2][1]] if len(path) > 1 else None
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and legal(rule, prev, grid[r][c], grid[nr][nc]):
                path.append((nr, nc))
                dfs(path)
                path.pop()

    for r in range(rows):
        for c in range(cols):
            dfs([(r, c)])
    return walks


def is_legal_walk(grid, cells, diagonal=False, rule="either") -> bool:
    for i in range(1, len(cells)):
        (r0, c0), (r1, c1) = cells[i - 1], cells[i]
        dr, dc = abs(r0 - r1), abs(c0 - c1)
        if (dr, dc) == (0, 0) or max(dr, dc) > 1 or (not diagonal and dr + dc != 1):
            return False
        prev = grid[cells[i - 2][0]][cells[i - 2][1]] if i >= 2 else None
        if not legal(rule, prev, grid[r0][c0], grid[r1][c1]):
            return False
    return True


class TestExamples(unittest.TestCase):
    def test_square_example(self):
        grid = [[5, 3], [1, 4]]
        self.assertEqual(longest_descending_path(grid), 4)
        self.assertEqual(longest_descending_path(grid, rule="current"), 2)
        self.assertEqual(longest_descending_path(grid, rule="both"), 2)

    def test_row_zigzag(self):
        grid = [[9, 1, 8, 2, 7]]
        # 9 -> 1 -> 8 (8 < 9) -> 2 -> 7 (7 < 8) -> 2 (back to the 2, which is < 7).
        self.assertEqual(longest_descending_path(grid), 6)
        self.assertEqual(longest_descending_path_cells(grid), [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (0, 3)])
        self.assertEqual(longest_descending_path(grid, rule="current"), 2)

    def test_revisit_allowed(self):
        grid = [[5, 3, 4]]
        self.assertEqual(longest_descending_path(grid), 4)
        self.assertEqual(longest_descending_path_cells(grid), [(0, 0), (0, 1), (0, 2), (0, 1)])
        self.assertEqual(count_descending_paths(grid), 7)

    def test_diagonal_variant(self):
        grid = [[3, 9], [9, 1]]
        self.assertEqual(longest_descending_path(grid), 1 + 1)  # 9 -> 3 or 9 -> 1, then stuck
        # 8-dir: 9 -> 1 -> 3 (diagonal, 3 < 9 via look-back) -> 1 (diagonal, 1 < 3).
        self.assertEqual(longest_descending_path(grid, diagonal=True), 4)
        grid2 = [[5, 0], [0, 4]]
        # 4-dir: 5->0->4->0 is legal (4 < 5 via look-back).
        self.assertEqual(longest_descending_path(grid2), 4)


class TestEdgeCases(unittest.TestCase):
    def test_empty(self):
        for g in ([], [[]]):
            self.assertEqual(longest_descending_path(g), 0)
            self.assertEqual(longest_descending_path_cells(g), [])
            self.assertEqual(count_descending_paths(g), 0)

    def test_single(self):
        self.assertEqual(longest_descending_path([[7]]), 1)
        self.assertEqual(longest_descending_path_cells([[7]]), [(0, 0)])
        self.assertEqual(count_descending_paths([[7]]), 1)

    def test_all_ties(self):
        g = [[2, 2], [2, 2]]
        self.assertEqual(longest_descending_path(g), 1)
        self.assertEqual(count_descending_paths(g), 4)

    def test_large_values(self):
        big = 10**18
        g = [[big, -big, big - 1]]
        self.assertEqual(longest_descending_path(g), 4)

    def test_long_strip_no_recursion_error(self):
        n = 3000
        g = [list(range(n, 0, -1))]
        self.assertEqual(longest_descending_path(g), n)

    def test_bad_rule(self):
        with self.assertRaises(ValueError):
            longest_descending_path([[1]], rule="nope")


class TestAdversarial(unittest.TestCase):
    def test_current_cell_memo_trap(self):
        # The 3 is reached from 5 (look-back allows 4) or from 1's side.
        # A memo keyed on the current cell alone would mix these cases.
        grid = [[5, 3, 4], [1, 2, 0]]
        walks = brute_walks(grid, False, "either")
        self.assertEqual(longest_descending_path(grid), max(len(w) for w in walks))
        self.assertEqual(count_descending_paths(grid), len(walks) % MOD)

    def test_ties_block_both_rules(self):
        grid = [[3, 3, 3], [3, 1, 3]]
        self.assertEqual(longest_descending_path(grid), 2)
        self.assertEqual(longest_descending_path(grid, diagonal=True), 2)

    def test_large_checkerboard(self):
        # Highs and lows alternate, so look-back walks zigzag for a long time.
        n = 120
        grid = [[(1000 + r * n + c) if (r + c) % 2 == 0 else (r * n + c) % 7 for c in range(n)] for r in range(n)]
        ans = longest_descending_path(grid)
        cells = longest_descending_path_cells(grid)
        self.assertEqual(len(cells), ans)
        self.assertTrue(is_legal_walk(grid, cells))
        self.assertGreater(ans, longest_descending_path(grid, rule="current"))


class TestRandomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(16)
        for _ in range(250):
            rows, cols = rng.randint(1, 3), rng.randint(1, 4)
            hi = rng.choice([2, 4, 9])
            grid = [[rng.randint(0, hi) for _ in range(cols)] for _ in range(rows)]
            for diagonal in (False, True):
                for rule in ("either", "current", "both"):
                    walks = brute_walks(grid, diagonal, rule)
                    best = max(len(w) for w in walks)
                    self.assertEqual(longest_descending_path(grid, diagonal, rule), best, (grid, diagonal, rule))
                    self.assertEqual(count_descending_paths(grid, diagonal, rule), len(walks) % MOD)
                    cells = longest_descending_path_cells(grid, diagonal, rule)
                    self.assertEqual(len(cells), best)
                    self.assertTrue(is_legal_walk(grid, cells, diagonal, rule))

    def test_medium_grid_runs_fast(self):
        rng = random.Random(7)
        grid = [[rng.randint(0, 1000) for _ in range(80)] for _ in range(80)]
        ans = longest_descending_path(grid)
        self.assertGreaterEqual(ans, longest_descending_path(grid, rule="current"))
        self.assertTrue(is_legal_walk(grid, longest_descending_path_cells(grid)))


if __name__ == "__main__":
    unittest.main()
