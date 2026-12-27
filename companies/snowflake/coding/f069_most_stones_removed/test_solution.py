import random
import unittest
from functools import lru_cache

from solution import (
    most_stones_removed,
    most_value_removed,
    removal_order,
    removals_after_each_arrival,
)

RING = [[0, 0], [0, 1], [1, 0], [1, 2], [2, 1], [2, 2]]
EXAMPLES = [
    (RING, 5),
    ([[0, 0], [0, 2], [1, 1], [2, 0], [2, 2]], 3),
    ([[0, 0]], 0),
    ([], 0),
    ([[1, 2], [2, 1]], 0),
    ([[-1, 5], [-1, 900], [7, 900]], 2),
]
BAD_STONES = [
    [[1, 1], [1, 1]],
    [[1, 1], (1, 1)],
    [[1]],
    [[1, 2, 3]],
    [[1.0, 2]],
    [[1, "2"]],
    [[True, 2]],
    [[1, None]],
    ["12"],
    [5],
]


def brute_best(stones, values):
    """Try every legal sequence of moves and return the best total."""
    n = len(stones)

    @lru_cache(maxsize=None)
    def best(mask):
        top = 0
        for i in range(n):
            if not mask >> i & 1:
                continue
            has_partner = any(
                j != i
                and mask >> j & 1
                and (stones[i][0] == stones[j][0] or stones[i][1] == stones[j][1])
                for j in range(n)
            )
            if has_partner:
                top = max(top, values[i] + best(mask & ~(1 << i)))
        return top

    return best((1 << n) - 1)


def random_stones(rng, max_count, side):
    cells = [(x, y) for x in range(-1, side - 1) for y in range(-1, side - 1)]
    return rng.sample(cells, rng.randint(0, min(max_count, len(cells))))


def staircase(steps):
    """One long chain in which each stone touches only its two neighbors."""
    stones = []
    for i in range(steps):
        stones.append((i, i))
        stones.append((i, i + 1))
    return stones


class OrderChecks(unittest.TestCase):
    def assert_legal(self, stones, order):
        left = {tuple(s) for s in stones}
        x_count, y_count = {}, {}
        for x, y in left:
            x_count[x] = x_count.get(x, 0) + 1
            y_count[y] = y_count.get(y, 0) + 1
        for stone in order:
            self.assertIn(stone, left)
            x, y = stone
            self.assertTrue(x_count[x] > 1 or y_count[y] > 1, stone)
            left.remove(stone)
            x_count[x] -= 1
            y_count[y] -= 1


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for stones, expected in EXAMPLES:
            with self.subTest(stones=stones):
                self.assertEqual(most_stones_removed(stones), expected)

    def test_one_row_one_column_and_a_diagonal(self):
        self.assertEqual(most_stones_removed([(3, y) for y in range(10)]), 9)
        self.assertEqual(most_stones_removed([(x, 3) for x in range(10)]), 9)
        self.assertEqual(most_stones_removed([(i, i) for i in range(10)]), 0)

    def test_late_stone_joins_two_groups(self):
        self.assertEqual(most_stones_removed([(0, 0), (1, 1)]), 0)
        self.assertEqual(most_stones_removed([(0, 0), (1, 1), (0, 1)]), 2)

    def test_near_miss_is_not_a_partner(self):
        self.assertEqual(most_stones_removed([(0, 0), (1, 2)]), 0)

    def test_axes_do_not_mix_even_with_negatives(self):
        self.assertEqual(most_stones_removed([(-1, 0), (3, -1)]), 0)
        self.assertEqual(most_stones_removed([(0, 10001), (10001, 7)]), 0)
        self.assertEqual(most_stones_removed([(-4, 3), (5, 9), (3, -4)]), 0)

    def test_huge_coordinates(self):
        big = 10**30
        self.assertEqual(most_stones_removed([(big, 0), (big, -big), (1, -big)]), 2)

    def test_bad_stones(self):
        for stones in BAD_STONES:
            with self.subTest(stones=stones):
                for function in (
                    most_stones_removed,
                    removal_order,
                    removals_after_each_arrival,
                ):
                    with self.assertRaises(ValueError):
                        function(stones)
                with self.assertRaises(ValueError):
                    most_value_removed(stones, [1] * len(stones))

    def test_input_is_not_changed(self):
        stones = [list(s) for s in RING]
        values = [3, 1, 4, 1, 5, 9]
        most_stones_removed(stones)
        removal_order(stones)
        removals_after_each_arrival(stones)
        most_value_removed(stones, values)
        self.assertEqual(stones, RING)
        self.assertEqual(values, [3, 1, 4, 1, 5, 9])

    def test_random_against_brute_force(self):
        rng = random.Random(69)
        for _ in range(500):
            stones = random_stones(rng, 8, rng.randint(1, 6))
            with self.subTest(stones=stones):
                self.assertEqual(
                    most_stones_removed(stones), brute_best(stones, [1] * len(stones))
                )

    def test_long_chain_and_full_row(self):
        chain = staircase(50_000)
        random.Random(1).shuffle(chain)
        self.assertEqual(most_stones_removed(chain), 99_999)
        self.assertEqual(most_stones_removed([(0, y) for y in range(100_000)]), 99_999)


class OrderTests(OrderChecks):
    def test_examples(self):
        for stones, expected in EXAMPLES:
            with self.subTest(stones=stones):
                order = removal_order(stones)
                self.assertEqual(len(order), expected)
                self.assert_legal(stones, order)

    def test_random(self):
        rng = random.Random(70)
        for _ in range(300):
            stones = random_stones(rng, 8, rng.randint(1, 6))
            with self.subTest(stones=stones):
                order = removal_order(stones)
                self.assertEqual(len(order), brute_best(stones, [1] * len(stones)))
                self.assert_legal(stones, order)

    def test_long_chain_and_full_row(self):
        for stones in (staircase(50_000), [(0, y) for y in range(100_000)]):
            order = removal_order(stones)
            self.assertEqual(len(order), 99_999)
            self.assert_legal(stones, order)


class ArrivalTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(removals_after_each_arrival(RING), [0, 1, 2, 3, 4, 5])
        self.assertEqual(removals_after_each_arrival([]), [])
        self.assertEqual(removals_after_each_arrival([(4, 4)]), [0])

    def test_one_arrival_can_add_two(self):
        self.assertEqual(
            removals_after_each_arrival([(0, 0), (1, 1), (0, 1), (1, 0)]), [0, 0, 2, 3]
        )

    def test_random_prefixes(self):
        rng = random.Random(71)
        for _ in range(150):
            stones = random_stones(rng, 7, rng.randint(1, 5))
            expected = [
                brute_best(stones[:k], [1] * k) for k in range(1, len(stones) + 1)
            ]
            with self.subTest(stones=stones):
                self.assertEqual(removals_after_each_arrival(stones), expected)


class ValueTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(most_value_removed([[0, 0], [0, 1], [5, 5]], [4, 9, 100]), 9)
        self.assertEqual(most_value_removed([], []), 0)
        self.assertEqual(most_value_removed([(2, 2)], [8]), 0)

    def test_ties_and_zeros(self):
        self.assertEqual(most_value_removed([(0, 0), (0, 1)], [6, 6]), 6)
        self.assertEqual(most_value_removed([(0, 0), (0, 1)], [0, 6]), 6)

    def test_cheapest_stone_in_the_middle_of_a_chain(self):
        self.assertEqual(most_value_removed([(0, 0), (0, 1), (1, 1)], [5, 1, 7]), 12)

    def test_bad_values(self):
        for values in ([], [1], [1, 2, 3], [1, -1], [1, 2.0], [1, True], [1, None]):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    most_value_removed([(0, 0), (0, 1)], values)

    def test_random_against_brute_force(self):
        rng = random.Random(72)
        for _ in range(300):
            stones = random_stones(rng, 8, rng.randint(1, 6))
            values = [rng.randint(0, 9) for _ in stones]
            with self.subTest(stones=stones, values=values):
                self.assertEqual(
                    most_value_removed(stones, values), brute_best(stones, values)
                )


class AdversarialTests(OrderChecks):
    def test_mirror_and_complement_coordinates_do_not_join(self):
        # ~y and -y equal a real x here, which breaks a shared key space.
        stones = [(-1, 0), (0, 1), (-2, -3), (2, -2), (1, 2)]
        self.assertEqual(most_stones_removed(stones), 0)
        self.assertEqual(removal_order(stones), [])
        self.assertEqual(removals_after_each_arrival(stones), [0] * 5)

    def test_full_block_in_three_input_orders(self):
        block = [(x, y) for x in range(-2, 2) for y in range(-2, 2)]
        for stones in (block, block[::-1], sorted(block, key=lambda s: (s[1], -s[0]))):
            self.assertEqual(most_stones_removed(stones), 15)
            order = removal_order(stones)
            self.assertEqual(len(order), 15)
            self.assert_legal(stones, order)

    def test_last_stone_joins_two_of_three_groups(self):
        # Three groups stand first. The last stone joins two of them and misses (9, 9).
        stones = [(0, 0), (0, 1), (5, 5), (5, 6), (9, 9), (0, 5)]
        self.assertEqual(removals_after_each_arrival(stones), [0, 1, 1, 2, 2, 4])
        self.assertEqual(most_value_removed(stones, [3, 0, 2, 2, 50, 0]), 7)

    def test_value_equal_to_the_minimum_in_two_groups(self):
        stones = [(0, 0), (0, 1), (4, 4), (4, 5)]
        self.assertEqual(most_value_removed(stones, [1, 1, 1, 10**30]), 1 + 10**30)


if __name__ == "__main__":
    unittest.main()
