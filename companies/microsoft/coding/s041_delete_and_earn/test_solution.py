import random
import unittest
from functools import lru_cache

from solution import choose_values, max_points, max_points_with_reach


@lru_cache(maxsize=None)
def play_every_game(remaining, reach):
    """Try every legal move on a sorted tuple and return the best score."""
    best = 0
    for i, v in enumerate(remaining):
        rest = remaining[:i] + remaining[i + 1:]
        rest = tuple(x for x in rest if x == v or abs(x - v) > reach)
        best = max(best, v + play_every_game(rest, reach))
    return best


EXAMPLES = [
    ([6, 7, 8], 14),
    ([3, 4, 4, 4, 5], 12),
    ([8, 8, 8], 24),
    ([10, 20, 21, 10], 41),
    ([6, 6, 7, 8, 9, 9], 30),
    ([], 0),
]


class BaseTest(unittest.TestCase):
    def test_examples(self):
        for nums, expected in EXAMPLES:
            with self.subTest(nums=nums):
                self.assertEqual(max_points(nums), expected)

    def test_single_element(self):
        self.assertEqual(max_points([1]), 1)

    def test_difference_of_one_and_two(self):
        self.assertEqual(max_points([4, 5]), 5)
        self.assertEqual(max_points([4, 6]), 10)

    def test_tie_between_neighbors(self):
        self.assertEqual(max_points([2, 2, 2, 3, 3]), 6)

    def test_order_does_not_matter_and_input_is_kept(self):
        nums = [9, 6, 8, 9, 7, 6]
        self.assertEqual(max_points(nums), 30)
        self.assertEqual(nums, [9, 6, 8, 9, 7, 6])

    def test_very_large_separated_values(self):
        self.assertEqual(max_points([10**12, 1, 10**12 - 1]), 10**12 + 1)

    def test_long_consecutive_run(self):
        # From each pair (1, 2), (3, 4), ... at most the larger one is scored.
        n = 100000
        nums = list(range(n, 0, -1))
        self.assertEqual(max_points(nums), sum(range(2, n + 1, 2)))

    def test_invalid_values(self):
        for bad in ([0], [3, -1], [True], [2.0], ["3"], [None]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    max_points(bad)

    def test_many_runs_split_by_one_missing_value(self):
        # Each run is (v, v + 1, v + 2) and the next run starts at v + 4.
        nums = [v for start in range(1, 40000, 4) for v in range(start, start + 3)]
        random.Random(7).shuffle(nums)
        expected = sum(2 * start + 2 for start in range(1, 40000, 4))
        self.assertEqual(max_points(nums), expected)

    def test_many_copies_and_no_neighbors(self):
        self.assertEqual(max_points([5] * 50000 + [7] * 50000), 600000)
        # Every value is far from the next one, so all of them are scored.
        nums = [10**9 * i for i in range(1, 50001)]
        self.assertEqual(max_points(nums), sum(nums))

    def test_non_ascii_digits_are_not_integers(self):
        for bad in (["\u0663"], "\u0661\u0662", [3, "\uff13"]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    max_points(bad)

    def test_random_against_every_game(self):
        rng = random.Random(41)
        for _ in range(600):
            nums = [rng.randint(1, 9) for _ in range(rng.randint(0, 8))]
            with self.subTest(nums=nums):
                self.assertEqual(
                    max_points(nums), play_every_game(tuple(sorted(nums)), 1)
                )


class ChooseValuesTest(unittest.TestCase):
    def check(self, nums, expected_score):
        chosen = choose_values(nums)
        self.assertEqual(chosen, sorted(set(chosen)))
        self.assertTrue(set(chosen) <= set(nums))
        for low, high in zip(chosen, chosen[1:]):
            self.assertGreater(high - low, 1)
        self.assertEqual(sum(v * nums.count(v) for v in chosen), expected_score)

    def test_examples(self):
        self.assertEqual(choose_values([6, 6, 7, 8, 9, 9]), [6, 9])
        self.assertEqual(choose_values([]), [])
        for nums, expected in EXAMPLES:
            with self.subTest(nums=nums):
                self.check(nums, expected)

    def test_tie_accepts_any_best_choice(self):
        self.check([2, 2, 2, 3, 3], 6)

    def test_random(self):
        rng = random.Random(42)
        for _ in range(400):
            nums = [rng.randint(1, 10) for _ in range(rng.randint(0, 8))]
            with self.subTest(nums=nums):
                self.check(nums, play_every_game(tuple(sorted(nums)), 1))

    def test_invalid_values(self):
        for bad in ([0], [-2], [False], [1.5]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    choose_values(bad)


class ReachTest(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(max_points_with_reach([6, 7, 8], 1), 14)
        self.assertEqual(max_points_with_reach([6, 7, 8], 2), 8)

    def test_reach_zero_keeps_everything(self):
        self.assertEqual(max_points_with_reach([6, 7, 8, 8], 0), 29)

    def test_difference_equal_to_reach_is_deleted(self):
        self.assertEqual(max_points_with_reach([5, 8], 3), 8)
        self.assertEqual(max_points_with_reach([5, 9], 3), 14)

    def test_empty_and_huge_reach(self):
        self.assertEqual(max_points_with_reach([], 5), 0)
        self.assertEqual(max_points_with_reach([1, 1, 1, 2], 10**15), 3)

    def test_random_against_every_game(self):
        rng = random.Random(43)
        for _ in range(500):
            nums = [rng.randint(1, 12) for _ in range(rng.randint(0, 7))]
            reach = rng.randint(0, 5)
            with self.subTest(nums=nums, reach=reach):
                self.assertEqual(
                    max_points_with_reach(nums, reach),
                    play_every_game(tuple(sorted(nums)), reach),
                )

    def test_invalid_input(self):
        for reach in (-1, True, 1.0, None):
            with self.subTest(reach=reach):
                with self.assertRaises(ValueError):
                    max_points_with_reach([1, 2], reach)
        with self.assertRaises(ValueError):
            max_points_with_reach([0], 1)


if __name__ == "__main__":
    unittest.main()
