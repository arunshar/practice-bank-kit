import functools
import random
import unittest
from collections import deque

from solution import (
    min_operations,
    min_operations_any,
    min_operations_table,
    operation_list,
)

EXAMPLES = {1: 1, 8: 1, 5: 2, 7: 2, 27: 3, 45: 4}
BFS_LIMIT = 4096


def bfs_distances(limit):
    """Shortest distance from 0 to every integer in [-limit, limit] by plain BFS.

    Moves are reversible, so the distance from 0 to x equals the one from x to 0.
    The walk may use a range twice as wide, which leaves room to overshoot.
    """
    bound = 2 * limit
    powers = []
    p = 1
    while p <= bound:
        powers.append(p)
        p *= 2
    dist = {0: 0}
    queue = deque([0])
    while queue:
        x = queue.popleft()
        for p in powers:
            for y in (x + p, x - p):
                if -bound <= y <= bound and y not in dist:
                    dist[y] = dist[x] + 1
                    queue.append(y)
    return dist


class PowerOfTwoSteps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dist = bfs_distances(BFS_LIMIT)

    def check_moves(self, n, expected_length):
        moves = operation_list(n)
        self.assertEqual(len(moves), expected_length, n)
        self.assertEqual(n + sum(moves), 0, n)
        for move in moves:
            size = abs(move)
            self.assertTrue(size > 0 and size & (size - 1) == 0, (n, move))

    def test_examples(self):
        for n, want in EXAMPLES.items():
            with self.subTest(n=n):
                self.assertEqual(min_operations(n), want)
                self.assertEqual(min_operations_any(n), want)
                self.check_moves(n, want)

    def test_every_small_value_against_bfs(self):
        for n in range(1, BFS_LIMIT + 1):
            self.assertEqual(min_operations(n), self.dist[n], n)
            self.check_moves(n, self.dist[n])

    def test_any_integer_against_bfs(self):
        for n in range(-BFS_LIMIT, BFS_LIMIT + 1):
            self.assertEqual(min_operations_any(n), self.dist[n], n)

    def test_table_against_bfs(self):
        table = min_operations_table(BFS_LIMIT)
        self.assertEqual(table, [self.dist[i] for i in range(BFS_LIMIT + 1)])

    def test_table_small_limits(self):
        self.assertEqual(min_operations_table(0), [0])
        self.assertEqual(min_operations_table(1), [0, 1])
        self.assertEqual(min_operations_table(3), [0, 1, 1, 2])

    def test_powers_and_their_neighbours(self):
        for k in range(2, 200):
            self.assertEqual(min_operations(2**k), 1)
            self.assertEqual(min_operations(2**k - 1), 2)
            self.assertEqual(min_operations(2**k + 1), 2)

    def test_largest_answer_for_each_bit_length(self):
        for b in range(1, 13):
            most = max(min_operations(n) for n in range(2 ** (b - 1), 2**b))
            self.assertEqual(most, b // 2 + 1)

    def test_public_limit(self):
        # 100000 is 11000011010100000 in binary.
        # 100000 = 2**17 - 2**15 + 2**11 - 2**9 + 2**7 + 2**5
        self.assertEqual(
            2**17 - 2**15 + 2**11 - 2**9 + 2**7 + 2**5, 100000)
        self.assertEqual(min_operations(100000), 6)

    def test_random_large_values_agree(self):
        rng = random.Random(35)
        for _ in range(500):
            n = rng.randrange(1, 2 ** rng.randrange(1, 120))
            want = min_operations(n)
            self.assertEqual(min_operations_any(n), want)
            self.assertEqual(min_operations_any(-n), want)
            self.assertEqual(min_operations(n * 8), want)
            self.check_moves(n, want)

    def test_very_long_numbers(self):
        # The binary form 0101...01 needs one operation for each 1.
        n = int("01" * 3000, 2)
        self.assertEqual(min_operations(n), 3000)
        self.assertEqual(min_operations_any(-n), 3000)
        self.check_moves(n, 3000)

    def test_bad_input(self):
        for bad in (0, -1, -8, True, False, 2.0, "4", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    min_operations(bad)
                with self.assertRaises(ValueError):
                    operation_list(bad)
        for bad in (True, 2.0, "4", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    min_operations_any(bad)
        for bad in (-1, True, 2.0, "4", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    min_operations_table(bad)


class Adversarial(unittest.TestCase):
    def test_carries_that_join_many_runs(self):
        # In 1101101...1011 each carry fills the next gap, so every 0 costs one.
        for gaps in range(1, 60):
            n = int("11" + "011" * gaps, 2)
            self.assertEqual(min_operations(n), gaps + 2)
            self.assertEqual(min_operations_any(n), gaps + 2)

    def test_recurrence_without_the_greedy_choice(self):
        # Try both neighbors of every odd number, and let min decide.
        @functools.lru_cache(maxsize=None)
        def fewest(n):
            if n < 2:
                return n
            if n % 2 == 0:
                return fewest(n // 2)
            return 1 + min(fewest((n - 1) // 2), fewest((n + 1) // 2))

        rng = random.Random(36)
        for n in [99999, 100000] + [rng.randrange(1, 2**90) for _ in range(300)]:
            self.assertEqual(min_operations(n), fewest(n), n)

    def test_non_ascii_digit_is_rejected(self):
        for solve in (min_operations, min_operations_any, operation_list):
            with self.assertRaises(ValueError):
                solve("\u0667")


if __name__ == "__main__":
    unittest.main()
