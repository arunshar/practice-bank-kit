import functools
import random
import unittest
from collections import deque

from solution import (
    min_operations,
    min_operations_any,
    min_operations_table,
    operation_list,
    steps_to_one,
)

SOURCE_EXAMPLES = {39: 3, 5: 2, 21: 3, 1: 1, 2: 1, 3: 2}
OWN_EXAMPLES = {8: 1, 7: 2, 11: 3, 15: 2, 27: 3, 31: 2, 45: 4}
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
        for n, want in {**SOURCE_EXAMPLES, **OWN_EXAMPLES}.items():
            with self.subTest(n=n):
                self.assertEqual(min_operations(str(n)), want)
                self.assertEqual(min_operations_any(n), want)
                self.check_moves(n, want)

    def test_every_small_value_against_bfs(self):
        for n in range(1, BFS_LIMIT + 1):
            self.assertEqual(min_operations(str(n)), self.dist[n], n)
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
            self.assertEqual(min_operations(str(2**k)), 1)
            self.assertEqual(min_operations(str(2**k - 1)), 2)
            self.assertEqual(min_operations(str(2**k + 1)), 2)

    def test_largest_answer_for_each_bit_length(self):
        for b in range(1, 13):
            most = max(min_operations(str(n)) for n in range(2 ** (b - 1), 2**b))
            self.assertEqual(most, b // 2 + 1)

    def test_top_of_the_source_range(self):
        # Every value below 2**60 is allowed, and it does not fit in 32 bits.
        self.assertEqual(min_operations(str(2**60 - 1)), 2)
        self.assertEqual(min_operations(str(2**59)), 1)
        self.assertEqual(min_operations(str(2**32 + 2**31 + 1)), 3)
        self.assertEqual(min_operations(str(int("10" * 29 + "11", 2))), 31)

    def test_public_limit(self):
        # 100000 is 11000011010100000 in binary.
        # 100000 = 2**17 - 2**15 + 2**11 - 2**9 + 2**7 + 2**5
        self.assertEqual(
            2**17 - 2**15 + 2**11 - 2**9 + 2**7 + 2**5, 100000)
        self.assertEqual(min_operations("100000"), 6)

    def test_random_large_values_agree(self):
        rng = random.Random(126)
        for _ in range(500):
            n = rng.randrange(1, 2 ** rng.randrange(1, 120))
            want = min_operations(str(n))
            self.assertEqual(min_operations_any(n), want)
            self.assertEqual(min_operations_any(-n), want)
            self.assertEqual(min_operations(str(n * 8)), want)
            self.check_moves(n, want)

    def test_very_long_numbers(self):
        # The binary form 0101...01 needs one operation for each 1.
        n = int("01" * 3000, 2)
        self.assertEqual(min_operations(str(n)), 3000)
        self.assertEqual(min_operations_any(-n), 3000)
        self.check_moves(n, 3000)

    def test_bad_text(self):
        for bad in (
            "", "0", "000", "-1", "+5", " 5", "5 ", "5.0", "1e3", "0x5", "1_0",
            "\u0665", "five", 5, 5.0, True, None, b"5",
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    min_operations(bad)

    def test_leading_zeros_are_allowed(self):
        self.assertEqual(min_operations("0021"), 3)

    def test_bad_numbers(self):
        for bad in (0, -1, -8, True, False, 2.0, "4", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    operation_list(bad)
                with self.assertRaises(ValueError):
                    steps_to_one(bad)
        for bad in (True, 2.0, "4", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    min_operations_any(bad)
        for bad in (-1, True, 2.0, "4", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    min_operations_table(bad)


class HalvingCosts(unittest.TestCase):
    def test_examples(self):
        for n, want in {1: 0, 2: 1, 3: 2, 7: 4, 8: 3, 15: 5}.items():
            with self.subTest(n=n):
                self.assertEqual(steps_to_one(n), want)

    def test_against_trying_both_neighbors(self):
        # Plain breadth-first search from 1, over the moves in reverse.
        limit = 3000
        dist = {1: 0}
        queue = deque([1])
        while queue:
            x = queue.popleft()
            for y in (2 * x, x + 1, x - 1):
                legal = y == 2 * x or y % 2 == 1
                if legal and 1 <= y <= 4 * limit and y not in dist:
                    dist[y] = dist[x] + 1
                    queue.append(y)
        for n in range(1, limit + 1):
            self.assertEqual(steps_to_one(n), dist[n], n)


class Adversarial(unittest.TestCase):
    def test_carries_that_join_many_runs(self):
        # In 1101101...1011 each carry fills the next gap, so every 0 costs one.
        for gaps in range(1, 60):
            n = int("11" + "011" * gaps, 2)
            self.assertEqual(min_operations(str(n)), gaps + 2)
            self.assertEqual(min_operations_any(n), gaps + 2)

    def test_neighbors_of_a_power_that_a_float_cannot_hold(self):
        for k in (53, 54, 59):
            self.assertEqual(min_operations(str(2**k + 1)), 2)
            self.assertEqual(min_operations(str(2**k + 3)), 3)
            self.assertEqual(operation_list(2**k + 1), [-1, -(2**k)])

    def test_halving_costs_against_both_choices_on_large_values(self):
        # An odd number tries both neighbors, and min decides.
        @functools.lru_cache(maxsize=None)
        def fewest(n):
            if n <= 2:
                return n - 1
            if n % 2 == 0:
                return 1 + fewest(n // 2)
            return 2 + min(fewest((n - 1) // 2), fewest((n + 1) // 2))

        rng = random.Random(128)
        for n in [2**80 - 1, 2**80 + 1, 2**80 + 3] + [rng.randrange(1, 2**80) for _ in range(300)]:
            self.assertEqual(steps_to_one(n), fewest(n), n)

    def test_recurrence_without_the_greedy_choice(self):
        # Try both neighbors of every odd number, and let min decide.
        @functools.lru_cache(maxsize=None)
        def fewest(n):
            if n < 2:
                return n
            if n % 2 == 0:
                return fewest(n // 2)
            return 1 + min(fewest((n - 1) // 2), fewest((n + 1) // 2))

        rng = random.Random(127)
        for n in [99999, 100000] + [rng.randrange(1, 2**90) for _ in range(300)]:
            self.assertEqual(min_operations(str(n)), fewest(n), n)


if __name__ == "__main__":
    unittest.main()
