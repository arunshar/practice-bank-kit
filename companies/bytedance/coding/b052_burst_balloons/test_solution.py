"""Tests for b052. The reference answers come from trying every burst order."""
import random
import unittest
from functools import lru_cache
from itertools import permutations, product

from solution import best_burst_order, coins_for_order, max_coins, solve_text

# Row, most coins. The first row is from the source, and the others are mine.
EXAMPLES = [
    ([3, 1, 5, 8], 167),
    ([1, 5], 10),
    ([7], 7),
    ([2, 3, 2], 18),
    ([1, 2, 3], 12),
    ([4, 0, 5], 25),
    ([0, 0, 0], 0),
    ([], 0),
]


def play(nums, order):
    """Follow the rules literally: remove one balloon at a time from a real list."""
    row = [(position, value) for position, value in enumerate(nums)]
    coins = 0
    for position in order:
        at = [p for p, _ in row].index(position)
        left = row[at - 1][1] if at > 0 else 1
        right = row[at + 1][1] if at + 1 < len(row) else 1
        coins += left * row[at][1] * right
        del row[at]
    return coins


def brute_all_orders(nums):
    return max(play(nums, order) for order in permutations(range(len(nums))))


@lru_cache(maxsize=None)
def brute_by_row(row):
    """Try each balloon as the next one to burst. The state is the row that is left."""
    best = 0
    for i, value in enumerate(row):
        left = row[i - 1] if i > 0 else 1
        right = row[i + 1] if i + 1 < len(row) else 1
        best = max(best, left * value * right + brute_by_row(row[:i] + row[i + 1:]))
    return best


class MaxCoinsTests(unittest.TestCase):
    def test_examples(self):
        for nums, expected in EXAMPLES:
            with self.subTest(nums=nums):
                self.assertEqual(max_coins(nums), expected)
                self.assertEqual(brute_all_orders(nums), expected)

    def test_every_short_row(self):
        for length in range(6):
            for nums in product(range(4), repeat=length):
                self.assertEqual(max_coins(nums), brute_by_row(nums), nums)

    def test_random_rows_against_all_orders(self):
        rng = random.Random(52)
        for _ in range(60):
            nums = [rng.randint(0, 100) for _ in range(rng.randint(1, 6))]
            self.assertEqual(max_coins(nums), brute_all_orders(nums), nums)

    def test_random_longer_rows(self):
        rng = random.Random(520)
        for _ in range(60):
            nums = [rng.randint(0, rng.choice([2, 9, 100])) for _ in range(rng.randint(7, 10))]
            self.assertEqual(max_coins(nums), brute_by_row(tuple(nums)), nums)

    def test_reversed_row_and_removed_zeros_keep_the_answer(self):
        rng = random.Random(5200)
        for _ in range(60):
            nums = [rng.choice([0, 0, 1, 2, 7, 50]) for _ in range(rng.randint(0, 20))]
            answer = max_coins(nums)
            self.assertEqual(max_coins(nums[::-1]), answer)
            self.assertEqual(max_coins([x for x in nums if x != 0]), answer)

    def test_rows_of_ones_earn_one_coin_each(self):
        for length in (1, 2, 17, 60):
            self.assertEqual(max_coins([1] * length), length)

    def test_equal_numbers_closed_form(self):
        # n equal numbers x earn (n - 2) * x^3 + x^2 + x when n >= 2 and x >= 1.
        for length in (2, 3, 40):
            for x in (1, 2, 100):
                self.assertEqual(max_coins([x] * length), (length - 2) * x**3 + x**2 + x)

    def test_largest_row_in_the_constraints(self):
        self.assertEqual(max_coins([100] * 300), 298 * 100**3 + 100**2 + 100)

    def test_numbers_above_the_stated_limit_work(self):
        self.assertEqual(max_coins([10**12]), 10**12)
        self.assertEqual(max_coins([101, 200]), 101 * 200 + 200)

    def test_zeros_must_burst_first(self):
        # Every 0 must burst before the numbers beside it, or a payment is lost.
        self.assertEqual(max_coins([0, 9, 0]), 9)
        self.assertEqual(max_coins([9, 0, 0, 9]), 90)
        self.assertEqual(max_coins([0, 3, 1, 5, 8, 0]), 167)

    def test_split_point_can_move_left(self):
        # Follow-up 6: in padded [1, 1, 2, 1, 3, 1] the best split of (0, 3) is 2, but the best
        # split of the wider range (0, 4) is 1. A Knuth-style limit on the split is not safe.
        self.assertEqual(max_coins([1, 2, 1, 3]), brute_all_orders([1, 2, 1, 3]))
        for row in permutations([1, 1, 2, 3, 4]):
            self.assertEqual(max_coins(row), brute_by_row(row))

    def test_long_uneven_row(self):
        # No burst can pay more than 2, because the row holds a single 2 and it counts once.
        # Bursting the ones from right to left pays 2 every time, and so does the last balloon.
        self.assertEqual(max_coins([1] * 299 + [2]), 2 * 300)
        self.assertEqual(max_coins([2] + [1] * 299), 2 * 300)

    def test_input_is_not_changed(self):
        nums = [3, 1, 5, 8]
        max_coins(nums)
        best_burst_order(nums)
        self.assertEqual(nums, [3, 1, 5, 8])

    def test_bad_numbers(self):
        for nums in ([-1], [3, -1, 5], [1.0], ["3"], [True], [None], "31"):
            for function in (max_coins, best_burst_order):
                with self.subTest(nums=nums, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function(nums)


class OrderTests(unittest.TestCase):
    def assert_best_order(self, nums):
        coins, order = best_burst_order(nums)
        self.assertEqual(sorted(order), list(range(len(nums))), nums)
        self.assertEqual(play(nums, order), coins, nums)
        self.assertEqual(coins_for_order(nums, order), coins, nums)
        self.assertEqual(coins, max_coins(nums), nums)

    def test_examples(self):
        for nums, expected in EXAMPLES:
            with self.subTest(nums=nums):
                self.assertEqual(best_burst_order(nums)[0], expected)
                self.assert_best_order(nums)

    def test_source_example_order(self):
        # Only one order earns 167 here, so the test can compare the whole order.
        self.assertEqual(best_burst_order([3, 1, 5, 8]), (167, [1, 2, 0, 3]))

    def test_any_best_order_is_accepted_on_a_tie(self):
        for nums, coins in (([0, 0, 0], 0), ([1, 1], 2)):
            with self.subTest(nums=nums):
                self.assertEqual(best_burst_order(nums)[0], coins)
                self.assert_best_order(nums)

    def test_random_rows(self):
        rng = random.Random(2052)
        for _ in range(100):
            self.assert_best_order([rng.randint(0, 9) for _ in range(rng.randint(0, 25))])

    def test_coins_for_order_matches_the_literal_game(self):
        rng = random.Random(12052)
        for _ in range(200):
            nums = [rng.randint(0, 9) for _ in range(rng.randint(0, 12))]
            order = list(range(len(nums)))
            rng.shuffle(order)
            self.assertEqual(coins_for_order(nums, order), play(nums, order))

    def test_greedy_orders_lose_on_the_source_example(self):
        nums = [3, 1, 5, 8]
        self.assertEqual(coins_for_order(nums, [1, 0, 2, 3]), 78)  # smallest number first
        self.assertEqual(coins_for_order(nums, [2, 1, 0, 3]), 96)  # most coins now first
        self.assertEqual(max_coins(nums), 167)

    def test_bad_orders(self):
        for order in ([0, 1], [0, 1, 1], [0, 1, 3], [0, 1, -1], [0, 1, 2, 2],
                      [0, 1, 2.0], [0, True, 2], []):
            with self.subTest(order=order):
                with self.assertRaises(ValueError):
                    coins_for_order([4, 5, 6], order)
        with self.assertRaises(ValueError):
            coins_for_order([4, -5], [0, 1])


class TextTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve_text("4\n3 1 5 8\n"), "167")

    def test_small_inputs(self):
        self.assertEqual(solve_text("1\n7"), "7")
        self.assertEqual(solve_text("0\n\n"), "0")

    def test_bad_text(self):
        for text in ("", "  \n", "3\n1 2", "1\n1 2", "1\n-4", "-1\n", "1\n2.5",
                     "1\n\u0663", "1\n\u00b2", "1\n+4", "2\n1,2"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_text(text)


if __name__ == "__main__":
    unittest.main()
