"""Tests for g148. Run: practicebank test g148 --target solution"""

import random
import unittest

from solution import (
    max_profit,
    max_profit_choices,
    max_profit_flexible_jump,
    max_profit_with_skip_limit,
)

GREEDY_TRAP = [(1, 4), (0, 5), (0, 3)]
EXACT_JUMP = [(2, 10), (0, 3), (0, 4), (0, 5)]


def brute_by_subsets(cells):
    """Try every set of taken indexes, and drop sets in which a jump passes over a member."""
    best = 0
    for mask in range(1 << len(cells)):
        taken = [i for i in range(len(cells)) if mask >> i & 1]
        if all(a + 1 + cells[a][0] <= b for a, b in zip(taken, taken[1:])):
            best = max(best, sum(cells[i][1] for i in taken))
    return best


def brute_skip_limit(cells, skips, i=0):
    """Follow every path."""
    if i >= len(cells):
        return 0
    jump, profit = cells[i]
    best = profit + brute_skip_limit(cells, skips, i + 1 + jump)
    if skips > 0:
        best = max(best, brute_skip_limit(cells, skips - 1, i + 1))
    return best


def brute_flexible(cells, i=0):
    """Follow every path."""
    if i >= len(cells):
        return 0
    jump, profit = cells[i]
    return profit + max(brute_flexible(cells, j) for j in range(i + 1, i + 2 + jump))


def random_cells(rng, longest, low=-6):
    return [
        (rng.choice([0, 0, 1, 2, 3, 9]), rng.randint(low, 9))
        for _ in range(rng.randint(0, longest))
    ]


class BaseTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_profit(GREEDY_TRAP), 8)
        self.assertEqual(max_profit(EXACT_JUMP), 15)
        self.assertEqual(max_profit([(5, 7)]), 7)
        self.assertEqual(max_profit([(0, -2), (0, 3)]), 3)
        self.assertEqual(max_profit([(0, -2), (1, -3)]), 0)
        self.assertEqual(max_profit([]), 0)

    def test_landing_rule(self):
        # Index 0 jumps over exactly two indexes, so index 3 is the next one.
        self.assertEqual(max_profit([(2, 10), (0, 1), (0, 1), (0, 1)]), 11)
        self.assertEqual(max_profit([(0, 1), (0, 1), (0, 1)]), 3)
        # The last jump may land exactly at the end or far past it.
        self.assertEqual(max_profit([(0, 1), (0, 2)]), 3)
        self.assertEqual(max_profit([(10**9, 1), (10**9, 2)]), 2)

    def test_negative_jump(self):
        for function in (max_profit, max_profit_choices, max_profit_flexible_jump):
            with self.assertRaises(ValueError):
                function([(0, 1), (-1, 5)])
        with self.assertRaises(ValueError):
            max_profit_with_skip_limit([(0, 1), (-1, 5)], 1)

    def test_long_input(self):
        n = 100_000
        self.assertEqual(max_profit([(0, 1)] * n), n)
        self.assertEqual(max_profit([(1, 1)] * n), n // 2)

    def test_random_against_brute_force(self):
        rng = random.Random(148)
        for _ in range(300):
            cells = random_cells(rng, 10)
            self.assertEqual(max_profit(cells), brute_by_subsets(cells), cells)


class AdversarialTests(unittest.TestCase):
    def test_skips_are_used_only_inside_the_array(self):
        losses = [(0, -5)] * 3
        answers = [max_profit_with_skip_limit(losses, limit) for limit in range(5)]
        self.assertEqual(answers, [-15, -10, -5, 0, 0])
        # Jumping over the losses saves skips.
        self.assertEqual(max_profit_with_skip_limit([(3, 1), *losses], 0), 1)

    def test_flexible_jump_on_a_long_array(self):
        # Every jump can reach the end, so the path stops only on the gains.
        n = 50_000
        cells = [(n, 1 if i % 2 == 0 else -1) for i in range(n)]
        self.assertEqual(max_profit_flexible_jump(cells), n // 2)
        # A jump that is one too short for the next gain has to take one loss.
        cells = [(1, 3), (1, -1), (1, -1), (1, 3), (1, -1), (1, -1), (1, 3)]
        self.assertEqual(max_profit_flexible_jump(cells), 7)


class ChoiceTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_profit_choices(GREEDY_TRAP), (8, [1, 2]))
        self.assertEqual(max_profit_choices(EXACT_JUMP), (15, [0, 3]))
        self.assertEqual(max_profit_choices([]), (0, []))
        self.assertEqual(max_profit_choices([(0, 0), (0, -1)]), (0, []))
        # Taking index 0 and taking index 1 give the same total.
        self.assertEqual(max_profit_choices([(1, 4), (0, 4)]), (4, [1]))

    def test_random_paths_are_valid(self):
        rng = random.Random(2)
        for _ in range(400):
            cells = random_cells(rng, 30)
            total, taken = max_profit_choices(cells)
            self.assertEqual(total, max_profit(cells))
            self.assertEqual(total, sum(cells[i][1] for i in taken))
            for a, b in zip(taken, taken[1:]):
                self.assertLessEqual(a + 1 + cells[a][0], b, cells)


class SkipLimitTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_profit_with_skip_limit(GREEDY_TRAP, 0), 7)
        self.assertEqual(max_profit_with_skip_limit(GREEDY_TRAP, 1), 8)
        self.assertEqual(max_profit_with_skip_limit([(0, -2), (1, -3)], 0), -5)
        self.assertEqual(max_profit_with_skip_limit([(0, -2), (1, -3)], 1), -2)
        self.assertEqual(max_profit_with_skip_limit([], 0), 0)
        with self.assertRaises(ValueError):
            max_profit_with_skip_limit([(0, 1)], -1)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(250):
            cells = random_cells(rng, 9)
            for limit in range(5):
                self.assertEqual(
                    max_profit_with_skip_limit(cells, limit),
                    brute_skip_limit(cells, limit),
                    (cells, limit),
                )
            self.assertEqual(
                max_profit_with_skip_limit(cells, 10**9), max_profit(cells), cells
            )


class FlexibleJumpTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_profit_flexible_jump([(2, 10), (0, -3), (0, 4), (0, 5)]), 19)
        self.assertEqual(max_profit_flexible_jump([(0, 2), (0, -5)]), -3)
        self.assertEqual(max_profit_flexible_jump([(1, 2), (0, -5)]), 2)
        self.assertEqual(max_profit_flexible_jump([(0, -5)]), -5)
        self.assertEqual(max_profit_flexible_jump([]), 0)

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(500):
            cells = random_cells(rng, 9, low=-9)
            self.assertEqual(
                max_profit_flexible_jump(cells), brute_flexible(cells), cells
            )


if __name__ == "__main__":
    unittest.main()
