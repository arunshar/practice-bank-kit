"""Tests for s030. The brute forces below check every block directly."""

import random
import unittest

from solution import (
    OnesTracker,
    longest_ones,
    longest_ones_after_deletion,
    longest_ones_block,
    longest_ones_for_limits,
    solve_json,
)

SOURCE_NUMS = [1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 0]

# (nums, k, answer). The first one comes from the source.
EXAMPLES = [
    (SOURCE_NUMS, 2, 6),
    ([1, 0, 1, 1, 0, 1], 0, 2),
    ([1, 0, 1, 1, 0, 1], 1, 4),
    ([0, 0, 0], 0, 0),
    ([0, 0, 0], 2, 2),
    ([1, 1, 1], 0, 3),
    ([1, 0, 1], 3, 3),
]

BAD_BITS = [True, False, 2, -1, 1.0, 0.0, "1", "\u0661", None]
BAD_COUNTS = [True, False, -1, 1.0, "1", None]


def brute_block(nums, k):
    """First longest valid (start, end), with (0, 0) when nothing is valid."""
    best = (0, 0)
    for i in range(len(nums)):
        for j in range(i + 1, len(nums) + 1):
            if nums[i:j].count(0) <= k and j - i > best[1] - best[0]:
                best = (i, j)
    return best


def brute_length(nums, k):
    start, end = brute_block(nums, k)
    return end - start


def random_cases(seed, rounds):
    rng = random.Random(seed)
    for _ in range(rounds):
        share = rng.choice([0.2, 0.5, 0.8])
        nums = [int(rng.random() < share) for _ in range(rng.randint(0, 13))]
        yield nums, rng.randint(0, 6)


class LongestOnesTests(unittest.TestCase):
    def test_examples(self):
        for nums, k, answer in EXAMPLES:
            with self.subTest(nums=nums, k=k):
                self.assertEqual(longest_ones(nums, k), answer)

    def test_edges(self):
        self.assertEqual(longest_ones([], 0), 0)
        self.assertEqual(longest_ones([], 4), 0)
        self.assertEqual(longest_ones([0], 0), 0)
        self.assertEqual(longest_ones([0], 1), 1)
        self.assertEqual(longest_ones([1], 0), 1)
        self.assertEqual(longest_ones([0, 1, 1], 0), 2)
        self.assertEqual(longest_ones([1, 1, 0], 0), 2)

    def test_each_k_around_the_zero_count(self):
        nums = [0, 1, 1, 0, 1, 0, 1]  # three zeros
        answers = [longest_ones(nums, k) for k in (0, 1, 2, 3, 4, 10**18)]
        self.assertEqual(answers, [2, 4, 6, 7, 7, 7])

    def test_best_block_position(self):
        # The best block sits at the front, in the middle, at the back, or is everything.
        self.assertEqual(longest_ones([0, 1, 1, 0, 0, 1], 1), 3)
        self.assertEqual(longest_ones([1, 0, 0, 1, 1, 0], 1), 3)
        self.assertEqual(longest_ones([1, 0, 1, 0, 0, 1, 1, 1], 2), 6)
        self.assertEqual(longest_ones([0, 1, 1, 1, 0], 2), 5)

    def test_input_unchanged_and_tuple_accepted(self):
        nums = [0, 1, 0, 1]
        self.assertEqual(longest_ones(nums, 1), 3)
        self.assertEqual(nums, [0, 1, 0, 1])
        self.assertEqual(longest_ones((0, 1, 0, 1), 1), 3)

    def test_random(self):
        for nums, k in random_cases(1, 1000):
            with self.subTest(nums=nums, k=k):
                self.assertEqual(longest_ones(nums, k), brute_length(nums, k))

    def test_largest_size(self):
        n = 100_000
        self.assertEqual(longest_ones([0, 1] * (n // 2), 1000), 2001)
        self.assertEqual(longest_ones([0] * n, n // 2), n // 2)
        self.assertEqual(longest_ones([1] * n, 0), n)

    def test_bad_input(self):
        for function in (longest_ones, longest_ones_block):
            for bad in BAD_BITS:
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function([1, bad], 1)
            for bad in BAD_COUNTS:
                with self.subTest(function=function.__name__, k=bad):
                    with self.assertRaises(ValueError):
                        function([1], bad)
                    with self.assertRaises(ValueError):
                        function([], bad)


class SolveJsonTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve_json('{"nums":[1,1,1,0,0,0,1,1,1,1,0],"k":2}'), 6)

    def test_extra_key_is_ignored(self):
        self.assertEqual(solve_json('{"k": 0, "nums": [1, 0], "id": 7}'), 1)

    def test_bad_text(self):
        for text in (
            "",
            "{",
            "[1, 0]",
            "5",
            '{"nums": [1]}',
            '{"k": 1}',
            '{"nums": "101", "k": 1}',
            '{"nums": {}, "k": 1}',
            '{"nums": null, "k": 1}',
            '{"nums": [1, true], "k": 1}',
            '{"nums": [1], "k": -1}',
            '{"nums": [1], "k": 1.0}',
        ):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve_json(text)

    def test_deeply_nested_text(self):
        for text in ("[" * 200_000, '{"k": 1, "nums": ' + "[" * 200_000):
            with self.assertRaises(ValueError):
                solve_json(text)


class BlockTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(longest_ones_block(SOURCE_NUMS, 2), (4, 10))

    def test_tie_goes_to_smallest_start(self):
        self.assertEqual(longest_ones_block([0, 1, 1, 0, 1, 1], 0), (1, 3))

    def test_later_longer_block_wins(self):
        self.assertEqual(longest_ones_block([1, 0, 1, 1], 0), (2, 4))

    def test_zero_length(self):
        self.assertEqual(longest_ones_block([], 3), (0, 0))
        self.assertEqual(longest_ones_block([0, 0], 0), (0, 0))

    def test_random(self):
        for nums, k in random_cases(2, 1000):
            with self.subTest(nums=nums, k=k):
                self.assertEqual(longest_ones_block(nums, k), brute_block(nums, k))


class DeletionTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(longest_ones_after_deletion([1, 1, 0, 1]), 3)
        self.assertEqual(longest_ones_after_deletion([1, 1, 1]), 2)

    def test_edges(self):
        for nums, answer in (([], 0), ([1], 0), ([0], 0), ([0, 0], 0), ([1, 0, 0, 1], 1)):
            with self.subTest(nums=nums):
                self.assertEqual(longest_ones_after_deletion(nums), answer)

    def test_random(self):
        for nums, _ in random_cases(3, 500):
            expected = max(
                (brute_length(nums[:i] + nums[i + 1 :], 0) for i in range(len(nums))),
                default=0,
            )
            with self.subTest(nums=nums):
                self.assertEqual(longest_ones_after_deletion(nums), expected)

    def test_bad_input(self):
        for bad in BAD_BITS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_ones_after_deletion([bad])


class ManyLimitsTests(unittest.TestCase):
    def test_example_and_order(self):
        nums = [1, 0, 1, 1, 0, 1]
        self.assertEqual(longest_ones_for_limits(nums, [0, 1, 2]), [2, 4, 6])
        self.assertEqual(longest_ones_for_limits(nums, [9, 0, 1, 0]), [6, 2, 4, 2])

    def test_edges(self):
        self.assertEqual(longest_ones_for_limits([1, 0], []), [])
        self.assertEqual(longest_ones_for_limits([], [0, 3]), [0, 0])
        self.assertEqual(longest_ones_for_limits([1, 1], [0]), [2])
        self.assertEqual(longest_ones_for_limits([0, 0], [0, 1, 2]), [0, 1, 2])

    def test_random(self):
        limits = list(range(8))
        for nums, _ in random_cases(4, 300):
            with self.subTest(nums=nums):
                self.assertEqual(
                    longest_ones_for_limits(nums, limits),
                    [brute_length(nums, k) for k in limits],
                )

    def test_bad_input(self):
        for bad in BAD_BITS:
            with self.subTest(bit=bad), self.assertRaises(ValueError):
                longest_ones_for_limits([1, bad], [0])
        for bad in BAD_COUNTS:
            with self.subTest(limit=bad), self.assertRaises(ValueError):
                longest_ones_for_limits([1], [0, bad])


class OnesTrackerTests(unittest.TestCase):
    def test_example(self):
        tracker = OnesTracker(1)
        self.assertEqual(tracker.best(), 0)
        self.assertEqual([tracker.add(b) for b in [1, 0, 1, 0, 1, 1]], [1, 2, 3, 3, 3, 4])
        self.assertEqual(tracker.best(), 4)

    def test_random_prefixes(self):
        for nums, k in random_cases(5, 300):
            tracker = OnesTracker(k)
            for size, bit in enumerate(nums, 1):
                expected = brute_length(nums[:size], k)
                self.assertEqual(tracker.add(bit), expected)
                self.assertEqual(tracker.best(), expected)

    def test_bad_bit_changes_nothing(self):
        for bad in BAD_BITS:
            tracker = OnesTracker(1)
            tracker.add(1)
            tracker.add(0)
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    tracker.add(bad)
                self.assertEqual(tracker.best(), 2)
                self.assertEqual(tracker.add(1), 3)

    def test_bad_k(self):
        for bad in BAD_COUNTS:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                OnesTracker(bad)


if __name__ == "__main__":
    unittest.main()
