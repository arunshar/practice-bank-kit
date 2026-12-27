import random
import unittest
from itertools import permutations

from solution import (
    max_levels,
    max_levels_own_weight_counts,
    max_total_height,
    tallest_tower,
)


def valid(order, capacity, weight, own=False):
    """Check a tower given from bottom to top, straight from the definition."""
    if len(set(order)) != len(order):
        return False
    above = 0
    for i in reversed(order):
        if above + (weight[i] if own else 0) > capacity[i]:
            return False
        above += weight[i]
    return True


def brute(capacity, weight, score=None, own=False):
    """Try every ordered subset and return the best total score."""
    n = len(weight)
    score = score or [1] * n
    best = 0
    for size in range(1, n + 1):
        for order in permutations(range(n), size):
            if valid(order, capacity, weight, own):
                best = max(best, sum(score[i] for i in order))
    return best


class TestCount(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(max_levels([3, 1, 0], [1, 1, 2]), 2)
        self.assertEqual(max_levels([0], [5]), 1)

    def test_own_examples(self):
        self.assertEqual(max_levels([2, 0], [9, 2]), 2)
        self.assertEqual(max_levels([0, 0, 0], [4, 4, 4]), 1)

    def test_one_short_of_the_limit(self):
        self.assertEqual(max_levels([1, 0], [9, 2]), 1)

    def test_order_by_limit_alone_is_not_enough(self):
        self.assertEqual(max_levels([2, 1], [1, 5]), 2)

    def test_empty(self):
        self.assertEqual(max_levels([], []), 0)
        self.assertEqual(tallest_tower([], []), [])

    def test_zero_weights(self):
        self.assertEqual(max_levels([0, 0, 0], [0, 0, 0]), 3)
        self.assertEqual(max_levels([0, 0, 0], [0, 7, 0]), 3)

    def test_heavy_block_is_dropped_for_light_ones(self):
        self.assertEqual(max_levels([0, 5, 5], [6, 1, 1]), 2)
        self.assertEqual(max_levels([0, 1, 2, 3], [100, 1, 1, 1]), 3)

    def test_identical_blocks_and_exact_large_loads(self):
        big = 10**9
        self.assertEqual(max_levels([2 * big] * 5, [big] * 5), 3)
        self.assertEqual(max_levels([2 * big - 1] * 5, [big] * 5), 2)
        self.assertEqual(sorted(tallest_tower([2, 2, 2], [1, 1, 1])), [0, 1, 2])

    def test_an_earlier_block_is_the_one_removed(self):
        capacity, weight = [0, 10, 10], [10, 1, 1]
        self.assertEqual(sorted(tallest_tower(capacity, weight)), [1, 2])

    def test_bad_input(self):
        for capacity, weight in (([1], [1, 2]), ([-1], [1]), ([1], [-1])):
            with self.assertRaises(ValueError):
                max_levels(capacity, weight)
            with self.assertRaises(ValueError):
                tallest_tower(capacity, weight)

    def test_large_input(self):
        n = 100_000
        self.assertEqual(max_levels([10**9] * n, [1] * n), n)
        self.assertEqual(max_levels([0] * n, [10**9] * n), 1)
        self.assertEqual(max_levels(list(range(n)), [1] * n), n)

    def test_random_against_brute_force(self):
        rng = random.Random(87)
        for _ in range(600):
            n = rng.randint(1, 6)
            capacity = [rng.randint(0, 8) for _ in range(n)]
            weight = [rng.randint(0, 6) for _ in range(n)]
            best = brute(capacity, weight)
            self.assertEqual(max_levels(capacity, weight), best, (capacity, weight))
            tower = tallest_tower(capacity, weight)
            self.assertEqual(len(tower), best)
            self.assertTrue(valid(tower, capacity, weight), (capacity, weight, tower))


class TestOwnWeightCounts(unittest.TestCase):
    def test_edges(self):
        self.assertEqual(max_levels_own_weight_counts([4], [5]), 0)
        self.assertEqual(max_levels_own_weight_counts([5], [5]), 1)
        self.assertEqual(max_levels_own_weight_counts([], []), 0)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            max_levels_own_weight_counts([1], [-1])

    def test_random_against_brute_force(self):
        rng = random.Random(870)
        for _ in range(400):
            n = rng.randint(1, 6)
            strength = [rng.randint(0, 12) for _ in range(n)]
            weight = [rng.randint(0, 6) for _ in range(n)]
            self.assertEqual(
                max_levels_own_weight_counts(strength, weight),
                brute(strength, weight, own=True),
                (strength, weight),
            )


class TestTotalHeight(unittest.TestCase):
    def test_one_tall_block_beats_two_short_ones(self):
        self.assertEqual(max_total_height([0, 0, 0], [1, 1, 1], [2, 9, 3]), 9)
        self.assertEqual(max_total_height([], [], []), 0)

    def test_limit_is_inclusive(self):
        self.assertEqual(max_total_height([2, 0], [9, 2], [1, 1]), 2)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            max_total_height([1], [1], [-1])
        with self.assertRaises(ValueError):
            max_total_height([1], [1], [])

    def test_random_against_brute_force(self):
        rng = random.Random(8700)
        for _ in range(500):
            n = rng.randint(1, 6)
            capacity = [rng.randint(0, 8) for _ in range(n)]
            weight = [rng.randint(0, 6) for _ in range(n)]
            height = [rng.randint(0, 9) for _ in range(n)]
            self.assertEqual(
                max_total_height(capacity, weight, height),
                brute(capacity, weight, height),
                (capacity, weight, height),
            )


if __name__ == "__main__":
    unittest.main()
