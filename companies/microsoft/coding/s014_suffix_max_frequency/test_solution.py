"""Tests for s014: count of the maximum value in each queried suffix."""
import random
import unittest

from solution import (
    GrowingSuffixMax,
    RangeMaxCounter,
    count_suffix_max,
    count_suffix_max_with_policy,
)


def brute(values):
    """Count the maximum of a non-empty list by looking at every value."""
    return list(values).count(max(values))


class BaseProblem(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(count_suffix_max([7, 5, 7, 2, 7], [0, 1, 2, 3, 4]), [3, 2, 2, 1, 1])

    def test_own_examples(self):
        cases = [
            ([1, 2, 3], [0, 1, 2], [1, 1, 1]),
            ([3, 2, 1], [0, 1, 2], [1, 1, 1]),
            ([4, 4, 4], [2, 0, 0], [1, 3, 3]),
            ([-5, -2, -2, -9], [0, 2, 3], [2, 1, 1]),
            ([9, 1, 1], [0, 1], [1, 2]),
        ]
        for nums, query, expected in cases:
            with self.subTest(nums=nums):
                self.assertEqual(count_suffix_max(nums, query), expected)

    def test_single_value_and_zeros(self):
        self.assertEqual(count_suffix_max([0], [0]), [1])
        self.assertEqual(count_suffix_max([0, -1, 0], [0, 1, 2]), [2, 1, 1])

    def test_new_maximum_after_a_long_tie(self):
        nums = [0, 8, -1, -1, 0, -1, 0]
        self.assertEqual(count_suffix_max(nums, [6, 5, 3, 1, 0]), [1, 1, 2, 1, 1])

    def test_values_beyond_64_bits(self):
        big = 10**30
        self.assertEqual(count_suffix_max([-big, big, big - 1, big], [0, 2, 3]), [2, 1, 1])
        self.assertEqual(count_suffix_max([-big, -big], [0]), [2])

    def test_empty_query(self):
        self.assertEqual(count_suffix_max([1, 2], []), [])
        self.assertEqual(count_suffix_max([], []), [])

    def test_invalid_positions_raise(self):
        for nums, idx in [([1, 2], -1), ([1, 2], 2), ([1, 2], 3), ([], 0), ([], -1)]:
            with self.subTest(nums=nums, idx=idx):
                with self.assertRaises(ValueError):
                    count_suffix_max(nums, [idx])

    def test_inputs_are_unchanged(self):
        nums, query = [2, 3, 3], [2, 0]
        count_suffix_max(nums, query)
        self.assertEqual((nums, query), ([2, 3, 3], [2, 0]))

    def test_random_against_brute(self):
        rng = random.Random(14)
        for _ in range(1500):
            nums = [rng.randint(-3, 3) for _ in range(rng.randint(1, 12))]
            query = [rng.randrange(len(nums)) for _ in range(rng.randint(0, 15))]
            expected = [brute(nums[idx:]) for idx in query]
            self.assertEqual(count_suffix_max(nums, query), expected)

    def test_large_input(self):
        n = 100_000
        answers = count_suffix_max([5] * n, list(range(n)))
        self.assertEqual(answers, list(range(n, 0, -1)))


class InvalidPolicy(unittest.TestCase):
    def test_skip(self):
        self.assertEqual(
            count_suffix_max_with_policy([4, 4], [-1, 0, 2, 1], "skip"), [2, 1])

    def test_sentinel(self):
        self.assertEqual(
            count_suffix_max_with_policy([4, 4], [-1, 0, 2, 1], "sentinel"), [-1, 2, -1, 1])
        self.assertEqual(
            count_suffix_max_with_policy([], [0], "sentinel", sentinel=0), [0])

    def test_raise(self):
        with self.assertRaises(ValueError):
            count_suffix_max_with_policy([4, 4], [0, 2], "raise")

    def test_unknown_policy(self):
        with self.assertRaises(ValueError):
            count_suffix_max_with_policy([1], [0], "ignore")


class Growing(unittest.TestCase):
    def test_answers_change_as_values_arrive(self):
        g = GrowingSuffixMax([7, 5])
        self.assertEqual([g.query(0), g.query(1)], [1, 1])
        g.append(7)
        self.assertEqual([g.query(i) for i in range(3)], [2, 1, 1])
        g.append(8)
        self.assertEqual([g.query(i) for i in range(4)], [1, 1, 1, 1])
        self.assertEqual(len(g), 4)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            GrowingSuffixMax().query(0)
        for idx in (-1, 1):
            with self.assertRaises(ValueError):
                GrowingSuffixMax([3]).query(idx)

    def test_random_against_brute(self):
        rng = random.Random(15)
        for _ in range(200):
            g, nums = GrowingSuffixMax(), []
            for _ in range(15):
                value = rng.randint(-2, 2)
                g.append(value)
                nums.append(value)
                self.assertEqual([g.query(i) for i in range(len(nums))],
                                 [brute(nums[i:]) for i in range(len(nums))])


class Ranges(unittest.TestCase):
    def test_small(self):
        r = RangeMaxCounter([7, 5, 7, 2, 7])
        self.assertEqual(r.query(0, 5), 3)
        self.assertEqual(r.query(0, 4), 2)
        self.assertEqual(r.query(1, 2), 1)
        r.update(1, 7)
        self.assertEqual(r.query(0, 3), 3)
        r.update(0, 9)
        self.assertEqual(r.query(0, 5), 1)

    def test_invalid(self):
        r = RangeMaxCounter([1, 2])
        for left, right in [(-1, 1), (0, 3), (1, 1), (2, 1), (2, 2)]:
            with self.subTest(left=left, right=right):
                with self.assertRaises(ValueError):
                    r.query(left, right)
        for idx in (-1, 2):
            with self.assertRaises(ValueError):
                r.update(idx, 5)
        with self.assertRaises(ValueError):
            RangeMaxCounter([]).query(0, 0)

    def test_random_against_brute(self):
        rng = random.Random(16)
        for _ in range(200):
            nums = [rng.randint(-2, 2) for _ in range(rng.randint(1, 11))]
            r = RangeMaxCounter(nums)
            for _ in range(4):
                for left in range(len(nums)):
                    for right in range(left + 1, len(nums) + 1):
                        self.assertEqual(r.query(left, right), brute(nums[left:right]))
                idx, value = rng.randrange(len(nums)), rng.randint(-3, 3)
                nums[idx] = value
                r.update(idx, value)


if __name__ == "__main__":
    unittest.main()
