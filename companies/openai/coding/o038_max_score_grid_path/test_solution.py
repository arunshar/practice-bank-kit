"""Tests for o038. Run with: practicebank test o038 --target solution"""

import random
import unittest

from solution import (
    MOD,
    best_path,
    best_score,
    best_score_exact_jumps,
    best_score_neighbor_bonus,
    count_best_paths,
)

EXAMPLE = [
    [1, 2, 3],
    [-5, -9, -4],
    [6, 0, 7],
    [-1, -8, -2],
    [4, 5, 9],
]
WIDE = (-1, 0, 1)


def all_paths(rows, cols, start_col, jump_offsets):
    """Every legal path as (cells, number of jumps), with no jump limit."""
    finished = []
    stack = [([(0, start_col)], 0)]
    while stack:
        cells, jumps = stack.pop()
        r, c = cells[-1]
        if r == rows - 1:
            finished.append((cells, jumps))
            continue
        for d in (-1, 0, 1):
            if 0 <= c + d < cols:
                stack.append((cells + [(r + 1, c + d)], jumps))
        if r + 2 <= rows - 1:
            for d in jump_offsets:
                if 0 <= c + d < cols:
                    stack.append((cells + [(r + 2, c + d)], jumps + 1))
    return finished


def score_of(grid, cells, bonus=0):
    total = sum(grid[r][c] for r, c in cells)
    for (r1, c1), (r2, c2) in zip(cells, cells[1:]):
        if r2 - r1 == 1 and grid[r1][c1] == grid[r2][c2]:
            total += bonus
    return total


def neighbor_score(grid, cells, bonus):
    total = 0
    for r, c in cells:
        total += grid[r][c]
        for other_r in range(len(grid)):
            for other_c in range(len(grid[0])):
                touching = abs(other_r - r) + abs(other_c - c) == 1
                if touching and grid[other_r][other_c] == grid[r][c]:
                    total += bonus
    return total


class BaseProblem(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual([best_score(EXAMPLE, 1, k) for k in (0, 1, 2)], [12, 14, 14])

    def test_example_2_single_row(self):
        self.assertEqual(best_score([[4, -7, 6]], 1, 3), -7)
        self.assertEqual(best_path([[4, -7, 6]], 1, 3), [(0, 1)])
        self.assertEqual(count_best_paths([[4, -7, 6]], 1, 3), 1)

    def test_example_3_jump_cannot_leave_the_grid(self):
        self.assertEqual(best_score([[1], [-5]], 0, 1), -4)

    def test_jump_skips_the_middle_cell(self):
        self.assertEqual(best_score([[1], [-5], [2]], 0, 0), -2)
        self.assertEqual(best_score([[1], [-5], [2]], 0, 1), 3)

    def test_jump_limit_is_respected(self):
        column = [[0], [-1], [0], [-10], [0], [-100], [0]]
        self.assertEqual(
            [best_score(column, 0, k) for k in range(5)], [-111, -11, -1, 0, 0]
        )

    def test_no_wrap_around(self):
        # Column 2 is not a neighbor of column 0.
        self.assertEqual(best_score([[0, 0, 0], [1, 2, 99]], 0, 0), 2)
        self.assertEqual(best_score([[0, 0, 0], [99, 2, 1]], 2, 0), 2)

    def test_all_negative(self):
        self.assertEqual(best_score([[-3, -1], [-4, -2]], 0, 0), -5)

    def test_huge_limit_and_deep_grid(self):
        column = [[1 if r % 2 == 0 else -1] for r in range(3001)]
        self.assertEqual(best_score([[0]] * 5, 0, 10**12), 0)
        self.assertEqual(best_score(column, 0, 0), 1)
        self.assertEqual(best_score(column, 0, 3), 4)
        self.assertEqual(len(best_path(column, 0, 3)), 2998)

    def test_grid_is_not_changed(self):
        grid = [row[:] for row in EXAMPLE]
        best_score(grid, 1, 1, 5)
        best_path(grid, 1, 1, 5)
        best_score_neighbor_bonus(grid, 1, 1, 5)
        self.assertEqual(grid, EXAMPLE)


class PathCountBonus(unittest.TestCase):
    def test_path_example(self):
        self.assertEqual(best_path(EXAMPLE, 1, 1), [(0, 1), (1, 2), (2, 2), (4, 2)])

    def test_path_tie_rule(self):
        zeros = [[0, 0, 0]] * 3
        # A step comes before a jump, and left comes before right.
        self.assertEqual(best_path(zeros, 1, 1), [(0, 1), (1, 0), (2, 0)])
        # The order in which the offsets are listed has no effect.
        gap = [[0, 0, 0], [-9, -9, -9], [0, 0, 0]]
        self.assertEqual(best_path(gap, 1, 1, 0, (1, 0, -1)), [(0, 1), (2, 0)])

    def test_count_example(self):
        zeros = [[0, 0]] * 3
        self.assertEqual(count_best_paths(zeros, 0, 0), 4)
        self.assertEqual(count_best_paths(zeros, 0, 1), 5)

    def test_unused_jumps_do_not_duplicate_paths(self):
        self.assertEqual(count_best_paths([[1]] * 5, 0, 0), 1)
        self.assertEqual(count_best_paths([[1]] * 5, 0, 2), 1)

    def test_count_uses_the_modulus(self):
        self.assertEqual(MOD, 10**9 + 7)
        self.assertEqual(count_best_paths([[0, 0]] * 41, 0, 0), 2**40 % (10**9 + 7))

    def test_scores_are_not_reduced(self):
        self.assertEqual(best_score([[10**12], [10**12]], 0, 0), 2 * 10**12)
        # These two scores are equal only modulo MOD.
        self.assertEqual(count_best_paths([[0, 0], [5, 5 + MOD]], 0, 0), 1)

    def test_bonus_example(self):
        grid = [[1, 0], [5, 1], [0, 1]]
        self.assertEqual(best_score(grid, 0, 0), 7)
        self.assertEqual(best_score(grid, 0, 0, 10), 23)
        self.assertEqual(best_path(grid, 0, 0, 10), [(0, 0), (1, 1), (2, 1)])

    def test_jump_earns_no_bonus(self):
        self.assertEqual(best_score([[1], [-5], [1]], 0, 1, 3), 2)

    def test_negative_bonus(self):
        self.assertEqual(best_score([[1, 0], [1, 0]], 0, 0, -10), 1)


class Variants(unittest.TestCase):
    def test_wider_jumps(self):
        self.assertEqual(best_score(EXAMPLE, 1, 1, 0, WIDE), 16)
        self.assertEqual(best_score(EXAMPLE, 1, 2, 0, WIDE), 18)

    def test_empty_offsets_mean_no_jump(self):
        self.assertEqual(best_score(EXAMPLE, 1, 2, 0, ()), 12)

    def test_exact_jumps(self):
        results = [best_score_exact_jumps(EXAMPLE, 1, k) for k in range(4)]
        self.assertEqual(results, [12, 14, 7, None])
        self.assertEqual(best_score_exact_jumps([[3]], 0, 0), 3)
        self.assertIsNone(best_score_exact_jumps([[3], [4]], 0, 1))

    def test_exact_jumps_with_scores_that_look_like_marks(self):
        # Real scores of 0 and -1 must not be taken for "no path".
        self.assertEqual(best_score_exact_jumps([[0], [9], [0]], 0, 1), 0)
        self.assertEqual(best_score_exact_jumps([[-1], [9], [0]], 0, 1), -1)
        self.assertEqual(best_score_exact_jumps([[0], [9], [0], [9], [0]], 0, 2), 0)
        self.assertIsNone(best_score_exact_jumps([[0], [9], [0], [9]], 0, 2))

    def test_jump_offsets_outside_the_grid_are_ignored(self):
        grid = [[0, 0], [-9, -9], [5, 7]]
        self.assertEqual(best_score(grid, 0, 1, 0, (-1, 5)), -2)
        self.assertEqual(best_score(grid, 0, 1, 0, (-1, 1)), 7)
        self.assertEqual(best_path(grid, 0, 1, 0, (5, 1)), [(0, 0), (2, 1)])

    def test_neighbor_bonus(self):
        self.assertEqual(best_score_neighbor_bonus([[2, 2], [2, 0]], 0, 0, 1), 7)
        self.assertEqual(best_score([[2, 2], [2, 0]], 0, 0, 1), 5)


class InvalidInput(unittest.TestCase):
    def calls(self, grid, start_col, jumps):
        return [
            lambda: best_score(grid, start_col, jumps),
            lambda: best_path(grid, start_col, jumps),
            lambda: count_best_paths(grid, start_col, jumps),
            lambda: best_score_exact_jumps(grid, start_col, jumps),
            lambda: best_score_neighbor_bonus(grid, start_col, jumps, 1),
        ]

    def test_bad_grid_column_or_limit(self):
        cases = [
            ([], 0, 0),
            ([[]], 0, 0),
            ([[1, 2], [3]], 0, 0),
            ([[1, 2.5]], 0, 0),
            ([[1, True]], 0, 0),
            ([[1, 2]], -1, 0),
            ([[1, 2]], 2, 0),
            ([[1, 2]], "0", 0),
            ([[1, 2]], 0, -1),
            ([[1, 2]], 0, 1.0),
        ]
        for case in cases:
            for number, call in enumerate(self.calls(*case)):
                with self.subTest(case=case, function=number):
                    self.assertRaises(ValueError, call)

    def test_bad_bonus_or_offsets(self):
        for function in (best_score, best_path, count_best_paths):
            with self.subTest(function=function.__name__):
                self.assertRaises(ValueError, function, [[1]], 0, 0, 0.5)
                self.assertRaises(ValueError, function, [[1]], 0, 0, 0, (0, 0))
                self.assertRaises(ValueError, function, [[1]], 0, 0, 0, (0.5,))
        self.assertRaises(ValueError, best_score_neighbor_bonus, [[1]], 0, 0, None)


class AgainstBruteForce(unittest.TestCase):
    def test_random_grids(self):
        rng = random.Random(38)
        for _ in range(600):
            rows, cols = rng.randint(1, 6), rng.randint(1, 4)
            spread = rng.choice((1, 2, 9))  # A small spread makes many ties.
            grid = [
                [rng.randint(-spread, spread) for _ in range(cols)] for _ in range(rows)
            ]
            start = rng.randrange(cols)
            limit = rng.randint(0, 4)
            bonus = rng.choice((0, 0, 1, 3, -2))
            offsets = rng.choice(((0,), WIDE, (1, -2), ()))
            args = (grid, start, limit, bonus, offsets)
            with self.subTest(args=args):
                legal = [
                    cells
                    for cells, jumps in all_paths(rows, cols, start, offsets)
                    if jumps <= limit
                ]
                top = max(score_of(grid, cells, bonus) for cells in legal)
                best = [p for p in legal if score_of(grid, p, bonus) == top]
                self.assertEqual(best_score(*args), top)
                self.assertEqual(best_path(*args), min(best))
                self.assertEqual(count_best_paths(*args), len(best))

                straight = all_paths(rows, cols, start, (0,))
                exact = [score_of(grid, p) for p, jumps in straight if jumps == limit]
                self.assertEqual(
                    best_score_exact_jumps(grid, start, limit), max(exact, default=None)
                )
                self.assertEqual(
                    best_score_neighbor_bonus(grid, start, limit, bonus),
                    max(neighbor_score(grid, p, bonus) for p, j in straight if j <= limit),
                )


if __name__ == "__main__":
    unittest.main()
