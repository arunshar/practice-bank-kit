"""Tests for l043. The brute forces below check every block directly."""

import random
import unittest

from solution import (
    RunTracker,
    longest_equal_run,
    longest_run,
    longest_run_after_deletion,
    longest_run_block,
    longest_run_with_changes,
)

# (nums, target, max_changes, answer)
EXAMPLES = [
    ([1, 1, 0, 1, 1, 1], 1, 0, 3),
    ([1, 0, 1, 1, 0, 1], 1, 1, 4),
    ([3, 3, 1, 3, 0, 3, 3], 3, 0, 2),
    ([3, 3, 1, 3, 0, 3, 3], 3, 1, 4),
    ([3, 3, 1, 3, 0, 3, 3], 3, 2, 7),
    ([0, 0, 0], 1, 0, 0),
    ([0, 0, 0], 1, 2, 2),
    ([], 1, 5, 0),
]

BAD_INTS = [True, False, 1.0, "1", "\u0661", None]


def brute_window(nums, target, k):
    """First longest valid (start, end), with (0, 0) when nothing is valid."""
    best = (0, 0)
    for i in range(len(nums)):
        for j in range(i + 1, len(nums) + 1):
            if sum(v != target for v in nums[i:j]) <= k and j - i > best[1] - best[0]:
                best = (i, j)
    return best


def brute_plain(nums, target):
    return max(
        (
            j - i
            for i in range(len(nums))
            for j in range(i + 1, len(nums) + 1)
            if all(v == target for v in nums[i:j])
        ),
        default=0,
    )


def brute_deletion(nums, target):
    return max(
        (brute_plain(nums[:i] + nums[i + 1 :], target) for i in range(len(nums))),
        default=0,
    )


def brute_equal(nums, k):
    best = 0
    for i in range(len(nums)):
        for j in range(i + 1, len(nums) + 1):
            block = nums[i:j]
            if len(block) - max(block.count(v) for v in block) <= k:
                best = max(best, j - i)
    return best


def random_cases(seed, rounds):
    rng = random.Random(seed)
    for _ in range(rounds):
        size = rng.randint(0, 12)
        values = rng.choice([[0, 1], [1, 3], [-1, 0, 1, 3]])
        nums = [rng.choice(values) for _ in range(size)]
        yield nums, rng.choice([1, 3, -1]), rng.randint(0, 5)


class PlainRunTests(unittest.TestCase):
    def test_examples(self):
        for nums, target, k, answer in EXAMPLES:
            if k == 0:
                with self.subTest(nums=nums, target=target):
                    self.assertEqual(longest_run(nums, target), answer)

    def test_default_target_is_one(self):
        self.assertEqual(longest_run([3, 3, 3, 1, 1]), 2)

    def test_edges(self):
        self.assertEqual(longest_run([]), 0)
        self.assertEqual(longest_run([1]), 1)
        self.assertEqual(longest_run([0]), 0)
        self.assertEqual(longest_run([1, 1, 0]), 2)
        self.assertEqual(longest_run([0, 1, 1]), 2)

    def test_random(self):
        for nums, target, _ in random_cases(1, 500):
            self.assertEqual(longest_run(nums, target), brute_plain(nums, target))

    def test_bad_input(self):
        for bad in BAD_INTS:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    longest_run([1, bad])
                with self.assertRaises(ValueError):
                    longest_run([1], bad)


class ChangesTests(unittest.TestCase):
    def test_examples(self):
        for nums, target, k, answer in EXAMPLES:
            with self.subTest(nums=nums, target=target, k=k):
                self.assertEqual(longest_run_with_changes(nums, target, k), answer)

    def test_defaults(self):
        self.assertEqual(longest_run_with_changes([1, 1, 0, 1]), 2)

    def test_changes_at_or_above_length(self):
        self.assertEqual(longest_run_with_changes([0, 0], 1, 2), 2)
        self.assertEqual(longest_run_with_changes([0, 0], 1, 99), 2)

    def test_target_absent(self):
        self.assertEqual(longest_run_with_changes([0, 3, 0, 3], 7, 3), 3)

    def test_random(self):
        for nums, target, k in random_cases(2, 800):
            start, end = brute_window(nums, target, k)
            self.assertEqual(longest_run_with_changes(nums, target, k), end - start)

    def test_zero_and_negative_targets(self):
        self.assertEqual(longest_run_with_changes([0, -1, 0, 0, 5], 0, 1), 4)
        self.assertEqual(longest_run_with_changes([-1, 1, -1, -1, 1], -1, 1), 4)
        self.assertEqual(longest_run([0, 0, -1], 0), 2)

    def test_each_limit_around_the_number_of_others(self):
        # Three entries differ from the target, so the answer reaches 7 at k = 3.
        nums = [0, 1, 1, 0, 1, 0, 1]
        answers = [longest_run_with_changes(nums, 1, k) for k in (0, 1, 2, 3, 4, 10**18)]
        self.assertEqual(answers, [2, 4, 6, 7, 7, 7])

    def test_input_unchanged_and_one_pass_iterables(self):
        nums = [0, 1, 0, 1]
        longest_run_with_changes(nums, 1, 1)
        self.assertEqual(nums, [0, 1, 0, 1])
        self.assertEqual(longest_run_with_changes(iter(nums), 1, 1), 3)

    def test_large(self):
        n = 200_000
        self.assertEqual(longest_run_with_changes([0, 1] * (n // 2), 1, 1000), 2001)
        self.assertEqual(longest_run_with_changes([0] * n, 1, n // 2), n // 2)

    def test_bad_input(self):
        for function in (longest_run_with_changes, longest_run_block):
            for bad in BAD_INTS:
                with self.subTest(function=function.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        function([1, bad], 1, 0)
                    with self.assertRaises(ValueError):
                        function([1], bad, 0)
                    with self.assertRaises(ValueError):
                        function([1], 1, bad)
            with self.assertRaises(ValueError):
                function([1], 1, -1)


class WindowTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(longest_run_block([3, 3, 1, 3, 0, 3, 3], 3, 1), (0, 4))

    def test_tie_goes_to_smallest_start(self):
        self.assertEqual(longest_run_block([0, 1, 1, 0, 1, 1], 1, 0), (1, 3))

    def test_later_longer_block_wins(self):
        self.assertEqual(longest_run_block([1, 0, 1, 1], 1, 0), (2, 4))

    def test_zero_length(self):
        self.assertEqual(longest_run_block([], 1, 3), (0, 0))
        self.assertEqual(longest_run_block([0, 0], 1, 0), (0, 0))

    def test_random(self):
        for nums, target, k in random_cases(3, 800):
            self.assertEqual(
                longest_run_block(nums, target, k), brute_window(nums, target, k)
            )


class DeletionTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(longest_run_after_deletion([1, 1, 0, 1]), 3)
        self.assertEqual(longest_run_after_deletion([1, 1, 1]), 2)
        self.assertEqual(longest_run_after_deletion([1, 0, 0, 1]), 1)

    def test_edges(self):
        self.assertEqual(longest_run_after_deletion([]), 0)
        self.assertEqual(longest_run_after_deletion([1]), 0)
        self.assertEqual(longest_run_after_deletion([0]), 0)
        self.assertEqual(longest_run_after_deletion([0, 0]), 0)

    def test_random(self):
        for nums, target, _ in random_cases(4, 500):
            self.assertEqual(
                longest_run_after_deletion(nums, target), brute_deletion(nums, target)
            )

    def test_bad_input(self):
        for bad in BAD_INTS:
            with self.assertRaises(ValueError):
                longest_run_after_deletion([bad])
            with self.assertRaises(ValueError):
                longest_run_after_deletion([1], bad)


class EqualRunTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(longest_equal_run([1, 1, 3, 3, 3, 1], 0), 3)
        self.assertEqual(longest_equal_run([1, 1, 3, 3, 3, 1], 1), 4)
        self.assertEqual(longest_equal_run([1, 1, 3, 3, 3, 1], 2), 5)

    def test_edges(self):
        self.assertEqual(longest_equal_run([], 2), 0)
        self.assertEqual(longest_equal_run([5]), 1)
        self.assertEqual(longest_equal_run([1, 2, 3], 9), 3)

    def test_common_value_changes_after_a_long_block(self):
        # The count of the first value is out of date when the second one takes over.
        self.assertEqual(longest_equal_run([1] * 4 + [2, 3] * 4 + [3] * 3, 0), 4)
        self.assertEqual(longest_equal_run([1] * 4 + [2, 3] * 4 + [3] * 3, 1), 6)
        self.assertEqual(longest_equal_run([0, 0, -1, -1, -1, 0, -1], 1), 5)

    def test_random(self):
        for nums, _, k in random_cases(5, 800):
            self.assertEqual(longest_equal_run(nums, k), brute_equal(nums, k))

    def test_bad_input(self):
        for bad in BAD_INTS:
            with self.assertRaises(ValueError):
                longest_equal_run([bad], 0)
            with self.assertRaises(ValueError):
                longest_equal_run([1], bad)
        with self.assertRaises(ValueError):
            longest_equal_run([1], -1)


class RunTrackerTests(unittest.TestCase):
    def test_example(self):
        tracker = RunTracker(1, 1)
        self.assertEqual(tracker.best(), 0)
        self.assertEqual([tracker.add(v) for v in [1, 0, 1, 0, 1, 1]], [1, 2, 3, 3, 3, 4])
        self.assertEqual(tracker.best(), 4)

    def test_random_prefixes(self):
        for nums, target, k in random_cases(6, 300):
            tracker = RunTracker(target, k)
            for size, value in enumerate(nums, 1):
                start, end = brute_window(nums[:size], target, k)
                self.assertEqual(tracker.add(value), end - start)
                self.assertEqual(tracker.best(), end - start)

    def test_bad_value_changes_nothing(self):
        for bad in BAD_INTS:
            tracker = RunTracker(1, 1)
            tracker.add(1)
            tracker.add(0)
            with self.assertRaises(ValueError):
                tracker.add(bad)
            self.assertEqual(tracker.best(), 2)
            self.assertEqual(tracker.add(1), 3)

    def test_bad_settings(self):
        for bad in BAD_INTS:
            with self.assertRaises(ValueError):
                RunTracker(bad, 0)
            with self.assertRaises(ValueError):
                RunTracker(1, bad)
        with self.assertRaises(ValueError):
            RunTracker(1, -1)


if __name__ == "__main__":
    unittest.main()
