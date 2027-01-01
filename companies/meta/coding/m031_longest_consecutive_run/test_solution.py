"""Tests for m031: longest run of consecutive integers."""
import random
import time
import unittest

from solution import (
    RunTracker,
    longest_consecutive_run,
    longest_ordered_run,
    longest_run_bounds,
    longest_run_members,
)

BAD_VALUES = [True, False, 1.0, "1", None]


def brute_bounds(nums):
    """Try every value as a first member and scan the list for each next one."""
    best = None
    for first in sorted(nums):
        last = first
        while any(x == last + 1 for x in nums):
            last += 1
        if best is None or last - first > best[1] - best[0]:
            best = (first, last)
    return best


def brute_length(nums):
    bounds = brute_bounds(nums)
    return 0 if bounds is None else bounds[1] - bounds[0] + 1


def brute_ordered(nums):
    """Check every pair of positions, with no shortcut by value."""
    ending = []
    for i, value in enumerate(nums):
        earlier = [ending[j] for j in range(i) if nums[j] == value - 1]
        ending.append(1 + max(earlier, default=0))
    return max(ending, default=0)


def random_list(rng):
    size = rng.randint(0, 14)
    spread = rng.choice([3, 8, 20])
    return [rng.randint(-spread, spread) for _ in range(size)]


class TestLongestConsecutiveRun(unittest.TestCase):
    def test_source_examples(self):
        cases = [
            ([100, 4, 200, 1, 3, 2], 4),
            ([0, 3, 7, 2, 5, 8, 4, 6, 0, 1], 9),
            ([], 0),
        ]
        for nums, expected in cases:
            with self.subTest(nums=nums):
                self.assertEqual(longest_consecutive_run(nums), expected)

    def test_question_examples(self):
        cases = [
            ([8, 3, 20, 5, 4, 21, 6], 4),
            ([2, 1, 2, 3, 3], 3),
            ([1, -1, 0, -2], 4),
            ([10, 30, 20], 1),
            ([7], 1),
            ([], 0),
        ]
        for nums, expected in cases:
            with self.subTest(nums=nums):
                self.assertEqual(longest_consecutive_run(nums), expected)

    def test_all_equal(self):
        self.assertEqual(longest_consecutive_run([5, 5, 5]), 1)

    def test_gap_of_two_splits_runs(self):
        self.assertEqual(longest_consecutive_run([1, 2, 3, 5, 6]), 3)

    def test_order_does_not_matter(self):
        self.assertEqual(longest_consecutive_run([5, 4, 3, 2, 1]), 5)

    def test_very_large_values(self):
        big = 2 ** 63
        self.assertEqual(longest_consecutive_run([big, -big, big - 1, big + 1]), 3)

    def test_input_unchanged(self):
        nums = [3, 1, 2, 2]
        longest_consecutive_run(nums)
        self.assertEqual(nums, [3, 1, 2, 2])

    def test_rejects_non_integers(self):
        for bad in BAD_VALUES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_consecutive_run([1, bad])

    def test_random_against_brute_force(self):
        rng = random.Random(31)
        for _ in range(1500):
            nums = random_list(rng)
            with self.subTest(nums=nums):
                self.assertEqual(longest_consecutive_run(nums), brute_length(nums))

    def test_one_long_run_is_fast(self):
        nums = list(range(20000))
        random.Random(1).shuffle(nums)
        begin = time.perf_counter()
        self.assertEqual(longest_consecutive_run(nums), 20000)
        self.assertLess(time.perf_counter() - begin, 2.0)

    def test_repeated_first_member_is_fast(self):
        nums = [0] * 20000 + list(range(20000))
        begin = time.perf_counter()
        self.assertEqual(longest_consecutive_run(nums), 20000)
        self.assertLess(time.perf_counter() - begin, 2.0)


class TestLongestRunBounds(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(longest_run_bounds([9, 1, 8, 2]), (1, 2))
        self.assertEqual(longest_run_bounds([8, 3, 20, 5, 4, 21, 6]), (3, 6))

    def test_empty_and_single(self):
        self.assertIsNone(longest_run_bounds([]))
        self.assertEqual(longest_run_bounds([0]), (0, 0))

    def test_tie_goes_to_smallest_first_value(self):
        self.assertEqual(longest_run_bounds([40, -7, 12, 3]), (-7, -7))
        self.assertEqual(longest_run_bounds([5, 6, -6, -5, 1]), (-6, -5))

    def test_longer_run_beats_smaller_first_value(self):
        self.assertEqual(longest_run_bounds([1, 2, 10, 11, 12]), (10, 12))

    def test_rejects_non_integers(self):
        for bad in BAD_VALUES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_run_bounds([bad])

    def test_random_against_brute_force(self):
        rng = random.Random(32)
        for _ in range(1500):
            nums = random_list(rng)
            with self.subTest(nums=nums):
                self.assertEqual(longest_run_bounds(nums), brute_bounds(nums))


class TestLongestRunMembers(unittest.TestCase):
    def test_source_lists(self):
        self.assertEqual(longest_run_members([100, 4, 200, 1, 3, 2]), [1, 2, 3, 4])
        self.assertEqual(
            longest_run_members([0, 3, 7, 2, 5, 8, 4, 6, 0, 1]), list(range(9))
        )
        self.assertEqual(longest_run_members([]), [])

    def test_tie_and_single(self):
        self.assertEqual(longest_run_members([9, 1, 8, 2]), [1, 2])
        self.assertEqual(longest_run_members([5, 5]), [5])

    def test_input_unchanged(self):
        nums = [3, 1, 2, 2]
        longest_run_members(nums)
        self.assertEqual(nums, [3, 1, 2, 2])

    def test_rejects_non_integers(self):
        for bad in BAD_VALUES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_run_members([1, bad])

    def test_random_against_brute_force(self):
        rng = random.Random(35)
        for _ in range(500):
            nums = random_list(rng)
            bounds = brute_bounds(nums)
            expected = [] if bounds is None else sorted(
                {x for x in nums if bounds[0] <= x <= bounds[1]}
            )
            with self.subTest(nums=nums):
                self.assertEqual(longest_run_members(nums), expected)


class TestRunTracker(unittest.TestCase):
    def feed(self, values):
        tracker = RunTracker()
        return [tracker.add(v) for v in values]

    def test_question_example(self):
        self.assertEqual(self.feed([1, 3, 2, 2]), [1, 1, 3, 3])

    def test_grow_left_and_right(self):
        self.assertEqual(self.feed([5, 4, 3, 6, 7]), [1, 2, 3, 4, 5])

    def test_repeat_inside_run_then_grow(self):
        self.assertEqual(self.feed([1, 2, 3, 2, 4, 0]), [1, 2, 3, 3, 4, 5])

    def test_repeat_at_the_end_of_a_run_does_not_count_twice(self):
        self.assertEqual(self.feed([1, 2, 1, 2, 3, 3, 1]), [1, 2, 2, 2, 3, 3, 3])

    def test_join_two_long_runs(self):
        self.assertEqual(self.feed([1, 2, 3, 5, 6, 4, 7, 0])[-3:], [6, 7, 8])

    def test_trackers_are_independent(self):
        first, second = RunTracker(), RunTracker()
        first.add(1)
        self.assertEqual(second.add(2), 1)

    def test_tracker_stays_fast_with_many_values(self):
        size = 20000
        tracker = RunTracker()
        begin = time.perf_counter()
        for value in range(size):
            self.assertEqual(tracker.add(value), value + 1)
        self.assertLess(time.perf_counter() - begin, 1.0)

    def test_rejected_value_changes_nothing(self):
        for bad in BAD_VALUES:
            with self.subTest(bad=bad):
                tracker = RunTracker()
                tracker.add(2)
                with self.assertRaises(ValueError):
                    tracker.add(bad)
                self.assertEqual(tracker.add(3), 2)

    def test_random_against_brute_force(self):
        rng = random.Random(33)
        for _ in range(400):
            nums = random_list(rng)
            expected = [brute_length(nums[: i + 1]) for i in range(len(nums))]
            with self.subTest(nums=nums):
                self.assertEqual(self.feed(nums), expected)


class TestLongestOrderedRun(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(longest_ordered_run([3, 1, 2, 4, 3]), 3)
        self.assertEqual(longest_consecutive_run([3, 1, 2, 4, 3]), 4)

    def test_edges(self):
        self.assertEqual(longest_ordered_run([]), 0)
        self.assertEqual(longest_ordered_run([4]), 1)
        self.assertEqual(longest_ordered_run([4, 4, 4]), 1)
        self.assertEqual(longest_ordered_run([3, 2, 1]), 1)

    def test_two_runs_that_take_turns(self):
        self.assertEqual(longest_ordered_run([5, 1, 6, 2, 7, 3]), 3)
        self.assertEqual(longest_ordered_run([5, 1, 6, 2, 7, 3, 4]), 4)
        self.assertEqual(longest_consecutive_run([5, 1, 6, 2, 7, 3, 4]), 7)

    def test_repeated_early_value_does_not_shorten_run(self):
        self.assertEqual(longest_ordered_run([1, 2, 1, 3]), 3)

    def test_rejects_non_integers(self):
        for bad in BAD_VALUES:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                longest_ordered_run([1, bad])

    def test_random_against_brute_force(self):
        rng = random.Random(34)
        for _ in range(1500):
            nums = random_list(rng)
            with self.subTest(nums=nums):
                self.assertEqual(longest_ordered_run(nums), brute_ordered(nums))


class TestAdversarial(unittest.TestCase):
    def test_values_with_equal_hashes(self):
        # In CPython, -1 and -2 share a hash, and so do 0 and 2**61 - 1.
        prime = 2 ** 61 - 1
        self.assertEqual(longest_run_bounds([-1, -2, prime, 0]), (-2, 0))
        self.assertEqual(longest_run_bounds([prime, 0, prime - 1]), (prime - 1, prime))

    def test_no_wrap_at_machine_limits(self):
        low, high = -(2 ** 31), 2 ** 31 - 1
        self.assertEqual(longest_consecutive_run([low, high]), 1)
        self.assertEqual(longest_consecutive_run([high, high + 1, low]), 2)

    def test_tracker_joins_many_pairs(self):
        # Odd values first, then the even values that join everything.
        values = list(range(-999, 1000, 2)) + list(range(-998, 999, 2))
        tracker = RunTracker()
        results = [tracker.add(v) for v in values]
        self.assertEqual(results[:1000], [1] * 1000)
        self.assertEqual(results[1000:], list(range(3, 2000, 2)))
        self.assertEqual([tracker.add(v) for v in values], [1999] * 1999)


if __name__ == "__main__":
    unittest.main()
