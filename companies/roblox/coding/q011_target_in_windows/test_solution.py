"""Tests for q011. They import only from the module solution."""

import random
import unittest

from solution import (
    best_window_start,
    best_window_start_from_stream,
    best_window_starts,
    most_repeated_window,
    window_contents_with_target,
    windows_containing_target,
)


def all_windows(nums, k):
    """Every (start, window) pair, built directly from the definition."""
    if k <= 0:
        return []
    return [(s, nums[s:s + k]) for s in range(len(nums)) if s + k <= len(nums)]


def brute_containing(nums, k, target):
    return [s for s, window in all_windows(nums, k) if target in window]


def brute_best(nums, k, target):
    ranked = [(-window.count(target), s) for s, window in all_windows(nums, k)]
    return min(ranked)[1] if ranked else -1


def brute_most_repeated(nums, k):
    ranked = [
        (-window.count(v), s, v) for s, window in all_windows(nums, k) for v in window
    ]
    return min(ranked)[1:] if ranked else None


class SourceExamples(unittest.TestCase):
    def test_part1(self):
        cases = [
            ([1, 3, 2, 3, 4, 3, 5], 3, 3, [0, 1, 2, 3, 4]),
            ([1, 2, 4, 5, 3, 6, 7, 8], 3, 3, [2, 3, 4]),
            ([1, 2, 4, 5], 2, 3, []),
            ([1, 3], 5, 3, []),
        ]
        for nums, k, target, want in cases:
            with self.subTest(nums=nums, k=k):
                self.assertEqual(windows_containing_target(nums, k, target), want)

    def test_part2(self):
        cases = [
            ([3, 1, 3, 2, 3, 3, 4, 3], 4, 3, 2),
            ([3, 1, 1, 3, 1, 1], 3, 3, 0),
            ([1, 2, 4, 5], 2, 3, 0),
            ([1, 3], 5, 3, -1),
            ([3, 1, 3], 3, 3, 0),
        ]
        for nums, k, target, want in cases:
            with self.subTest(nums=nums, k=k):
                self.assertEqual(best_window_start(nums, k, target), want)
                self.assertEqual(
                    best_window_start_from_stream(iter(nums), k, target), want
                )


class EdgeCases(unittest.TestCase):
    def test_non_positive_k(self):
        for nums in ([], [3], [3, 3, 1]):
            for k in (0, -1, -2):
                with self.subTest(nums=nums, k=k):
                    self.assertEqual(windows_containing_target(nums, k, 3), [])
                    self.assertEqual(best_window_start(nums, k, 3), -1)
                    self.assertEqual(window_contents_with_target(nums, k, 3), [])
                    self.assertEqual(best_window_starts(nums, k, [3, 8]), {3: -1, 8: -1})
                    self.assertIsNone(most_repeated_window(nums, k))
                    self.assertEqual(best_window_start_from_stream(nums, k, 3), -1)

    def test_empty_array(self):
        self.assertEqual(windows_containing_target([], 1, 3), [])
        self.assertEqual(best_window_start([], 1, 3), -1)
        self.assertEqual(best_window_start_from_stream([], 1, 3), -1)
        self.assertEqual(best_window_starts([], 1, [3]), {3: -1})
        self.assertIsNone(most_repeated_window([], 1))

    def test_k_one_more_than_length(self):
        self.assertEqual(windows_containing_target([3, 3], 3, 3), [])
        self.assertEqual(best_window_start([3, 3], 3, 3), -1)
        self.assertEqual(best_window_start_from_stream([3, 3], 3, 3), -1)
        self.assertIsNone(most_repeated_window([3, 3], 3))

    def test_every_element_is_the_target(self):
        self.assertEqual(windows_containing_target([7] * 5, 2, 7), [0, 1, 2, 3])
        self.assertEqual(best_window_start([7] * 5, 2, 7), 0)

    def test_k_is_one(self):
        self.assertEqual(windows_containing_target([1, 3, 2, 3], 1, 3), [1, 3])
        self.assertEqual(best_window_start([1, 3, 2, 3], 1, 3), 1)
        self.assertEqual(best_window_start([1, 3, 2, 3], 1, 9), 0)

    def test_k_equals_length(self):
        self.assertEqual(windows_containing_target([1, 2, 3], 3, 3), [0])
        self.assertEqual(windows_containing_target([1, 2, 4], 3, 3), [])

    def test_target_only_in_last_position(self):
        self.assertEqual(windows_containing_target([1, 1, 1, 3], 2, 3), [2])
        self.assertEqual(best_window_start([1, 1, 1, 3], 2, 3), 2)

    def test_target_only_in_first_position(self):
        self.assertEqual(windows_containing_target([3, 1, 1, 1], 2, 3), [0])
        self.assertEqual(best_window_start([3, 1, 1, 1], 2, 3), 0)

    def test_zero_and_negative_values(self):
        self.assertEqual(windows_containing_target([0, -1, 0, 5], 2, -1), [0, 1])
        self.assertEqual(best_window_start([5, 0, -1, 0, 0], 2, 0), 3)

    def test_input_is_not_changed(self):
        nums = [3, 1, 3, 2]
        windows_containing_target(nums, 2, 3)
        best_window_start(nums, 2, 3)
        window_contents_with_target(nums, 2, 3)
        best_window_starts(nums, 2, [3])
        most_repeated_window(nums, 2)
        self.assertEqual(nums, [3, 1, 3, 2])


class ReadCounter(list):
    """A list that counts index reads and refuses slices."""

    reads = 0

    def __getitem__(self, index):
        if isinstance(index, slice):
            raise AssertionError("a slice copies the window")
        self.reads += 1
        return super().__getitem__(index)


class Adversarial(unittest.TestCase):
    def test_target_leaves_while_another_enters(self):
        # The count stays at 1 for every window, although both ends change.
        nums = [3, 0, 3, 0, 3, 0]
        self.assertEqual(windows_containing_target(nums, 2, 3), [0, 1, 2, 3, 4])
        self.assertEqual(best_window_start(nums, 2, 3), 0)
        self.assertEqual(best_window_starts(nums, 2, [3, 0]), {3: 0, 0: 0})
        self.assertEqual(best_window_start_from_stream(nums, 2, 3), 0)

    def test_count_drops_to_zero_and_returns(self):
        nums = [-1, -1, 0, 0, 0, -1, -1, -1]
        self.assertEqual(windows_containing_target(nums, 3, -1), [0, 1, 3, 4, 5])
        self.assertEqual(best_window_start(nums, 3, -1), 5)
        self.assertEqual(best_window_start(nums, 2, -1), 0)  # an equal later run loses
        self.assertEqual(most_repeated_window(nums, 3), (2, 0))

    def test_reads_stay_linear_for_a_middle_sized_window(self):
        n, k = 2000, 1000
        for call in (windows_containing_target, best_window_start):
            with self.subTest(call=call.__name__):
                nums = ReadCounter([0] * n)
                call(nums, k, 0)
                self.assertLessEqual(nums.reads, 2 * n)


class Variants(unittest.TestCase):
    def test_window_contents(self):
        self.assertEqual(
            window_contents_with_target([1, 2, 4, 5, 3, 6], 3, 3),
            [[4, 5, 3], [5, 3, 6]],
        )

    def test_many_targets(self):
        self.assertEqual(
            best_window_starts([5, 7, 7, 5, 5], 2, [5, 7, 9]), {5: 3, 7: 1, 9: 0}
        )
        self.assertEqual(best_window_starts([5, 7], 1, [7, 7]), {7: 1})
        self.assertEqual(best_window_starts([5, 7], 1, []), {})

    def test_most_repeated_window(self):
        self.assertEqual(most_repeated_window([4, 1, 2, 2, 1, 1, 1], 3), (4, 1))

    def test_most_repeated_window_ties(self):
        self.assertEqual(most_repeated_window([9, 2, 9, 2], 4), (0, 2))
        self.assertEqual(most_repeated_window([8, 8, 1, 1], 2), (0, 8))

    def test_stream_accepts_a_generator(self):
        self.assertEqual(
            best_window_start_from_stream((x for x in [1, 3, 1, 3, 3]), 2, 3), 3
        )


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(11)
        for _ in range(4000):
            n = rng.randint(0, 12)
            nums = [rng.randint(-1, 2) for _ in range(n)]
            k = rng.randint(-1, n + 2)
            target = rng.randint(-1, 3)
            with self.subTest(nums=nums, k=k, target=target):
                starts = brute_containing(nums, k, target)
                best = brute_best(nums, k, target)
                self.assertEqual(windows_containing_target(nums, k, target), starts)
                self.assertEqual(best_window_start(nums, k, target), best)
                self.assertEqual(
                    best_window_start_from_stream(iter(nums), k, target), best
                )
                self.assertEqual(
                    window_contents_with_target(nums, k, target),
                    [nums[s:s + k] for s in starts],
                )
                asked = [-1, 0, 1, 2, 3]
                self.assertEqual(
                    best_window_starts(nums, k, asked),
                    {t: brute_best(nums, k, t) for t in asked},
                )
                self.assertEqual(
                    most_repeated_window(nums, k), brute_most_repeated(nums, k)
                )

    def test_large_input(self):
        # One block of targets sits at the end, so the best window is the last.
        n, k = 200_000, 100_000
        nums = [0] * (n - 10) + [1] * 10
        self.assertEqual(best_window_start(nums, k, 1), n - k)
        self.assertEqual(
            windows_containing_target(nums, k, 1), list(range(n - k - 9, n - k + 1))
        )


if __name__ == "__main__":
    unittest.main()
